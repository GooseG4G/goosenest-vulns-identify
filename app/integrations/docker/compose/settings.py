import re

from pydantic import Field
from typing import List, Pattern

from settings import Settings

__all__ = ["DockerComposeSettings"]


class DockerComposeSettings(Settings):
    path_patterns: List[Pattern[str]] = Field(
        default_factory=lambda: [
            re.compile(r"(^|[\\/])(docker-)?compose\.ya?ml$"),
        ],
        alias="DOCKER_COMPOSE_PATH_PATTERNS",
        description="Regular expressions for Docker Compose file paths",
    )
