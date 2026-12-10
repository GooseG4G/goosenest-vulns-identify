from pathlib import Path

from pydantic import Field
from typing import Optional

from ..models import ScanResult

__all__ = ["FileScan"]


class FileScan(ScanResult):
    path: Optional[Path] = Field(
        default=None,
        description="Path to the scanned file",
    )
