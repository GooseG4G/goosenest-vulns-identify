from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

__all__ = ["NginxIssue"]


class NginxIssue(BaseModel):
    type: str = Field(..., description="Issue type")
    description: str = Field(..., description="Issue description")
    path: Optional[Path] = Field(default=None, description="Source file path")
    line: Optional[int] = Field(default=None, description="Nginx server block line")
    service: str = Field(..., description="Compose service name")
