from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    pass


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ConfigError(
            f"Missing required environment variable: {name}. "
            f"Set it in your environment (or a local .env file) and restart."
        )
    return value


@dataclass(frozen=True)
class Settings:
    database_url: str
    api_key: str
    flask_secret_key: str

    @staticmethod
    def from_env() -> "Settings":
        """
        Load settings from environment variables.

        Required:
        - DATABASE_URL
        - API_KEY
        - FLASK_SECRET_KEY
        """
        return Settings(
            database_url=_require_env("DATABASE_URL"),
            api_key=_require_env("API_KEY"),
            flask_secret_key=_require_env("FLASK_SECRET_KEY"),
        )

