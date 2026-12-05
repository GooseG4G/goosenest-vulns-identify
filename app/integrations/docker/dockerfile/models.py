from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field

from ..models import DockerError, DockerImage

__all__ = [
    "DockerfileStage", 
    "DockerfilePackage", 
    "DockerfileResult"
]


class DockerfileStage(BaseModel):
    line: int = Field(
        ...,
        description="One-based line number of the FROM instruction",
    )

    reference: Optional[str] = Field(
        default=None,
        description="Base image or previous stage reference, without variable expansion",
    )

    name: Optional[str] = Field(
        default=None,
        description="Stage alias declared with AS",
    )

    image: Optional[DockerImage] = Field(
        default=None,
        description="Parsed reference syntax without resolving stage aliases; absent for scratch and variables",
    )

    platform: Optional[str] = Field(
        default=None,
        description="Explicit platform declared in FROM",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error parsing the FROM instruction",
    )


class DockerfilePackage(BaseModel):
    line: int = Field(
        ...,
        description="One-based line number of the RUN instruction",
    )

    stage: Optional[int] = Field(
        default=None,
        description="Zero-based index of the build stage",
    )

    name: Optional[str] = Field(
        default=None,
        description="Package name, optionally including architecture",
    )

    version: Optional[str] = Field(
        default=None,
        description="Explicit Debian package version requested for installation",
    )

    pinned: Optional[bool] = Field(
        default=None,
        description="Whether the declaration pins an exact version, when known",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error encountered while parsing the package",
    )


class DockerfileResult(BaseModel):
    file: Path = Field(
        ...,
        description="Path to the Dockerfile",
    )

    stages: List[DockerfileStage] = Field(
        default_factory=list,
        description="Build stages in declaration order",
    )

    packages: List[DockerfilePackage] = Field(
        default_factory=list,
        description="Debian packages requested by supported install commands",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error reading or parsing the Dockerfile",
    )
