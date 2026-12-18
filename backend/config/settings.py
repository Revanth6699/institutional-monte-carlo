from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Institutional Monte Carlo"
    api_prefix: str = "/api/v1"
    data_dir: Path = Path("backend/storage")
    artifact_dir: Path = Path("backend/artifacts")
    cors_origins: str = "http://localhost:5173,http://localhost:4173"
    allow_synthetic_fallback: bool = False
    request_timeout_seconds: float = 25.0
    max_paths: int = 500_000
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
