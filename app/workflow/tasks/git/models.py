from typing import List
from pydantic import BaseModel, Field

from workflow.matchers.secrets.content.models import SecretsContentMatch

__all__ = [
    "GitTaskCommit",
    "GitTaskResult",
]


class GitTaskCommit(BaseModel):
    id: str = Field(
        ...,
        description="Git commit identifier",
    )

    secrets: List[SecretsContentMatch] = Field(
        default_factory=list,
        description="Potential secrets found in the commit",
    )


class GitTaskResult(BaseModel):
    branch: str = Field(
        ...,
        description="Git branch analyzed",
    )

    secrets: List[SecretsContentMatch] = Field(
        default_factory=list,
        description="Potential secrets found in currently tracked files",
    )

    history: List[GitTaskCommit] = Field(
        default_factory=list,
        description="Results for commits in the branch history",
    )
