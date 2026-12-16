from pathlib import Path
from typing import Set

from pydantic import BaseModel, Field

__all__ = ["SecretsTaskResult"]


class SecretsTaskResult(BaseModel):
    environment: Set[str] = Field(
        default_factory=set,
        description="Names of potentially secret environment variables",
    )

    files: Set[Path] = Field(
        default_factory=set,
        description="Files matching secret filename and content checks",
    )
