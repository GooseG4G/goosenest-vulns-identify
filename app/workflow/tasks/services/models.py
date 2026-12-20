from pathlib import Path

from typing import List, Optional, Set
from pydantic import BaseModel, Field

from workflow.matchers.docker.models import DockerMatchPort

__all__ = [
    "ServiceTaskSecrets",
    "ServiceTaskAccess",
    "ServiceTaskPermissions",
    "ServiceTaskCompose",
    "ServiceTaskResult",
]


class ServiceTaskAccess(BaseModel):
    environment: Set[str] = Field(
        default_factory=set,
        description="Secret variables not allowed for the service",
    )

    mounts: Set[Path] = Field(
        default_factory=set,
        description="Secret files not allowed to be mounted",
    )


class ServiceTaskPermissions(BaseModel):
    mounts: Set[Path] = Field(
        default_factory=set,
        description="Secret files mounted with write access",
    )


class ServiceTaskSecrets(BaseModel):
    access: ServiceTaskAccess = Field(
        default_factory=ServiceTaskAccess,
        description="Secrets not allowed for the service",
    )

    permissions: ServiceTaskPermissions = Field(
        default_factory=ServiceTaskPermissions,
        description="Secret access permission findings",
    )


class ServiceTaskCompose(BaseModel):
    path: Optional[Path] = Field(
        default=None,
        description="Path to the Compose file",
    )

    ports: List[DockerMatchPort] = Field(
        default_factory=list,
        description="Published ports not allowed for the service",
    )

    secrets: ServiceTaskSecrets = Field(
        default_factory=ServiceTaskSecrets,
        description="Secret access findings",
    )


class ServiceTaskResult(BaseModel):
    name: str = Field(
        ...,
        description="Compose service name",
    )

    compose: List[ServiceTaskCompose] = Field(
        default_factory=list,
        description="Service findings by Compose file",
    )
