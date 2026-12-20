from pathlib import Path

from typing import Any, List, Optional
from pydantic import BaseModel, Field, model_validator

__all__ = ["ProjectSettings"]


class ProjectSettings(BaseModel):
    root: Path = Field(
        ...,
        description="Root directory of the project to analyze",
    )

    ignore: List[str] = Field(
        default=[
            ".git/", ".venv/", "venv/", "node_modules/",
            "__pycache__/", ".mypy_cache/", ".pytest_cache/", ".ruff_cache/",
            "dist/", "build/",
        ],
        description="Git patterns for ignored project paths",
    )

    branch: Optional[str] = Field(
        default=None,
        description="Git branch to analyze; current branch when omitted",
    )

    @model_validator(mode="before")
    @classmethod
    def validate_project(cls, value: Any) -> Any:
        if isinstance(value, str):
            return {"root": value}

        return value
