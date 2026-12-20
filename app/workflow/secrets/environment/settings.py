from typing import List

from pydantic import BaseModel, Field

__all__ = ["SecretSettingsEnvironment"]


class SecretSettingsEnvironment(BaseModel):
    match: List[str] = Field(
        default_factory=list,
        description="Patterns for secret environment variable names",
    )

    ignore: List[str] = Field(
        default_factory=list,
        description="Patterns for ignored environment variable names",
    )
