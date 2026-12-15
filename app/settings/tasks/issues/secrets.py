from pydantic import BaseModel, Field

from tasks.issues.secrets.environment.settings import IssuesEnvironmentSettings
from tasks.issues.secrets.files.settings import IssuesSecretFilesSettings

__all__ = ["SecretIssuesSettings"]


class SecretIssuesSettings(BaseModel):
    environment: IssuesEnvironmentSettings = Field(
        default_factory=IssuesEnvironmentSettings,
        description="Secret environment variable checks",
    )

    files: IssuesSecretFilesSettings = Field(
        default_factory=IssuesSecretFilesSettings,
        description="Secret file access checks",
    )
