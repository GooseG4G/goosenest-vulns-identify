import re

from typing import Any, ClassVar, Optional, Pattern
from pydantic import BaseModel, Field, model_validator

from integrations.docker.enums import DockerPortProtocol, DockerMountType

__all__ = [
    "DockerMatchImage",
    "DockerMatchPort",
    "DockerMatchMount",
]


class DockerMatchImage(BaseModel):
    _validation_pattern: ClassVar[Pattern[str]] = re.compile(
        r"^(?:(?P<registry>(?=(?:[^/]*[.:][^/]*|localhost)/)[^/]+)/)?"
        r"(?:(?P<namespace>.+)/)?"
        r"(?P<name>[^/:@\s]+)"
        r"(?::(?P<tag>[^/@\s:]+))?"
        r"(?:@(?P<digest>[^\s@]+))?$"
    )
    
    reference: str = Field(
        ...,
        description="Original container image reference",
    )

    registry: Optional[str] = Field(
        default=None,
        description="Explicit image registry, including port when specified",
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

    @model_validator(mode="before")
    @classmethod
    def validate_model(cls, values: Any) -> Any:
        if not isinstance(values, str):
            return values

        pattern = cls._validation_pattern
        matches = pattern.fullmatch(values)

        if matches is None:
            raise ValueError("Invalid image reference")

        data = {
            "reference": values,
            **matches.groupdict(),
        }

        return data


class DockerMatchPort(BaseModel):
    target: int = Field(
        ...,
        description="Container port",
    )

    published: Optional[str] = Field(
        default=None,
        description="Published host port or range, when available",
    )

    host_ip: Optional[str] = Field(
        default=None,
        description="Host binding address, when available",
    )

    protocol: Optional[DockerPortProtocol] = Field(
        default=None,
        description="Transport protocol, when available",
    )


class DockerMatchMount(BaseModel):
    type: DockerMountType = Field(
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
