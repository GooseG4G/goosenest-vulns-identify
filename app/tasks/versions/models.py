from typing import Optional

from pydantic import Field

from ..models import IssueResult

__all__ = ["VersionIssue"]


class VersionIssue(IssueResult):
    reference: str = Field(..., description="Package or image reference")
    line: Optional[int] = Field(default=None, description="Source line number")
    service: Optional[str] = Field(default=None, description="Compose service name")
