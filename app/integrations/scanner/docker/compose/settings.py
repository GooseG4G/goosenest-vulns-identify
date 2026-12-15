
from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["DockerComposeSettings", "get_docker_compose_settings"]


class DockerComposeSettings(BaseSettings):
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
            'docker-compose.yml',
            'docker-compose.yaml',
        ],
        alias="DOCKER_COMPOSE_MATCH",
        description="Git patterns for matching files",
    )

    ignore: List[str] = Field(
        default_factory=list,
        alias="DOCKER_COMPOSE_IGNORE",
        description="Git patterns for ignored paths",
    )



@lru_cache(maxsize=1)
def get_docker_compose_settings() -> DockerComposeSettings:
    return DockerComposeSettings()
