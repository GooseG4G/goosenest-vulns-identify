from pathlib import Path

from typing import List, Set, Tuple
from pydantic import BaseModel, Field

from workflow.matchers.docker.models import DockerMatchPort
from workflow.matchers.models import MatchResult

__all__ = [
    "ServiceTaskSecrets",
    "ServiceTaskAccess",
    "ServiceTaskPermissions",
    "ServiceTaskViolation",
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


class ServiceTaskViolation(BaseModel):
    source: Tuple[MatchResult, ...] = Field(
        ...,
        description="Source of the service configuration",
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

    violations: List[ServiceTaskViolation] = Field(
        default_factory=list,
        description="Service violations by source",
    )
