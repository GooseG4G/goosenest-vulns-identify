from typing import List, Optional

from pydantic import Field

from ..models import DockerImage

from ...files.models import FileMatch
from ...lines.models import LineMatch

from ...packages.declarations.models import PackageDeclarationsMatch

__all__ = [
    "DockerfileStage",
    "DockerfileRun",
    "DockerfileMatch",
]


class DockerfileStage(LineMatch):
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


class DockerfileRun(LineMatch):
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
    stages: List[DockerfileStage] = Field(
        default_factory=list,
        description="Build stages in declaration order",
    )

    runs: List[DockerfileRun] = Field(
        default_factory=list,
        description="RUN instructions in declaration order",
    )
