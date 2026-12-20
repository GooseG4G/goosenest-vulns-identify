from pathlib import Path

from typing import List
from pydantic import BaseModel, Field

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.docker.compose.containers.models import DockerComposeContainersMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch
from workflow.matchers.docker.images.models import DockerImageMatch
from workflow.matchers.requirements.models import RequirementsMatch
from workflow.matchers.nginx.models import NginxMatch
from workflow.matchers.environment.models import EnvironmentMatch
from workflow.matchers.secrets.content.models import SecretsContentMatch
from workflow.matchers.secrets.files.models import SecretFileMatch

__all__ = [
    "DockerComposeMatches",
    "DockerMatches",
    "SecretMatches",
    "MatchesTaskResult",
]


class DockerComposeMatches(BaseModel):
    configs: List[DockerComposeConfigMatch] = Field(
        default_factory=list,
        description="Docker Compose configuration results",
    )

    containers: List[DockerComposeContainersMatch] = Field(
        default_factory=list,
        description="Docker Compose container results",
    )


class DockerMatches(BaseModel):
    images: List[DockerImageMatch] = Field(
        default_factory=list,
        description="Docker image scan results",
    )

    compose: DockerComposeMatches = Field(
        default_factory=DockerComposeMatches,
        description="Docker Compose match results",
    )

    dockerfiles: List[DockerfileMatch] = Field(
        default_factory=list,
        description="Dockerfile scan results",
    )


class SecretMatches(BaseModel):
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

    secrets: SecretMatches = Field(
        default_factory=SecretMatches,
        description="Secret scan results",
    )

    docker: DockerMatches = Field(
        default_factory=DockerMatches,
        description="Docker scan results",
    )
