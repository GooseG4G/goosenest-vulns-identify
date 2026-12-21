from enum import StrEnum

from typing import Tuple
from pydantic import BaseModel, Field

from workflow.matchers.models import MatchResult

__all__ = ["IssueTaskResult"]


class IssueTaskResult(BaseModel):
    type: StrEnum = Field(
        ...,
        description="Issue type",
    )

    source: Tuple[MatchResult, ...] = Field(
        ...,
        description="Source of the issue",
    )
