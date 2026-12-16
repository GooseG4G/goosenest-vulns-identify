from typing import Dict
from pydantic import BaseModel, ConfigDict, Field

from tasks.secrets.settings import SecretsTaskSettings
from tasks.services.settings import ServicesTaskSettings

__all__ = ["TasksSettings"]


class TasksSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    secrets: SecretsTaskSettings = Field(
        default_factory=SecretsTaskSettings,
        description="Secret detection settings",
    )

    services: ServicesTaskSettings = Field(
        default_factory=ServicesTaskSettings,
        description="Allowed access by Compose service",
    )
