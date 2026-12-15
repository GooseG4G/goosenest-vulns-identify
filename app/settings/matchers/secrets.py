from pydantic import BaseModel, Field

from matchers.secrets.content.settings import SecretContentSettings
from matchers.secrets.files.settings import SecretFileSettings

__all__ = ["SecretsSettings"]


class SecretsSettings(BaseModel):
    content: SecretContentSettings = Field(
        default_factory=SecretContentSettings,
        description="Secret content matching settings",
    )

    files: SecretFileSettings = Field(
        default_factory=SecretFileSettings,
        description="Secret file matching settings",
    )
