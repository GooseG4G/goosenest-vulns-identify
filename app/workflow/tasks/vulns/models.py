from typing import List, Optional
from pydantic import BaseModel, Field

from ...sources.packages.types import PackageSource

__all__ = [
    "VulnPackage",
    "VulnResult",
]


class VulnPackage(BaseModel):
    name: str = Field(
        ...,
        description="Package name",
    )

    version: str = Field(
        ...,
        description="Package version",
    )

    sources: List[PackageSource] = Field(
        default_factory=list,
        description="Locations where the package was discovered",
    )


class VulnResult(BaseModel):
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

    packages: List[VulnPackage] = Field(
        default_factory=list,
        description="Packages affected by the vulnerability",
    )
