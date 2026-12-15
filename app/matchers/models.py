from typing import Optional

from pydantic import BaseModel, Field

__all__ = [
    "MatchError",
    "MatchResult",
]


class MatchError(BaseModel):
    type: str = Field(
        ...,
        description="Type of error",
    )

    message: str = Field(
        ...,
        description="Description of the error",
    )


class MatchResult(BaseModel):
    error: Optional[MatchError] = Field(
        default=None,
        description="Error encountered while scanning",
    )
