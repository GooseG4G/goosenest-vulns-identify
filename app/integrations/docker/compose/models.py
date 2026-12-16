from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from ..enums import DockerPortProtocol, DockerVolumeType

__all__ = [
    "DockerComposeBuild",
    "DockerComposeVolume",
    "DockerComposePort",
    "DockerComposeService",
    "DockerComposeConfig",
]


class DockerComposeBuild(BaseModel):
    context: str = Field(
        ...,
        description="Build context returned by Compose; local path or remote URL",
    )

    dockerfile: Optional[str] = Field(
        default=None,
        description="Dockerfile path relative to the build context, when present",
    )

    dockerfile_inline: Optional[str] = Field(
        default=None,
        description="Inline Dockerfile content, when present",
    )


class DockerComposeVolume(BaseModel):
    type: DockerVolumeType = Field(
        ...,
        description="Normalized mount type",
    )

    source: Optional[str] = Field(
        default=None,
        description="Host path or named volume identifier",
    )

    target: str = Field(
        ...,
        description="Mount path inside the container",
    )

    read_only: bool = Field(
        default=False,
        description="Whether the mount is read-only",
    )


class DockerComposePort(BaseModel):
    target: int = Field(
        ...,
        description="Container port",
    )

    published: Optional[str] = Field(
        default=None,
        description="Published host port or range as returned by Compose",
    )

    host_ip: Optional[str] = Field(
        default=None,
        description="Host binding address",
    )

    protocol: Optional[DockerPortProtocol] = Field(
        default=None,
        description="Normalized protocol, including Compose defaults",
    )


class DockerComposeService(BaseModel):
    image: Optional[str] = Field(
        default=None,
        description="Normalized image reference",
    )

    build: Optional[DockerComposeBuild] = Field(
        default=None,
        description="Normalized build configuration",
    )

    volumes: List[DockerComposeVolume] = Field(
        default_factory=list,
        description="Normalized service mounts",
    )

    ports: List[DockerComposePort] = Field(
        default_factory=list,
        description="Normalized published ports",
    )

    environment: Dict[str, Optional[str]] = Field(
        default_factory=dict,
        description="Effective environment including resolved env_file values",
    )


class DockerComposeConfig(BaseModel):
    services: Dict[str, DockerComposeService] = Field(
        default_factory=dict,
        description="Validated services keyed by name",
    )


