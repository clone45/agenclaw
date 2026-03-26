from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # MongoDB
    mongodb_uri: str
    mongodb_db_name: str = "agenclaw_dev"

    # OpenClaw Gateway
    openclaw_image: str = "ghcr.io/openclaw/openclaw:latest"
    openclaw_gateway_base_port: int = 19000
    openclaw_data_dir: str = "/home/agenclaw/gateways"

    # LLM API keys (injected into Gateway containers)
    google_api_key: str = ""
    openclaw_default_model: str = "google/gemini-3-flash-preview"

    # Clerk
    clerk_secret_key: str = ""
    clerk_publishable_key: str = ""

    # Frontend
    frontend_url: str = "http://localhost:3000"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
