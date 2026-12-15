from functools import lru_cache

from pydantic import Field
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = [
    "DockerfileSettings",
    "get_dockerfile_settings",
]


class DockerfileSettings(BaseSettings):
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
            'Dockerfile',
            '.dockerfile',
        ],
        alias="DOCKERFILE_MATCH",
        description="Git patterns for matching files",
    )

    ignore: List[str] = Field(
        default_factory=list,
        alias="DOCKERFILE_IGNORE",
        description="Git patterns for ignored paths",
    )



@lru_cache(maxsize=1)
def get_dockerfile_settings() -> DockerfileSettings:
    return DockerfileSettings()
