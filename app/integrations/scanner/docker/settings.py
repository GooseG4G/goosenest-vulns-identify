from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["DockerSettings", "get_docker_settings"]


class DockerSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    binary: str = Field(
        default="docker",
        alias="DOCKER_BINARY",
        description="Docker CLI executable",
    )


@lru_cache(maxsize=1)
def get_docker_settings() -> DockerSettings:
    return DockerSettings()
