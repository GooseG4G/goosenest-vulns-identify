from pathlib import Path
from typing import List

from pydantic import BaseModel, Field

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch
from workflow.matchers.docker.images.models import DockerImageMatch
from workflow.matchers.requirements.models import RequirementsMatch
from workflow.matchers.nginx.models import NginxMatch
from workflow.matchers.environment.models import EnvironmentMatch
from workflow.matchers.secrets.content.models import SecretsContentMatch
from workflow.matchers.secrets.files.models import SecretFileMatch

__all__ = ["DockerCollect", "SecretCollect", "MatchesTaskResult"]


class DockerCollect(BaseModel):
    compose: List[DockerComposeConfigMatch] = Field(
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
