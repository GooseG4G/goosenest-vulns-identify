from typing import List, Optional
from pydantic import BaseModel, Field

from ...models import ScanError, ScanResult
from ...packages.models import PackagesScan
from ..models import DockerImage

__all__ = [
    "DockerImageScan",
]


class DockerImageScan(ScanResult):
    image: DockerImage = Field(
        ...,
        description="Scanned container image",
    )

    apt: PackagesScan = Field(
        default_factory=PackagesScan,
        description="APT package scan result",
    )

    pip: PackagesScan = Field(
        default_factory=PackagesScan,
        description="pip package scan result",
    )

    apk: PackagesScan = Field(
        default_factory=PackagesScan,
        description="apk package scan result",
    )
