from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field

from ..files.models import FileMatch
from ..lines.models import LineMatch
from ..models import MatchError, MatchResult

__all__ = [
    "MatchError",
    "EnvironmentVariable",
    "EnvironmentMatch"
]


class EnvironmentVariable(LineMatch):
    key: Optional[str] = Field(
        default=None,
        description="Variable name, when parsed successfully",
    )

    value: Optional[str] = Field(
        default=None,
        description="Literal variable value without interpolation",
    )


class EnvironmentMatch(FileMatch):
    variables: List[EnvironmentVariable] = Field(
        default_factory=list,
        description="Variables in source order, including duplicate names",
    )
