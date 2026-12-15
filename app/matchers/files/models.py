from pathlib import Path
from typing import Optional

from pydantic import Field

from ..models import MatchResult

__all__ = ["FileMatch"]


class FileMatch(MatchResult):
    path: Optional[Path] = Field(
        default=None,
        description="Path to the scanned file",
    )
