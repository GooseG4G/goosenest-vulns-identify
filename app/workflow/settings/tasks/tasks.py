from typing import Dict
from pydantic import BaseModel, ConfigDict, Field

from workflow.tasks.secrets.settings import SecretsTaskSettings
from workflow.tasks.services.settings import ServiceTaskSettings

__all__ = ["TasksSettings"]


class TasksSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    secrets: SecretsTaskSettings = Field(
        default_factory=SecretsTaskSettings,
        description="Secret detection settings",
    )

    services: Dict[str, ServiceTaskSettings] = Field(
        default_factory=dict,
        description="Allowed access by Compose service",
    )
