from typing import Optional
from pydantic import Field

from .enums import NginxIssueType
from ..models import IssueTaskResult

__all__ = ["NginxIssueResult"]


class NginxIssueResult(IssueTaskResult):
    type: NginxIssueType = Field(
        ...,
        description="Nginx configuration issue type",
    )

    line: Optional[int] = Field(
        default=None,
        description="Nginx server block line",
    )

