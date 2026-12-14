from pydantic import Field
from typing import List, Optional

from ..models import OsvEntity
from ..vulns.models import OsvVulnEntity

__all__ = [
    "OsvQueryPackage",
    "OsvQueryRequest",
    "OsvQueryResponse",
]


class OsvQueryPackage(OsvEntity):
    name: str = Field(
        ...,
        description="Package name in the specified ecosystem",
    )

    ecosystem: str = Field(
        ...,
        description="OSV package ecosystem",
    )

    purl: Optional[str] = Field(
        default=None,
        description="Package URL",
    )


class OsvQueryRequest(OsvEntity):
    package: OsvQueryPackage = Field(
        ...,
        description="Package to query",
    )

    version: str = Field(
        ...,
        description="Installed package version",
    )

    page: Optional[str] = Field(
        default=None,
        alias="page_token",
        description="Token for the next page of query results",
    )


class OsvQueryResponse(OsvEntity):
    vulns: List[OsvVulnEntity] = Field(
        default_factory=list,
        description="Vulnerabilities matching one query",
    )

    next: Optional[str] = Field(
        default=None,
        alias="next_page_token",
        description="Token for the next page of vulnerability results",
    )
