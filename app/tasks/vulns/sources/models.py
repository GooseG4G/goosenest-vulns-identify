from pathlib import Path

from pydantic import BaseModel, Field
from typing import Literal, Optional

from .enums import VulnSourceType
from integrations.scanner.packages.enums import PackageManager

__all__ = [
    "DockerfileSource",
    "DockerImageSource",
    "RequirementsSource",
]


class RequirementsSource(BaseModel):
    type: Literal[VulnSourceType.REQUIREMENTS] = Field(
        default=VulnSourceType.REQUIREMENTS,
        description="Package source type",
    )

    reference: Optional[str] = Field(
        default=None,
        description="Original package declaration, when available",
    )

    path: Optional[Path] = Field(
        default=None,
        description="Path to the source file, when available",
    )

    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )


class DockerfileSource(BaseModel):
    type: Literal[VulnSourceType.DOCKERFILE] = Field(
        default=VulnSourceType.DOCKERFILE,
        description="Package source type",
    )

    reference: Optional[str] = Field(
        default=None,
        description="Original package declaration, when available",
    )

    path: Optional[Path] = Field(
        default=None,
        description="Path to the source file, when available",
    )

    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )

    manager: PackageManager = Field(
        ...,
        description="Package manager used by the instruction",
    )


class DockerImageSource(BaseModel):
    type: Literal[VulnSourceType.DOCKER_IMAGE] = Field(
        default=VulnSourceType.DOCKER_IMAGE,
        description="Package source type",
    )

    reference: str = Field(
        ...,
        description="Scanned Docker image reference",
    )

    manager: PackageManager = Field(
        ...,
        description="Package manager that owns the package",
    )
