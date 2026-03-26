"""
Manages per-user OpenClaw Gateway Docker containers.

Each user gets their own Gateway container with:
- Isolated config directory and workspace volume
- Unique port assignment
- Unique gateway token for authentication
- OpenAI-compatible HTTP API enabled
"""

import json
import os
import secrets
from pathlib import Path

import docker
from docker.errors import NotFound, APIError

from config import settings


def _get_docker_client() -> docker.DockerClient:
    return docker.from_env()


def _container_name(user_id: str) -> str:
    return f"agenclaw-gw-{user_id}"


def _gateway_port(user_id: str, db_record: dict | None = None) -> int:
    """Return the assigned port for a user's gateway.

    If a db_record with a port is provided, use that. Otherwise, this is
    called during provisioning and a port will be assigned externally.
    """
    if db_record and "gateway_port" in db_record:
        return db_record["gateway_port"]
    return 0


def _ensure_user_dirs(user_id: str) -> str:
    """Create and return the openclaw home dir for a user.

    Uses a single directory mounted at /home/node/.openclaw.
    The workspace lives inside it at ./workspace (managed by OpenClaw).
    """
    openclaw_home = Path(settings.openclaw_data_dir) / user_id / "openclaw"
    workspace_dir = openclaw_home / "workspace"
    openclaw_home.mkdir(parents=True, exist_ok=True)
    workspace_dir.mkdir(parents=True, exist_ok=True)
    return str(openclaw_home)


def _write_gateway_config(openclaw_home: str, token: str, port: int):
    """Write openclaw.json with HTTP API enabled and token auth."""
    config_path = os.path.join(openclaw_home, "openclaw.json")

    config = {
        "gateway": {
            "mode": "local",
            "auth": {
                "mode": "token",
                "token": token,
            },
            "controlUi": {
                "allowedOrigins": [
                    f"http://127.0.0.1:{port}",
                    f"http://localhost:{port}",
                ],
            },
            "http": {
                "endpoints": {
                    "chatCompletions": {"enabled": True},
                    "responses": {"enabled": True},
                }
            },
        },
        "agents": {
            "defaults": {
                "model": settings.openclaw_default_model,
            }
        },
    }

    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)


def provision_gateway(user_id: str, port: int) -> dict:
    """Create a new Gateway container for a user. Returns metadata to store in DB.

    Args:
        user_id: The user's ID from Clerk/our database.
        port: The host port to bind the gateway to.

    Returns:
        Dict with container_id, gateway_token, gateway_port, container_name.
    """
    client = _get_docker_client()
    name = _container_name(user_id)

    # Generate a unique token for this user's gateway
    token = secrets.token_urlsafe(32)

    # Create directories and config
    openclaw_home = _ensure_user_dirs(user_id)
    _write_gateway_config(openclaw_home, token, port)

    container = client.containers.run(
        image=settings.openclaw_image,
        name=name,
        detach=True,
        restart_policy={"Name": "unless-stopped"},
        init=True,
        command=f"node dist/index.js gateway --bind lan --port 18789",
        environment={
            "HOME": "/home/node",
            "TERM": "xterm-256color",
            "OPENCLAW_GATEWAY_TOKEN": token,
            "GOOGLE_API_KEY": settings.google_api_key,
        },
        volumes={
            openclaw_home: {"bind": "/home/node/.openclaw", "mode": "rw"},
        },
        ports={"18789/tcp": ("127.0.0.1", port)},
        mem_limit="2g",
        cpu_period=100000,
        cpu_quota=100000,  # 1 CPU
        healthcheck={
            "test": ["CMD", "curl", "-fsS", "http://127.0.0.1:18789/healthz"],
            "interval": 30_000_000_000,  # 30s in nanoseconds
            "timeout": 5_000_000_000,
            "retries": 3,
        },
    )

    return {
        "container_id": container.id,
        "container_name": name,
        "gateway_token": token,
        "gateway_port": port,
    }


def start_gateway(user_id: str) -> bool:
    """Start a stopped Gateway container. Returns True if started."""
    client = _get_docker_client()
    try:
        container = client.containers.get(_container_name(user_id))
        if container.status != "running":
            container.start()
        return True
    except NotFound:
        return False


def stop_gateway(user_id: str) -> bool:
    """Stop a running Gateway container. Returns True if stopped."""
    client = _get_docker_client()
    try:
        container = client.containers.get(_container_name(user_id))
        if container.status == "running":
            container.stop(timeout=10)
        return True
    except NotFound:
        return False


def remove_gateway(user_id: str) -> bool:
    """Remove a Gateway container and its volumes. Returns True if removed."""
    client = _get_docker_client()
    try:
        container = client.containers.get(_container_name(user_id))
        container.remove(force=True)
        return True
    except NotFound:
        return False


def gateway_status(user_id: str) -> str | None:
    """Return container status ('running', 'exited', etc.) or None if not found."""
    client = _get_docker_client()
    try:
        container = client.containers.get(_container_name(user_id))
        return container.status
    except NotFound:
        return None


def gateway_logs(user_id: str, tail: int = 50) -> str:
    """Return recent container logs."""
    client = _get_docker_client()
    try:
        container = client.containers.get(_container_name(user_id))
        return container.logs(tail=tail).decode("utf-8", errors="replace")
    except NotFound:
        return ""


def _config_path(user_id: str) -> str:
    """Return the path to a user's openclaw.json."""
    return str(Path(settings.openclaw_data_dir) / user_id / "openclaw" / "openclaw.json")


def read_gateway_config(user_id: str) -> dict:
    """Read and return the user's openclaw.json."""
    path = _config_path(user_id)
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f)


def update_gateway_config(user_id: str, updates: dict) -> dict:
    """Deep-merge updates into the user's openclaw.json and return the result."""
    config = read_gateway_config(user_id)
    _deep_merge(config, updates)
    path = _config_path(user_id)
    with open(path, "w") as f:
        json.dump(config, f, indent=2)
    return config


def _deep_merge(base: dict, override: dict):
    """Recursively merge override into base, mutating base."""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value


def restart_gateway(user_id: str) -> bool:
    """Restart a running Gateway container to pick up config changes."""
    client = _get_docker_client()
    try:
        container = client.containers.get(_container_name(user_id))
        container.restart(timeout=10)
        return True
    except NotFound:
        return False


def get_enabled_channels(user_id: str) -> dict:
    """Return the channels section from the user's config, if any."""
    config = read_gateway_config(user_id)
    return config.get("channels", {})


def gateway_url(port: int) -> str:
    """Return the local URL for a gateway on the given port."""
    return f"http://127.0.0.1:{port}"
