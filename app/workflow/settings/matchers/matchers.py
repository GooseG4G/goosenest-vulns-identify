from pydantic import BaseModel, Field

from .secrets import SecretsSettings
from .docker import DockerMatchersSettings

from workflow.matchers.nginx.settings import NginxMatcherSettings
from workflow.matchers.environment.settings import EnvironmentMatcherSettings
from workflow.matchers.requirements.settings import RequirementsMatcherSettings

__all__ = [
    "MatchersSettings",
]


class MatchersSettings(BaseModel):
    docker: DockerMatchersSettings = Field(
        default_factory=DockerMatchersSettings,
        description="Docker file matching settings",
    )

    requirements: RequirementsMatcherSettings = Field(
        default_factory=RequirementsMatcherSettings,
        description="Requirements file matching settings",
    )

    environment: EnvironmentMatcherSettings = Field(
        default_factory=EnvironmentMatcherSettings,
        description="Environment file matching settings",
    )

    nginx: NginxMatcherSettings = Field(
        default_factory=NginxMatcherSettings,
        description="Nginx file matching settings",
    )

    secrets: SecretsSettings = Field(
        default_factory=SecretsSettings,
        description="Secret matching settings",
    )
