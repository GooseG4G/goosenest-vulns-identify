from typing import List, Optional

from pydantic import Field

from ..models import OsvEntity

__all__ = [
    "OsvVulnReference",
    "OsvVulnSeverity",
    "OsvVulnEntity",
]


class OsvVulnReference(OsvEntity):
    type: str = Field(
        ...,
        description="OSV reference category",
    )

    url: str = Field(
        ...,
        description="External vulnerability reference URL",
    )


class OsvVulnSeverity(OsvEntity):
    type: str = Field(
        ...,
        description="Severity scoring system, such as CVSS_V3",
    )

    score: str = Field(
        ...,
        description="Severity score or vector",
    )


class OsvVulnEntity(OsvEntity):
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

    references: List[OsvVulnReference] = Field(
        default_factory=list,
        description="External vulnerability references",
    )

    severity: List[OsvVulnSeverity] = Field(
        default_factory=list,
        description="CVSS and other severity scores",
    )
