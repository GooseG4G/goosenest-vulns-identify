from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field

from ..models import DockerError, DockerImage

__all__ = [
    "DockerfileStage",
    "DockerfileRun",
    "DockerfileAptPackage",
    "DockerfileResult",
]


class DockerfileStage(BaseModel):
    line: int = Field(
        ...,
        description="One-based line number of the FROM instruction",
    )

    reference: Optional[str] = Field(
        default=None,
        description="Original FROM instruction",
    )

    alias: Optional[str] = Field(
        default=None,
        description="Stage alias declared with AS",
    )

    image: Optional[DockerImage] = Field(
        default=None,
        description="Parsed reference syntax without resolving stage aliases; absent for scratch and variables",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error parsing the FROM instruction",
    )


class DockerfileAptPackage(BaseModel):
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


class DockerfileRun(BaseModel):
    line: int = Field(
        ...,
        description="One-based line number of the RUN instruction",
    )

    reference: str = Field(
        ...,
        description="Original RUN instruction",
    )

    packages: List[DockerfileAptPackage] = Field(
        default_factory=list,
        description="Debian packages requested by supported install commands",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error parsing the RUN instruction",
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

    runs: List[DockerfileRun] = Field(
        default_factory=list,
        description="RUN instructions in declaration order",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error reading or parsing the Dockerfile",
    )
