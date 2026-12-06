from pathlib import Path
from typing import List

from pydantic import BaseModel, Field

from integrations.docker.image.models import DockerImageResult
from integrations.docker.compose.models import DockerComposeResult
from integrations.docker.dockerfile.models import DockerfileResult
from integrations.requirements.models import RequirementResult

__all__ = ["ProjectScanResult"]


class ProjectScanResult(BaseModel):
    project: Path
    requirements: List[RequirementResult] = Field(default_factory=list)
    dockerfiles: List[DockerfileResult] = Field(default_factory=list)
    compose: List[DockerComposeResult] = Field(default_factory=list)
    images: List[DockerImageResult] = Field(default_factory=list)
