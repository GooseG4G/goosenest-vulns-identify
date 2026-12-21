from typing import List, Tuple
from pydantic import BaseModel, Field

from .enums import PostgresIssueType
from workflow.matchers.models import MatchResult

__all__ = [
    "PostgresTaskIssue",
    "PostgresIssueResult",
]


class PostgresTaskIssue(BaseModel):
    type: PostgresIssueType = Field(
        ...,
        description="PostgreSQL configuration issue type",
    )

    sources: List[Tuple[MatchResult, ...]] = Field(
        default_factory=list,
        description="Sources where the issue was found",
    )


class PostgresIssueResult(BaseModel):
    issues: List[PostgresTaskIssue] = Field(
        default_factory=list,
        description="PostgreSQL configuration issues",
    )
