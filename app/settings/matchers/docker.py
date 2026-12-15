from pydantic import BaseModel, Field

from matchers.docker.compose.settings import DockerComposeSettings
from matchers.docker.dockerfile.settings import DockerfileSettings

__all__ = ["DockerMatchersSettings"]


class DockerMatchersSettings(BaseModel):
    dockerfile: DockerfileSettings = Field(
        default_factory=DockerfileSettings,
        description="Dockerfile matching settings",
    )

    compose: DockerComposeSettings = Field(
        default_factory=DockerComposeSettings,
        description="Docker Compose matching settings",
    )
