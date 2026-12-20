from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

__all__ = ["IssueResult"]


class IssueResult(BaseModel):
    type: str = Field(..., description="Issue type")
    description: str = Field(..., description="Issue description")
    path: Optional[Path] = Field(default=None, description="Source file path")
