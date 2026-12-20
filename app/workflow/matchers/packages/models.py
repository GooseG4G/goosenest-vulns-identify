from pydantic import Field
from typing import List, Optional

from ..models import MatchResult

__all__ = [
    "PackageMatch",
    "PackagesMatch"
]


class PackageMatch(MatchResult):
    name: Optional[str] = Field(
        default=None,
        description="Package name, when available",
    )

    version: Optional[str] = Field(
        default=None,
        description="Exact package version, when available",
    )

class PackagesMatch(MatchResult):
    packages: List[PackageMatch] = Field(
        default_factory=list,
        description="Scanned packages",
    )

