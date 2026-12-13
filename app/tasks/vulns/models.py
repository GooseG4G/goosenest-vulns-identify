from typing import List

from pydantic import BaseModel, Field

from integrations.osv.query.models import OsvQueryResponse

from .sources.types import VulnSource

__all__ = [
    "VulnPackageResult",
    "VulnResult",
]


class VulnPackageResult(BaseModel):
    name: str = Field(
        ...,
        description="Package name",
    )

    version: str = Field(
        ...,
        description="Package version",
    )

    sources: List[VulnSource] = Field(
        default_factory=list,
        description="Locations where the package was discovered",
    )

    result: OsvQueryResponse = Field(
        ...,
        description="Vulnerabilities returned for the package",
    )


class VulnResult(BaseModel):
    packages: List[VulnPackageResult] = Field(
        default_factory=list,
        description="Package vulnerability results",
    )
