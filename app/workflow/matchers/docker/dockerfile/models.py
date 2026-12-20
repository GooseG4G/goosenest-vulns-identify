from typing import List, Optional

from pydantic import Field

from ..models import DockerMatchImage

from ...models import FileMatch
from ...models import LineMatch

from ...packages.declarations.models import PackageDeclarationsMatch

__all__ = [
    "DockerfileStageMatch",
    "DockerfileRunMatch",
    "DockerfileMatch",
]


class DockerfileStageMatch(LineMatch):
    reference: Optional[str] = Field(
        default=None,
        description="Original FROM instruction",
    )

    alias: Optional[str] = Field(
        default=None,
        description="Stage alias declared with AS",
    )

    image: Optional[DockerMatchImage] = Field(
        default=None,
        description="Parsed reference syntax without resolving stage aliases; absent for scratch and variables",
    )


class DockerfileRunMatch(LineMatch):
    reference: Optional[str] = Field(
        default=None,
        description="Original RUN instruction",
    )

    apt: PackageDeclarationsMatch = Field(
        default_factory=PackageDeclarationsMatch,
        description="APT package declarations",
    )

    pip: PackageDeclarationsMatch = Field(
        default_factory=PackageDeclarationsMatch,
        description="pip package declarations",
    )


class DockerfileMatch(FileMatch):
    stages: List[DockerfileStageMatch] = Field(
        default_factory=list,
        description="Build stages in declaration order",
    )

    runs: List[DockerfileRunMatch] = Field(
        default_factory=list,
        description="RUN instructions in declaration order",
    )
