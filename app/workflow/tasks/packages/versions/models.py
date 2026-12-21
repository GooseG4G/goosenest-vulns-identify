from typing import List, Tuple
from pydantic import BaseModel, Field

from workflow.matchers.models import MatchResult
from workflow.matchers.packages.enums import PackageManager

__all__ = ["PackageVersionResult"]


class PackageVersionResult(BaseModel):
    name: str = Field(
        ...,
        description="Package name",
    )

    manager: PackageManager = Field(
        ...,
        description="Package manager",
    )

    sources: List[Tuple[MatchResult, ...]] = Field(
        default_factory=list,
        description="Sources with unpinned package declarations",
    )
