from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

__all__ = [
    "OsvEntity",
    "OsvPackage",
    "OsvQuery",
    "OsvBatchQuery",
    "OsvReference",
    "OsvSeverity",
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


class OsvReference(OsvEntity):
    type: str = Field(
        ...,
        description="OSV reference category",
    )

    url: str = Field(
        ...,
        description="External vulnerability reference URL",
    )


class OsvSeverity(OsvEntity):
    type: str = Field(
        ...,
        description="Severity scoring system, such as CVSS_V3",
    )

    score: str = Field(
        ...,
        description="Severity score or vector",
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

    details: Optional[str] = Field(
        default=None,
        description="Detailed vulnerability description",
    )

    published: Optional[str] = Field(
        default=None,
        description="Original publication timestamp",
    )

    modified: Optional[str] = Field(
        default=None,
        description="Last modification timestamp",
    )

    withdrawn: Optional[str] = Field(
        default=None,
        description="Withdrawal timestamp when the vulnerability was withdrawn",
    )

    references: List[OsvReference] = Field(
        default_factory=list,
        description="External vulnerability references",
    )

    severity: List[OsvSeverity] = Field(
        default_factory=list,
        description="CVSS and other severity scores",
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
