import re

from functools import lru_cache
from typing import List, Pattern

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["EnvironmentSettings", "get_environment_settings"]


class EnvironmentSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    path_patterns: List[Pattern[str]] = Field(
        default_factory=lambda: [re.compile(r"(^|[\\/])\.env$")],
        alias="ENVIRONMENT_PATH_PATTERNS",
        description="Regular expressions for env file paths",
    )


@lru_cache(maxsize=1)
def get_environment_settings() -> EnvironmentSettings:
    return EnvironmentSettings()
