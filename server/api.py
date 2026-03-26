"""Agenclaw API server.

Orchestrates per-user OpenClaw Gateway containers and proxies
chat requests to them.
"""

from contextlib import asynccontextmanager

import asyncio

import httpx
from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

import channels
import db
import gateway_manager as gm
from config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure MongoDB indexes
    database = db.get_db()
    await database.gateways.create_index("user_id", unique=True)
    yield
    # Shutdown: close MongoDB connection
    client = db.get_client()
    client.close()


app = FastAPI(title="Agenclaw API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Auth helper (simple for now — extract user ID from request)
# ---------------------------------------------------------------------------

async def get_current_user_id(authorization: str = Header(...)) -> str:
    """Extract user ID from the Authorization header.

    For MVP, the frontend sends the Clerk user ID directly as a Bearer token.
    TODO: Replace with proper Clerk token verification.
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    user_id = authorization.removeprefix("Bearer ").strip()
    if not user_id:
        raise HTTPException(status_code=401, detail="Missing user ID")
    return user_id


# ---------------------------------------------------------------------------
# Gateway lifecycle endpoints
# ---------------------------------------------------------------------------

@app.post("/api/gateway/provision")
async def provision_gateway(request: Request):
    """Provision a new OpenClaw Gateway container for the current user."""
    user_id = await get_current_user_id(request.headers.get("authorization", ""))
    print(f"[provision] user_id={user_id}")

    # Check if user already has a gateway
    existing = await db.get_user_gateway(user_id)
    if existing:
        # Check if container still exists
        status = gm.gateway_status(user_id)
        if status is not None:
            # Container exists — start it if stopped
            if status != "running":
                gm.start_gateway(user_id)
            return {
                "status": "running",
                "message": "Gateway already exists",
                "gateway_port": existing["gateway_port"],
            }
        # Container gone but DB record exists — clean up and re-provision
        await db.delete_user_gateway(user_id)

    # Provision new gateway
    port = await db.get_next_port()
    gateway_info = gm.provision_gateway(user_id, port)
    await db.save_user_gateway(user_id, gateway_info)

    # Wait for the Gateway to become healthy before returning
    gateway_base = gm.gateway_url(gateway_info["gateway_port"])
    ready = False
    async with httpx.AsyncClient(timeout=3.0) as client:
        for _ in range(20):  # Up to ~30 seconds
            try:
                resp = await client.get(f"{gateway_base}/healthz")
                if resp.status_code == 200:
                    ready = True
                    break
            except httpx.RequestError:
                pass
            await asyncio.sleep(1.5)

    return {
        "status": "running" if ready else "provisioning",
        "message": "Gateway is ready" if ready else "Gateway is starting (may take a few seconds)",
        "gateway_port": gateway_info["gateway_port"],
    }


@app.get("/api/gateway/status")
async def get_gateway_status(request: Request):
    """Get the status of the current user's Gateway."""
    user_id = await get_current_user_id(request.headers.get("authorization", ""))

    record = await db.get_user_gateway(user_id)
    if not record:
        return {"status": "not_provisioned"}

    container_status = gm.gateway_status(user_id)
    return {
        "status": container_status or "not_found",
        "gateway_port": record.get("gateway_port"),
    }


@app.post("/api/gateway/stop")
async def stop_gateway(request: Request):
    """Stop the current user's Gateway container."""
    user_id = await get_current_user_id(request.headers.get("authorization", ""))

    record = await db.get_user_gateway(user_id)
    if not record:
        raise HTTPException(status_code=404, detail="No gateway found")

    gm.stop_gateway(user_id)
    return {"status": "stopped"}


@app.get("/api/gateway/logs")
async def get_gateway_logs(request: Request):
    """Get recent logs from the user's Gateway container."""
    user_id = await get_current_user_id(request.headers.get("authorization", ""))
    logs = gm.gateway_logs(user_id, tail=50)
    return {"logs": logs}


# ---------------------------------------------------------------------------
# Channel integrations
# ---------------------------------------------------------------------------

@app.get("/api/channels")
async def list_channels():
    """List all available channel integrations."""
    return {"channels": channels.get_channel_definitions()}


@app.get("/api/channels/configured")
async def get_configured_channels(request: Request):
    """Get the user's currently configured channels."""
    user_id = await get_current_user_id(request.headers.get("authorization", ""))

    record = await db.get_user_gateway(user_id)
    if not record:
        return {"channels": {}}

    enabled = gm.get_enabled_channels(user_id)

    # Return channel states without exposing full tokens
    result = {}
    for channel_id, config in enabled.items():
        result[channel_id] = {
            "enabled": config.get("enabled", False),
            "configured": True,
        }

    return {"channels": result}


@app.post("/api/channels/{channel_id}")
async def configure_channel(channel_id: str, request: Request):
    """Configure a channel integration for the user's Gateway."""
    user_id = await get_current_user_id(request.headers.get("authorization", ""))

    record = await db.get_user_gateway(user_id)
    if not record:
        raise HTTPException(status_code=404, detail="No gateway provisioned")

    channel_def = channels.get_channel(channel_id)
    if not channel_def:
        raise HTTPException(status_code=404, detail=f"Unknown channel: {channel_id}")

    body = await request.json()
    field_values = body.get("fields", {})

    try:
        channel_config = channels.build_channel_config(channel_id, field_values)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Update the Gateway config and restart
    gm.update_gateway_config(user_id, {"channels": channel_config})
    gm.restart_gateway(user_id)

    return {"status": "ok", "message": f"{channel_def['label']} configured and gateway restarting"}


@app.delete("/api/channels/{channel_id}")
async def disable_channel(channel_id: str, request: Request):
    """Disable a channel integration."""
    user_id = await get_current_user_id(request.headers.get("authorization", ""))

    record = await db.get_user_gateway(user_id)
    if not record:
        raise HTTPException(status_code=404, detail="No gateway provisioned")

    # Set enabled: false for the channel
    gm.update_gateway_config(user_id, {"channels": {channel_id: {"enabled": False}}})
    gm.restart_gateway(user_id)

    return {"status": "ok", "message": f"{channel_id} disabled"}


# ---------------------------------------------------------------------------
# Chat proxy — forwards to user's OpenClaw Gateway HTTP API
# ---------------------------------------------------------------------------

@app.post("/api/chat")
async def chat(request: Request):
    """Proxy a chat message to the user's OpenClaw Gateway.

    Accepts: { "message": "user message text" }
    Returns: SSE stream of the assistant's response.
    """
    user_id = await get_current_user_id(request.headers.get("authorization", ""))
    print(f"[chat] user_id={user_id}")

    # Get user's gateway info
    record = await db.get_user_gateway(user_id)
    print(f"[chat] gateway record={record}")
    if not record:
        raise HTTPException(status_code=404, detail="No gateway provisioned. Call /api/gateway/provision first.")

    # Ensure gateway is running
    status = gm.gateway_status(user_id)
    if status != "running":
        gm.start_gateway(user_id)

    body = await request.json()
    user_message = body.get("message", "")
    if not user_message:
        raise HTTPException(status_code=400, detail="Message is required")

    gateway_base = gm.gateway_url(record["gateway_port"])
    gateway_token = record["gateway_token"]

    # Build OpenAI-compatible request
    openai_body = {
        "model": "openclaw",
        "stream": True,
        "messages": [{"role": "user", "content": user_message}],
        "user": user_id,  # Creates stable session key per user
    }

    async def stream_response():
        got_content = False
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{gateway_base}/v1/chat/completions",
                json=openai_body,
                headers={
                    "Authorization": f"Bearer {gateway_token}",
                    "Content-Type": "application/json",
                },
            ) as resp:
                if resp.status_code != 200:
                    error_body = await resp.aread()
                    yield f"data: {{'error': 'Gateway returned {resp.status_code}: {error_body.decode()}'}}\n\n"
                    return
                async for line in resp.aiter_lines():
                    if line:
                        yield f"{line}\n"
                        # Track if we got any actual content (not just [DONE])
                        if line.startswith("data: ") and line.strip() != "data: [DONE]":
                            got_content = True
                    else:
                        yield "\n"

        # If the gateway returned 200 but no content, check logs for errors
        if not got_content:
            logs = gm.gateway_logs(user_id, tail=10)
            error_lines = [l for l in logs.split("\n") if "error=" in l.lower() or "rejected" in l.lower()]
            error_msg = error_lines[-1].strip() if error_lines else "Agent returned empty response. Check Gateway logs."
            yield f'data: {{"choices":[{{"delta":{{"content":"Error: {error_msg}"}},"index":0}}]}}\n\n'

    return StreamingResponse(
        stream_response(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/api/health")
async def health():
    return {"status": "ok"}
