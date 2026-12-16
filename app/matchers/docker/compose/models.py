from pydantic import BaseModel, Field
from typing import Dict, List, Optional

from ..models import DockerImage
from ...files.models import FileMatch

from integrations.docker.compose.models import (
    DockerComposeBuild,
    DockerComposeVolume,
    DockerComposePort,
)

__all__ = [
    "DockerComposeBuild",
    "DockerComposeVolume",
    "DockerComposePort",
    "DockerComposeService",
    "DockerComposeConfig",
    "DockerComposeMatch",
]


class DockerComposeService(BaseModel):
    image: Optional[DockerImage] = Field(
        default=None,
        description="Normalized image reference",
    )

    build: Optional[DockerComposeBuild] = Field(
        default=None,
        description="Normalized build configuration",
    )

    volumes: List[DockerComposeVolume] = Field(
        default_factory=list,
        description="Normalized service mounts",
    )

    ports: List[DockerComposePort] = Field(
        default_factory=list,
        description="Normalized published ports",
    )

    environment: Dict[str, Optional[str]] = Field(
        default_factory=dict,
        description="Effective environment including resolved env_file values",
    )


class DockerComposeConfig(BaseModel):
    services: Dict[str, DockerComposeService] = Field(
        default_factory=dict,
        description="Validated services keyed by name",
    )


class DockerComposeMatch(FileMatch):
    config: Optional[DockerComposeConfig] = Field(
        default=None,
        description="Normalized configuration containing valid services",
    )
