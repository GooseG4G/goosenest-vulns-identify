from typing import List

from pydantic import BaseModel, Field

from ....sources.images.types import ImageSource

__all__ = ["ImageVersionResult"]


class ImageVersionResult(BaseModel):
    name: str = Field(
        ...,
        description="Image name",
    )

    sources: List[ImageSource] = Field(
        default_factory=list,
        description="Sources with unpinned image declarations",
    )
