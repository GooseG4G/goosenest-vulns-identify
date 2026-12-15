
from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["EnvironmentSettings", "get_environment_settings"]


class EnvironmentSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    match: List[str] = Field(
        default=[
            '.env',
        ],
        alias="ENVIRONMENT_MATCH",
        description="Git patterns for matching files",
    )

    ignore: List[str] = Field(
        default_factory=list,
        alias="ENVIRONMENT_IGNORE",
        description="Git patterns for ignored paths",
    )



@lru_cache(maxsize=1)
def get_environment_settings() -> EnvironmentSettings:
    return EnvironmentSettings()
