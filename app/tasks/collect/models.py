from pathlib import Path
from typing import List

from pydantic import BaseModel, Field

from integrations.scanner.docker.compose.models import DockerComposeResult
from integrations.scanner.docker.dockerfile.models import DockerfileResult
from integrations.scanner.docker.image.models import DockerImageResult
from integrations.scanner.requirements.models import RequirementsScan

__all__ = ["CollectResult"]


class CollectResult(BaseModel):
    project: Path = Field(
        ...,
        description="Root directory of the scanned project",
    )

    requirements: List[RequirementsScan] = Field(
        default_factory=list,
        description="Requirements file scan results",
    )

    dockerfiles: List[DockerfileResult] = Field(
        default_factory=list,
        description="Dockerfile scan results",
    )

    docker_compose: List[DockerComposeResult] = Field(
        default_factory=list,
        description="Docker Compose scan results",
    )

    docker_images: List[DockerImageResult] = Field(
        default_factory=list,
        description="Docker image scan results",
    )
