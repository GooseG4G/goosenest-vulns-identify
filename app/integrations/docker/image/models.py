from typing import List, Optional
from pydantic import BaseModel, Field

from ..models import DockerError, DockerImage

__all__ = [
    "DockerImageAptPackage",
    "DockerImageAptResult",
    "DockerImagePipPackage",
    "DockerImagePipResult",
    "DockerImageApkPackage",
    "DockerImageApkResult",
    "DockerImageResult",
]


class DockerImageAptPackage(BaseModel):
    name: str = Field(
        ...,
        description="Installed APT package name",
    )

    version: str = Field(
        ...,
        description="Installed APT package version",
    )

    architecture: Optional[str] = Field(
        default=None,
        description="Installed APT package architecture",
    )


class DockerImageAptResult(BaseModel):
    packages: List[DockerImageAptPackage] = Field(
        default_factory=list,
        description="Installed APT packages",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error reading or parsing the APT package database",
    )


class DockerImagePipPackage(BaseModel):
    name: str = Field(
        ...,
        description="Installed pip package name",
    )

    version: str = Field(
        ...,
        description="Installed pip package version",
    )


class DockerImagePipResult(BaseModel):
    packages: List[DockerImagePipPackage] = Field(
        default_factory=list,
        description="Installed pip packages",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error reading or parsing pip packages",
    )


class DockerImageApkPackage(BaseModel):
    name: str = Field(
        ...,
        description="Installed apk package name",
    )

    version: str = Field(
        ...,
        description="Installed apk package version",
    )


class DockerImageApkResult(BaseModel):
    packages: List[DockerImageApkPackage] = Field(
        default_factory=list,
        description="Installed apk packages",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error reading or parsing apk packages",
    )


class DockerImageResult(BaseModel):
    image: DockerImage = Field(
        ...,
        description="Scanned container image",
    )

    apt: DockerImageAptResult = Field(
        default_factory=DockerImageAptResult,
        description="APT package scan result",
    )

    pip: DockerImagePipResult = Field(
        default_factory=DockerImagePipResult,
        description="pip package scan result",
    )

    apk: DockerImageApkResult = Field(
        default_factory=DockerImageApkResult,
        description="apk package scan result",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error creating or scanning the temporary container",
    )
