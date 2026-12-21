from typing import List, Optional, Tuple
from pydantic import BaseModel, Field

from workflow.matchers.models import MatchResult

__all__ = [
    "VulnTaskPackage",
    "PackageVulnResult",
]


class VulnTaskPackage(BaseModel):
    name: str = Field(
        ...,
        description="Package name",
    )

    version: str = Field(
        ...,
        description="Package version",
    )

    sources: List[Tuple[MatchResult, ...]] = Field(
        default_factory=list,
        description="Locations where the package was discovered",
    )


class PackageVulnResult(BaseModel):
    id: str = Field(
        ...,
        description="Vulnerability identifier",
    )

    summary: Optional[str] = Field(
        default=None,
        description="Short vulnerability description",
    )

    details: Optional[str] = Field(
        default=None,
        description="Detailed vulnerability description",
    )

    packages: List[VulnTaskPackage] = Field(
        default_factory=list,
        description="Packages affected by the vulnerability",
    )
