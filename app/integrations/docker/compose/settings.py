import re

from functools import lru_cache
from typing import List, Pattern

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["DockerComposeSettings", "get_docker_compose_settings"]


class DockerComposeSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    path_patterns: List[Pattern[str]] = Field(
        default_factory=lambda: [
            re.compile(r"(^|[\\/])(docker-)?compose\.ya?ml$"),
        ],
        alias="DOCKER_COMPOSE_PATH_PATTERNS",
        description="Regular expressions for Docker Compose file paths",
    )


@lru_cache(maxsize=1)
def get_docker_compose_settings() -> DockerComposeSettings:
    return DockerComposeSettings()
