from ..files.models import FileScan
from ..lines.models import LineScan
from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field
from ..models import ScanError, ScanResult

__all__ = [
    "ScanError", 
    "EnvironmentVariable", 
    "EnvironmentScan"
]


class EnvironmentVariable(LineScan):
    key: Optional[str] = Field(
        default=None,
        description="Variable name, when parsed successfully",
    )

    value: Optional[str] = Field(
        default=None,
        description="Literal variable value without interpolation",
    )


class EnvironmentScan(FileScan):
    variables: List[EnvironmentVariable] = Field(
        default_factory=list,
        description="Variables in source order, including duplicate names",
    )
