from typing import Optional
from pydantic import BaseModel, Field

__all__ = [
    "ScanError", 
    "ScanResult"
]


class ScanError(BaseModel):
    type: str = Field(
        ...,
        description="Type of error",
    )

    message: str = Field(
        ...,
        description="Description of the error",
    )


class ScanResult(BaseModel):
    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )

    error: Optional[ScanError] = Field(
        default=None,
        description="Error encountered while scanning",
    )
