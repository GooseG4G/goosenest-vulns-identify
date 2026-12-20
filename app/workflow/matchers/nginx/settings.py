
from typing import List

from pydantic import ConfigDict, Field

from ..settings import MatcherSettings

__all__ = ["NginxMatcherSettings"]


class NginxMatcherSettings(MatcherSettings):
    model_config = ConfigDict(
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    match: List[str] = Field(
        default=[
            "**/nginx/nginx.conf",
            "**/nginx/conf.d/*.conf",
        ],
        description="Git patterns for matching files",
    )

    ignore: List[str] = Field(
        default_factory=list,
        description="Git patterns for ignored paths",
    )
