import re
from functools import lru_cache

from pydantic import Field
from typing import List, Pattern

from settings import Settings

__all__ = ["RequirementsSettings", "get_requirements_settings"]


class RequirementsSettings(Settings):
    path_patterns: List[Pattern[str]] = Field(
        default_factory=lambda: [re.compile(r"(^|[\\/])requirements\.txt$")],
        alias="REQUIREMENT_PATH_PATTERNS",
        description="Regular expressions for requirements file paths",
    )


@lru_cache(maxsize=1)
def get_requirements_settings() -> RequirementsSettings:
    return RequirementsSettings()
