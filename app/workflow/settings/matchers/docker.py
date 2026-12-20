from pydantic import BaseModel, Field

from workflow.matchers.docker.compose.settings import DockerComposeMatcherSettings
from workflow.matchers.docker.dockerfile.settings import DockerfileMatcherSettings

__all__ = ["DockerMatchersSettings"]


class DockerMatchersSettings(BaseModel):
    dockerfile: DockerfileMatcherSettings = Field(
        default_factory=DockerfileMatcherSettings,
        description="Dockerfile matching settings",
    )

    compose: DockerComposeMatcherSettings = Field(
        default_factory=DockerComposeMatcherSettings,
        description="Docker Compose matching settings",
    )
