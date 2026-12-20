from typing import List

from pydantic import BaseModel, Field

from workflow.matchers.secrets.content.models import SecretsContentMatch
from workflow.matchers.secrets.files.models import SecretFileMatch

__all__ = [
    "GitTaskSecrets",
    "GitTaskCommit",
    "GitTaskResult",
]


class GitTaskSecrets(BaseModel):
    files: List[SecretFileMatch] = Field(
        default_factory=list,
        description="Files matching secret filename patterns",
    )

    content: List[SecretsContentMatch] = Field(
        default_factory=list,
        description="Potential secrets found in file contents",
    )


class GitTaskCommit(BaseModel):
    id: str = Field(
        ...,
        description="Git commit identifier",
    )

    secrets: GitTaskSecrets = Field(
        default_factory=GitTaskSecrets,
        description="Potential secrets found in the commit",
    )


class GitTaskResult(BaseModel):
    branch: str = Field(
        ...,
        description="Git branch analyzed",
    )

    secrets: GitTaskSecrets = Field(
        default_factory=GitTaskSecrets,
        description="Potential secrets found in currently tracked files",
    )

    history: List[GitTaskCommit] = Field(
        default_factory=list,
        description="Results for commits in the branch history",
    )
