"""
Channel definitions registry.

Each channel describes an OpenClaw messaging integration: what it's called,
what credentials it needs, and how those map into openclaw.json config.
"""

CHANNELS = {
    "telegram": {
        "id": "telegram",
        "label": "Telegram",
        "description": "Connect your agent to a Telegram bot. Create one via @BotFather and paste the token here.",
        "fields": [
            {
                "key": "botToken",
                "label": "Bot Token",
                "type": "password",
                "placeholder": "123456789:ABCdefGhIjKlMnOpQrStUvWxYz",
                "required": True,
            },
        ],
        # Defaults merged into the config — user's own bot, so open access is fine
        # (isolation is at the Gateway container level, not the Telegram bot level)
        "defaults": {
            "dmPolicy": "open",
            "allowFrom": ["*"],
        },
        "docs_url": "https://docs.openclaw.ai/channels/telegram",
    },
    "discord": {
        "id": "discord",
        "label": "Discord",
        "description": "Connect your agent to a Discord bot. Create one in the Discord Developer Portal.",
        "fields": [
            {
                "key": "botToken",
                "label": "Bot Token",
                "type": "password",
                "placeholder": "your-discord-bot-token",
                "required": True,
            },
            {
                "key": "applicationId",
                "label": "Application ID",
                "type": "text",
                "placeholder": "123456789012345678",
                "required": True,
            },
        ],
        "docs_url": "https://docs.openclaw.ai/channels/discord",
    },
    "slack": {
        "id": "slack",
        "label": "Slack",
        "description": "Connect your agent to a Slack workspace via a bot token.",
        "fields": [
            {
                "key": "botToken",
                "label": "Bot Token (xoxb-...)",
                "type": "password",
                "placeholder": "xoxb-your-slack-bot-token",
                "required": True,
            },
            {
                "key": "appToken",
                "label": "App Token (xapp-...)",
                "type": "password",
                "placeholder": "xapp-your-slack-app-token",
                "required": True,
            },
        ],
        "docs_url": "https://docs.openclaw.ai/channels/slack",
    },
}


def get_channel_definitions() -> list[dict]:
    """Return all channel definitions (without sensitive defaults)."""
    return list(CHANNELS.values())


def get_channel(channel_id: str) -> dict | None:
    """Return a single channel definition."""
    return CHANNELS.get(channel_id)


def build_channel_config(channel_id: str, field_values: dict) -> dict:
    """Build the openclaw.json config fragment for a channel.

    Args:
        channel_id: e.g. "telegram"
        field_values: e.g. {"botToken": "123:abc"}

    Returns:
        The config dict to merge into openclaw.json's channels section.
        e.g. {"telegram": {"enabled": True, "botToken": "123:abc"}}
    """
    channel_def = CHANNELS.get(channel_id)
    if not channel_def:
        raise ValueError(f"Unknown channel: {channel_id}")

    config = {"enabled": True}

    # Merge in channel defaults (e.g. dmPolicy, allowFrom)
    if "defaults" in channel_def:
        config.update(channel_def["defaults"])

    for field in channel_def["fields"]:
        key = field["key"]
        if key in field_values:
            config[key] = field_values[key]
        elif field.get("required"):
            raise ValueError(f"Missing required field: {key}")

    return {channel_id: config}
