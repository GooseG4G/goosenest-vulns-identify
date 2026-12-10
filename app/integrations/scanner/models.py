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
    error: Optional[ScanError] = Field(
        default=None,
        description="Error encountered while scanning",
    )
