from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = [
    "ProjectSettings",
    "get_project_settings",
]


class ProjectSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    project_root: Path = Field(
        ...,
        alias="PROJECT_ROOT",
        description="Root directory of the project to analyze",
    )

    ignore: List[str] = Field(
        default=[
            ".git/",
            ".venv/",
            "venv/",
            "node_modules/",
            "__pycache__/",
            ".mypy_cache/",
            ".pytest_cache/",
            ".ruff_cache/",
            "dist/",
            "build/",
        ],
        alias="PROJECT_IGNORE",
        description="Git patterns for ignored project paths",
    )



@lru_cache(maxsize=1)
def get_project_settings() -> ProjectSettings:
    return ProjectSettings()
