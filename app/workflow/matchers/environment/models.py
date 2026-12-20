from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field

from ..models import FileMatch
from ..models import LineMatch
from ..models import MatchError, MatchResult

__all__ = [
    "MatchError",
    "EnvironmentVariableMatch",
    "EnvironmentMatch"
]


class EnvironmentVariableMatch(LineMatch):
    key: Optional[str] = Field(
        default=None,
        description="Variable name, when parsed successfully",
    )

    value: Optional[str] = Field(
        default=None,
        description="Literal variable value without interpolation",
    )


class EnvironmentMatch(FileMatch):
    variables: List[EnvironmentVariableMatch] = Field(
        default_factory=list,
        description="Variables in source order, including duplicate names",
    )
