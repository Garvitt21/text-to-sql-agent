from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR.parent / ".env", extra="ignore")

    anthropic_api_key: str = ""
    model_name: str = "claude-sonnet-5-5"
    database_url: str = f"sqlite:///{BASE_DIR / 'shop.db'}"
    max_rows: int = 500
    query_timeout_seconds: int = 10
    max_retries: int = 3


settings = Settings()
