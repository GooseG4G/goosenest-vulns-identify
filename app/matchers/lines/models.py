from typing import Optional

from pydantic import Field

from ..models import MatchResult

__all__ = ["LineMatch"]


class LineMatch(MatchResult):
    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )
