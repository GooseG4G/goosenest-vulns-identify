from typing import List
from pydantic import BaseModel, Field

from ....sources.packages.types import PackageSource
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

    sources: List[PackageSource] = Field(
        default_factory=list,
        description="Sources with unpinned package declarations",
    )
