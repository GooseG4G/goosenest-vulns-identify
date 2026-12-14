from pathlib import Path

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from .enums import CrossplaneStatus


__all__ = [
    "CrossplaneError",
    "CrossplaneConfig",
    "CrossplaneResult",
]


class CrossplaneError(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
    )

    file: Optional[Path] = Field(
        default=None,
        description="Path to the configuration file, when available",
    )

    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )

    message: str = Field(
        ...,
        alias="error",
        description="Configuration parsing error",
    )


class CrossplaneConfig(BaseModel):
    parsed: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Directives parsed from the configuration file",
    )

    errors: List[CrossplaneError] = Field(
        default_factory=list,
        description="Errors encountered while parsing the file",
    )


class CrossplaneResult(BaseModel):
    status: CrossplaneStatus = Field(
        ...,
        description="Configuration parsing status",
    )

    errors: List[CrossplaneError] = Field(
        default_factory=list,
        description="Errors encountered while parsing configuration files",
    )

    config: List[CrossplaneConfig] = Field(
        ...,
        min_length=1,
        description="Parsed configuration files",
    )
