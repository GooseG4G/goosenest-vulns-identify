from pydantic import Field
from typing import Optional

from ..models import ScanResult

__all__ = ["LineScan"]


class LineScan(ScanResult):
    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )
