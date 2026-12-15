
from typing import List

from pydantic import ConfigDict, Field

from ..settings import MatcherSettings

__all__ = ["EnvironmentSettings"]


class EnvironmentSettings(MatcherSettings):
    model_config = ConfigDict(
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    match: List[str] = Field(
        default=[
            '.env',
        ],
        description="Git patterns for matching files",
    )

    ignore: List[str] = Field(
        default_factory=list,
        description="Git patterns for ignored paths",
    )
