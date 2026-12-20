from typing import Dict
from pydantic import BaseModel, ConfigDict, Field

from workflow.tasks.services.settings import ServiceTaskSettings

__all__ = ["TasksSettings"]


class TasksSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    services: Dict[str, ServiceTaskSettings] = Field(
        default_factory=dict,
        description="Allowed access by Compose service",
    )
