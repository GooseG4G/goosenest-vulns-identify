from pathlib import Path

from typing import Literal, Optional
from pydantic import BaseModel, Field

from .enums import PackageSourceType
from workflow.matchers.packages.enums import PackageManager

__all__ = [
    "DockerfilePackageSource",
    "DockerImagePackageSource",
    "RequirementsPackageSource",
]


class RequirementsPackageSource(BaseModel):
    type: Literal[PackageSourceType.REQUIREMENTS] = Field(
        default=PackageSourceType.REQUIREMENTS,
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


class DockerfilePackageSource(BaseModel):
    type: Literal[PackageSourceType.DOCKERFILE] = Field(
        default=PackageSourceType.DOCKERFILE,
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


class DockerImagePackageSource(BaseModel):
    type: Literal[PackageSourceType.IMAGE] = Field(
        default=PackageSourceType.IMAGE,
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
