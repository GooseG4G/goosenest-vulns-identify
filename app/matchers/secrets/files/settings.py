from typing import List

from pydantic import ConfigDict, Field

from ...settings import MatcherSettings

__all__ = ["SecretFileMatcherSettings"]


class SecretFileMatcherSettings(MatcherSettings):
    model_config = ConfigDict(
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    match: List[str] = Field(
        default=[
            "*.key",
            "*.priv",
            "*.pem",
            "*.p12",
            "*.pfx",
            "*password*",
            "*secret*",
            "*token*",
            "*credential*",
            "id_rsa",
            "id_ed25519",
            "id_ecdsa",
            "id_dsa",
        ],
        description="Git patterns for matching files",
    )

    ignore: List[str] = Field(
        default_factory=list,
        description="Git patterns for ignored paths",
    )
