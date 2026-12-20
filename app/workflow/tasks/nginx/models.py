from typing import Optional

from pydantic import Field

from ..models import IssueResult

__all__ = ["NginxIssue"]


class NginxIssue(IssueResult):
    line: Optional[int] = Field(default=None, description="Nginx server block line")
    service: str = Field(..., description="Compose service name")
