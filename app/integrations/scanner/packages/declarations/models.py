
from pydantic import Field
from typing import List, Optional

from ..models import PackageScan

from ...models import ScanResult
from ...lines.models import LineScan

__all__ = [
    "PackageDeclarationScan",
    "PackageDeclarationsScan",
]


class PackageDeclarationScan(LineScan, PackageScan):
    reference: Optional[str] = Field(
        default=None,
        description="Original package declaration",
    )

    pinned: Optional[bool] = Field(
        default=None,
        description="Whether the declaration pins an exact version, when known",
    )

    specifier: List[str] = Field(
        default_factory=list,
        description="Package version constraints",
    )

class PackageDeclarationsScan(ScanResult):
    packages: List[PackageDeclarationScan] = Field(
        default_factory=list,
        description="Scanned package declarations",
    )

