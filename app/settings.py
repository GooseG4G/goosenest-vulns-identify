import re
from functools import lru_cache
from pathlib import Path
from typing import List, Pattern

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
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    project_root: Path = Field(
        ...,
        alias="PROJECT_ROOT",
        description="Root directory of the project to analyze",
    )

    exclude: List[Pattern[str]] = Field(
        default_factory=lambda: [
            re.compile(r"(^|/)(\.git|\.venv|venv|node_modules)(/|$)"),
            re.compile(
                r"(^|/)(__pycache__|\.mypy_cache|\.pytest_cache|\.ruff_cache)(/|$)"
            ),
            re.compile(r"(^|/)(dist|build)(/|$)"),
        ],
        alias="PROJECT_EXCLUDE",
        description="Regular expressions for ignored project paths",
    )


@lru_cache(maxsize=1)
def get_project_settings() -> ProjectSettings:
    return ProjectSettings()
