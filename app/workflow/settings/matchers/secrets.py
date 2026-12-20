from pydantic import BaseModel, Field

from workflow.matchers.secrets.content.settings import SecretContentMatcherSettings
from workflow.matchers.secrets.files.settings import SecretFileMatcherSettings

__all__ = ["SecretsSettings"]


class SecretsSettings(BaseModel):
    content: SecretContentMatcherSettings = Field(
        default_factory=SecretContentMatcherSettings,
        description="Secret content matching settings",
    )

    files: SecretFileMatcherSettings = Field(
        default_factory=SecretFileMatcherSettings,
        description="Secret file matching settings",
    )
