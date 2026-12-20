from typing import Any

from pydantic import BaseModel, Field, model_validator

__all__ = ["GitSettings"]


class GitSettings(BaseModel):
    binary: str = Field(
        default="git",
        description="Git CLI executable",
    )

    depth: int = Field(
        default=5,
        ge=1,
        description="Git history depth for analysis",
    )

    @model_validator(mode="before")
    @classmethod
    def validate_git(cls, value: Any) -> Any:
        if value is None:
            return {}

        if isinstance(value, str):
            return {"binary": value}

        return value
