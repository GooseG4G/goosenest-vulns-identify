from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

from ..files.models import FileScan

__all__ = [
    "NginxNode",
    "NginxScan",
]


class NginxNode(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
    )

    args: List[str] = Field(
        default_factory=list,
        description="Directive arguments",
    )

    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )

    name: str = Field(
        ...,
        alias="directive",
        description="Nginx directive name",
    )

    nodes: List[NginxNode] = Field(
        default_factory=list,
        alias="block",
        description="Directives contained in the block",
    )


class NginxScan(FileScan):
    nodes: List[NginxNode] = Field(
        default_factory=list,
        description="Directives parsed from the configuration file",
    )
