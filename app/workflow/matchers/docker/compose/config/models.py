from __future__ import annotations

from pydantic import Field, model_validator
from typing import Dict, List, Optional

from ...models import DockerMatchImage, DockerMatchPort, DockerMatchMount

from ....models import FileMatch
from ....models import MatchResult

from integrations.docker.compose.models import (
    DockerComposeService,
    DockerComposeConfig,
)


__all__ = [
    "DockerComposeServiceMatch",
    "DockerComposeConfigMatch",
]


class DockerComposeServiceMatch(MatchResult, DockerComposeService):
    name: str = Field(
        default="",
        description="Compose service name",
    )

    image: Optional[DockerMatchImage] = Field(
        default=None,
        description="Parsed image reference",
    )

    ports: List[DockerMatchPort] = Field(
        default_factory=list,
        description="Normalized service ports",
    )

    volumes: List[DockerMatchMount] = Field(
        default_factory=list,
        description="Normalized service mounts",
    )


class DockerComposeConfigMatch(FileMatch, DockerComposeConfig):
    services: Dict[str, DockerComposeServiceMatch] = Field(
        default_factory=dict,
        description="Validated services keyed by name",
    )

    @model_validator(mode="after")
    def validate_services(self) -> DockerComposeConfigMatch:
        self.services = {
            name: service.model_copy(update={"name": name})
            for name, service in self.services.items()
        }

        return self
