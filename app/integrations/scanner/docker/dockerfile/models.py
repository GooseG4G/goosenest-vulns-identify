from pydantic import Field
from typing import List, Optional

from ..models import DockerImage

from ...files.models import FileScan
from ...lines.models import LineScan

from ...packages.declarations.models import PackageDeclarationsScan

__all__ = [
    "DockerfileStage",
    "DockerfileRun",
    "DockerfileScan",
]


class DockerfileStage(LineScan):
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


class DockerfileRun(LineScan):
    reference: Optional[str] = Field(
        default=None,
        description="Original RUN instruction",
    )

    apt: PackageDeclarationsScan = Field(
        default_factory=PackageDeclarationsScan,
        description="APT package declarations",
    )

    pip: PackageDeclarationsScan = Field(
        default_factory=PackageDeclarationsScan,
        description="pip package declarations",
    )


class DockerfileScan(FileScan):
    stages: List[DockerfileStage] = Field(
        default_factory=list,
        description="Build stages in declaration order",
    )

    runs: List[DockerfileRun] = Field(
        default_factory=list,
        description="RUN instructions in declaration order",
    )
