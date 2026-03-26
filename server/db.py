"""MongoDB connection and gateway record management."""

from motor.motor_asyncio import AsyncIOMotorClient

from config import settings

_client: AsyncIOMotorClient | None = None


def get_client() -> AsyncIOMotorClient:
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(
            settings.mongodb_uri,
            maxPoolSize=10,
            minPoolSize=1,
            maxIdleTimeMS=60000,
        )
    return _client


def get_db():
    return get_client()[settings.mongodb_db_name]


# --- Gateway records ---

async def get_user_gateway(user_id: str) -> dict | None:
    """Get the gateway record for a user."""
    db = get_db()
    return await db.gateways.find_one({"user_id": user_id})


async def save_user_gateway(user_id: str, gateway_info: dict):
    """Create or update a gateway record for a user."""
    db = get_db()
    await db.gateways.update_one(
        {"user_id": user_id},
        {"$set": {**gateway_info, "user_id": user_id}},
        upsert=True,
    )


async def get_next_port() -> int:
    """Get the next available port by finding the max used port."""
    db = get_db()
    result = await db.gateways.find_one(
        sort=[("gateway_port", -1)],
        projection={"gateway_port": 1},
    )
    if result and "gateway_port" in result:
        return result["gateway_port"] + 1
    return settings.openclaw_gateway_base_port


async def delete_user_gateway(user_id: str):
    """Delete a gateway record."""
    db = get_db()
    await db.gateways.delete_one({"user_id": user_id})
