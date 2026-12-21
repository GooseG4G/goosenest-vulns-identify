from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

__all__ = ["PostgresIssue"]


class PostgresIssue(BaseModel):
    path: Optional[Path] = Field(
        default=None,
        description="Compose configuration path, when available",
    )

    service: str = Field(
        ...,
        description="Compose service name",
    )

    container: Optional[str] = Field(
        default=None,
        description="Container name, when checking a running container",
    )
