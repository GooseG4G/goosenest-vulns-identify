from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = [
    "AppEnvironment",
    "get_app_environment",
]


class AppEnvironment(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    settings_path: Path = Field(
        default=Path("settings.yaml"),
        alias="SETTINGS_PATH",
        description="Path to the application settings file",
    )


@lru_cache(maxsize=1)
def get_app_environment() -> AppEnvironment:
    return AppEnvironment()
