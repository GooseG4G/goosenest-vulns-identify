from pathlib import Path
from typing import List

from pydantic import BaseModel, Field

from matchers.docker.compose.models import DockerComposeMatch
from matchers.docker.dockerfile.models import DockerfileMatch
from matchers.docker.image.models import DockerImageMatch
from matchers.requirements.models import RequirementsMatch
from matchers.nginx.models import NginxMatch
from matchers.environment.models import EnvironmentMatch
from matchers.secrets.content.models import SecretsContentMatch
from matchers.secrets.files.models import SecretFileMatch

__all__ = ["DockerCollect", "SecretCollect", "MatchesTaskResult"]


class DockerCollect(BaseModel):
    compose: List[DockerComposeMatch] = Field(
        default_factory=list,
        description="Docker Compose scan results",
    )

    dockerfiles: List[DockerfileMatch] = Field(
        default_factory=list,
        description="Dockerfile scan results",
    )

    images: List[DockerImageMatch] = Field(
        default_factory=list,
        description="Docker image scan results",
    )


class SecretCollect(BaseModel):
    content: List[SecretsContentMatch] = Field(
        default_factory=list,
        description="Secret content scan results",
    )

    files: List[SecretFileMatch] = Field(
        default_factory=list,
        description="Potential secret file scan results",
    )


class MatchesTaskResult(BaseModel):
    project: Path = Field(
        ...,
        description="Root directory of the scanned project",
    )

    requirements: List[RequirementsMatch] = Field(
        default_factory=list,
        description="Requirements file scan results",
    )

    nginx: List[NginxMatch] = Field(
        default_factory=list,
        description="Nginx configuration scan results",
    )

    environment: List[EnvironmentMatch] = Field(
        default_factory=list,
        description="Environment file match results",
    )

    secrets: SecretCollect = Field(
        default_factory=SecretCollect,
        description="Secret scan results",
    )

    docker: DockerCollect = Field(
        default_factory=DockerCollect,
        description="Docker scan results",
    )
