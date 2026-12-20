from pydantic import BaseModel, Field

from workflow.matchers.docker.compose.config.settings import DockerComposeConfigMatcherSettings
from workflow.matchers.docker.dockerfile.settings import DockerfileMatcherSettings

__all__ = ["DockerMatchersSettings"]


class DockerMatchersSettings(BaseModel):
    dockerfile: DockerfileMatcherSettings = Field(
        default_factory=DockerfileMatcherSettings,
        description="Dockerfile matching settings",
    )

    compose: DockerComposeConfigMatcherSettings = Field(
        default_factory=DockerComposeConfigMatcherSettings,
        description="Docker Compose matching settings",
    )
