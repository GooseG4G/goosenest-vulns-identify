from typing import Optional
from pydantic import BaseModel, Field

from .enums import DockerPortProtocol, DockerVolumeType

__all__ = [
    "DockerError",
    "DockerImage",
    "DockerVolume",
    "DockerPort",
]


class DockerError(BaseModel):
    type: str = Field(
        ...,
        description="Type of error encountered while processing Docker data",
    )

    message: str = Field(
        ...,
        description="Description of the error",
    )


class DockerImage(BaseModel):
    reference: str = Field(
        ...,
        description="Original container image reference",
    )

    namespace: Optional[str] = Field(
        default=None,
        description="Explicit image namespace, when specified",
    )

    name: Optional[str] = Field(
        default=None,
        description="Image name, when parsed successfully",
    )

    tag: Optional[str] = Field(
        default=None,
        description="Explicitly specified image tag",
    )

    digest: Optional[str] = Field(
        default=None,
        description="Explicitly specified image digest",
    )

    error: Optional[DockerError] = Field(
        default=None,
        description="Error encountered while parsing the image reference",
    )


class DockerVolume(BaseModel):
    type: DockerVolumeType = Field(
        ...,
        description="Mount type",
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


class DockerPort(BaseModel):
    target: int = Field(
        ...,
        ge=1,
        le=65535,
        description="Port inside the container",
    )

    published: Optional[int] = Field(
        default=None,
        ge=1,
        le=65535,
        description="Published port on the host, when explicitly specified",
    )

    host_ip: Optional[str] = Field(
        default=None,
        description="Host address used to bind the published port",
    )

    protocol: Optional[DockerPortProtocol] = Field(
        default=None,
        description="Explicit transport protocol; Docker defaults to TCP when omitted",
    )
