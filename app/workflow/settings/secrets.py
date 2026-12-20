from pydantic import BaseModel, Field

from workflow.secrets.environment.settings import SecretSettingsEnvironment

__all__ = ["SecretsSettings"]


class SecretsSettings(BaseModel):
    environment: SecretSettingsEnvironment = Field(
        default_factory=SecretSettingsEnvironment,
        description="Secret environment variable matching settings",
    )
