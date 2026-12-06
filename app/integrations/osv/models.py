from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

__all__ = [
    "OsvEntity",
    "OsvPackage",
    "OsvQuery",
    "OsvBatchQuery",
    "OsvVulnerability",
    "OsvQueryResult",
    "OsvBatchResult",
]


class OsvEntity(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
        serialize_by_alias=True,
    )


class OsvPackage(OsvEntity):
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


class OsvQuery(OsvEntity):
    package: OsvPackage = Field(
        ...,
        description="Package to query",
    )

    version: str = Field(
        ...,
        description="Installed package version",
    )


class OsvBatchQuery(OsvEntity):
    queries: List[OsvQuery] = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="OSV package version queries",
    )


class OsvVulnerability(OsvEntity):
    id: str = Field(
        ...,
        description="OSV vulnerability identifier",
    )

    aliases: List[str] = Field(
        default_factory=list,
        description="Alternative vulnerability identifiers",
    )

    summary: Optional[str] = Field(
        default=None,
        description="Vulnerability summary",
    )

    modified: Optional[str] = Field(
        default=None,
        description="Last modification timestamp",
    )


class OsvQueryResult(OsvEntity):
    vulns: List[OsvVulnerability] = Field(
        default_factory=list,
        description="Vulnerabilities matching one query",
    )


class OsvBatchResult(OsvEntity):
    results: List[OsvQueryResult] = Field(
        default_factory=list,
        description="Results matching batch query order",
    )
