from typing import List, Tuple

from pydantic import BaseModel, Field

from workflow.matchers.models import MatchResult

__all__ = ["ImageVersionResult"]


class ImageVersionResult(BaseModel):
    name: str = Field(
        ...,
        description="Image name",
    )

    sources: List[Tuple[MatchResult, ...]] = Field(
        default_factory=list,
        description="Sources with unpinned image declarations",
    )
