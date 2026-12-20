from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

__all__ = [
    "MatchError",
    "MatchResult",
    "FileMatch",
    "LineMatch",
]


class MatchError(BaseModel):
    type: str = Field(
        ...,
        description="Type of error",
    )

    message: str = Field(
        ...,
        description="Description of the error",
    )


class MatchResult(BaseModel):
    error: Optional[MatchError] = Field(
        default=None,
        description="Error encountered while scanning",
    )



class FileMatch(MatchResult):
    path: Optional[Path] = Field(
        default=None,
        description="Path to the scanned file",
    )


class LineMatch(MatchResult):
    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )
