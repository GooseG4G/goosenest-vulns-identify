from pathlib import Path

from typing import Literal, Optional
from pydantic import BaseModel, Field

from .enums import ImageSourceType

__all__ = [
    "DockerfileImageSource",
    "DockerComposeImageSource",
]


class DockerfileImageSource(BaseModel):
    type: Literal[ImageSourceType.DOCKERFILE] = Field(
        default=ImageSourceType.DOCKERFILE,
        description="Source type",
    )

    reference: Optional[str] = Field(
        default=None,
        description="Original image reference, when available",
    )

    path: Optional[Path] = Field(
        default=None,
        description="Path to the Dockerfile, when available",
    )

    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )


class DockerComposeImageSource(BaseModel):
    type: Literal[ImageSourceType.COMPOSE] = Field(
        default=ImageSourceType.COMPOSE,
        description="Source type",
    )

    reference: Optional[str] = Field(
        default=None,
        description="Original image reference, when available",
    )

    path: Optional[Path] = Field(
        default=None,
        description="Path to the Compose file, when available",
    )

    service: str = Field(
        ...,
        description="Compose service name",
    )
