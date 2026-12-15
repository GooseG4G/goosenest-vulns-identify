from pydantic import BaseModel, Field

from .secrets import SecretsSettings
from .docker import DockerMatchersSettings

from matchers.nginx.settings import NginxSettings
from matchers.environment.settings import EnvironmentSettings
from matchers.requirements.settings import RequirementsSettings

__all__ = [
    "MatchersSettings",
]


class MatchersSettings(BaseModel):
    docker: DockerMatchersSettings = Field(
        default_factory=DockerMatchersSettings,
        description="Docker file matching settings",
    )

    requirements: RequirementsSettings = Field(
        default_factory=RequirementsSettings,
        description="Requirements file matching settings",
    )

    environment: EnvironmentSettings = Field(
        default_factory=EnvironmentSettings,
        description="Environment file matching settings",
    )

    nginx: NginxSettings = Field(
        default_factory=NginxSettings,
        description="Nginx file matching settings",
    )

    secrets: SecretsSettings = Field(
        default_factory=SecretsSettings,
        description="Secret matching settings",
    )
