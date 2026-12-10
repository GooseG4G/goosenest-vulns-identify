from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field
from ..models import ScanError as EnvironmentError

__all__ = [
    "EnvironmentError", 
    "EnvironmentVariable", 
    "EnvironmentResult"
]


class EnvironmentVariable(BaseModel):
    key: Optional[str] = Field(
        default=None,
        description="Variable name, when parsed successfully",
    )

    value: Optional[str] = Field(
        default=None,
        description="Literal variable value without interpolation",
    )

    line: int = Field(
        ...,
        description="One-based starting line number of the variable binding",
    )

    error: Optional[EnvironmentError] = Field(
        default=None,
        description="Error encountered while parsing the variable",
    )


class EnvironmentResult(BaseModel):
    file: Path = Field(
        ...,
        description="Path to the env file",
    )

    variables: List[EnvironmentVariable] = Field(
        default_factory=list,
        description="Variables in source order, including duplicate names",
    )

    error: Optional[EnvironmentError] = Field(
        default=None,
        description="Error encountered while reading the env file",
    )
