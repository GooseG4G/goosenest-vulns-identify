import re
from functools import lru_cache

from pydantic import Field
from typing import List, Pattern

from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = [
    "DockerfileSettings",
    "get_dockerfile_settings",
]


class DockerfileSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    include: List[Pattern[str]] = Field(
        default_factory=lambda: [
            re.compile(r"(^|[\\/])(?:\.dockerfile|Dockerfile)$"),
        ],
        alias="DOCKERFILE_INCLUDE",
        description="Regular expressions for Dockerfile paths",
    )



@lru_cache(maxsize=1)
def get_dockerfile_settings() -> DockerfileSettings:
    return DockerfileSettings()
