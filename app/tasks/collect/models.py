from pathlib import Path
from typing import List

from pydantic import BaseModel, Field

from integrations.scanner.docker.compose.models import DockerComposeScan
from integrations.scanner.docker.dockerfile.models import DockerfileScan
from integrations.scanner.docker.image.models import DockerImageScan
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

    dockerfiles: List[DockerfileScan] = Field(
        default_factory=list,
        description="Dockerfile scan results",
    )

    docker_compose: List[DockerComposeScan] = Field(
        default_factory=list,
        description="Docker Compose scan results",
    )

    docker_images: List[DockerImageScan] = Field(
        default_factory=list,
        description="Docker image scan results",
    )
