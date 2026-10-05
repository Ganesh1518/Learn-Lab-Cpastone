"""Environment-loaded, validated settings. Depends on types/ only.

Never hardcode secrets or connection strings in business logic — read them from here, which in
turn reads from the environment / .env file (see .env.example for documented variables).
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./learnlab.db"
    jwt_secret: str
    jwt_expires_in: int = 86400
    allowed_origins: str = "http://localhost:3000"

    @property
    def allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


def get_settings() -> Settings:
    """Fresh settings instance per call — parsing a handful of env vars is cheap enough that a
    cache would only add test-isolation complexity (stale cache across .env-dependent tests)."""
    return Settings()  # type: ignore[call-arg]
