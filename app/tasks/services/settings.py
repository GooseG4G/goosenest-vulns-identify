from typing import Any, Dict, List
from pydantic import BaseModel, ConfigDict, Field, model_validator

__all__ = [
    "ServiceTaskSecrets",
    "ServiceTaskSettings",
    "ServicesTaskSettings",
]


class ServiceTaskSecrets(BaseModel):
    environment: List[str] = Field(
        default_factory=list,
        description="Secret environment variables allowed for the service",
    )

    mounts: List[str] = Field(
        default_factory=list,
        description="Secret files allowed to be mounted by the service",
    )


class ServiceTaskSettings(BaseModel):
    ports: List[int] = Field(
        default_factory=list,
        description="Published ports allowed for the service",
    )

    secrets: ServiceTaskSecrets = Field(
        default_factory=ServiceTaskSecrets,
        description="Secret access allowed for the service",
    )

    @model_validator(mode="before")
    @classmethod
    def validate_service(cls, value: Any) -> Any:
        if value is None:
            return {}

        return value


class ServicesTaskSettings(BaseModel):
    model_config = ConfigDict(extra="allow")

    __pydantic_extra__: Dict[str, ServiceTaskSettings] = Field(
        init=False,
        description="Settings keyed by Compose service name",
    )
