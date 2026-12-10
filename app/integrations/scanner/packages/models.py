from pydantic import Field
from typing import Optional

from ..models import ScanResult

__all__ = ["ScanPackage"]


class ScanPackage(ScanResult):
    name: Optional[str] = Field(
        default=None,
        description="Package name, when available",
    )

    version: Optional[str] = Field(
        default=None,
        description="Exact package version, when available",
    )

