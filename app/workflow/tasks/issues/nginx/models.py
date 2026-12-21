from pathlib import Path
from typing import List, Optional, Tuple
from pydantic import BaseModel, Field

from .enums import NginxIssueType
from workflow.matchers.models import MatchResult

__all__ = [
    "NginxTaskIssue",
    "NginxIssueResult",
]


class NginxTaskIssue(BaseModel):
    type: NginxIssueType = Field(
        ...,
        description="Nginx configuration issue type",
    )

    line: Optional[int] = Field(
        default=None,
        description="Nginx server block line",
    )

    sources: List[Tuple[MatchResult, ...]] = Field(
        default_factory=list,
        description="Sources where the issue was found",
    )


class NginxIssueResult(BaseModel):
    path: Path = Field(
        ...,
        description="Nginx configuration file path",
    )

    issues: List[NginxTaskIssue] = Field(
        default_factory=list,
        description="Issues found in the configuration file",
    )

