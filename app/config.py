"""Application settings read from .env (environment variables take priority)."""

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseModel):
    """Validated application settings."""

    data_dir: Path = PROJECT_ROOT / "data"
    remote_url: str = ""
    request_timeout: float = Field(default=5.0, gt=0)
    max_retries: int = Field(default=3, ge=0, le=10)


def read_env_file(path: Path) -> dict[str, str]:
    """Parse KEY=VALUE lines from a .env file; blank lines and # comments are ignored."""
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


def load_settings(env_file: Path = ENV_FILE) -> Settings:
    """Build Settings from the .env file, overridden by real environment variables."""
    env = {**read_env_file(env_file), **os.environ}
    raw: dict[str, str] = {
        field: env[field.upper()] for field in Settings.model_fields if field.upper() in env
    }
    settings = Settings(**raw)
    if not settings.data_dir.is_absolute():
        settings.data_dir = PROJECT_ROOT / settings.data_dir
    return settings


@lru_cache
def get_settings() -> Settings:
    """Return the settings, loaded once."""
    return load_settings()
