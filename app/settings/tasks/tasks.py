from pydantic import BaseModel, Field

from .issues import IssuesSettings

__all__ = ["TasksSettings"]


class TasksSettings(BaseModel):
    issues: IssuesSettings = Field(
        default_factory=IssuesSettings,
        description="Configuration issue checks",
    )
