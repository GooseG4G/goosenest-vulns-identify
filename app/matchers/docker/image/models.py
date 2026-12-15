from typing import List, Optional
from pydantic import BaseModel, Field

from ...models import MatchError, MatchResult
from ...packages.models import PackagesMatch
from ..models import DockerImage

__all__ = [
    "DockerImageMatch",
]


class DockerImageMatch(MatchResult):
    image: DockerImage = Field(
        ...,
        description="Scanned container image",
    )

    apt: PackagesMatch = Field(
        default_factory=PackagesMatch,
        description="APT package scan result",
    )

    pip: PackagesMatch = Field(
        default_factory=PackagesMatch,
        description="pip package scan result",
    )

    apk: PackagesMatch = Field(
        default_factory=PackagesMatch,
        description="apk package scan result",
    )
