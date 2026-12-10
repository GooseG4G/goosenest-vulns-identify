from pydantic import Field
from typing import List, Optional

from ..models import ScanResult

__all__ = [
    "PackageScan", 
    "PackagesScan"
]


class PackageScan(ScanResult):
    name: Optional[str] = Field(
        default=None,
        description="Package name, when available",
    )

    version: Optional[str] = Field(
        default=None,
        description="Exact package version, when available",
    )

class PackagesScan(ScanResult):
    packages: List[PackageScan] = Field(
        default_factory=list,
        description="Scanned packages",
    )

