from typing import Dict, List, Optional

from pydantic import Field

from integrations.docker.compose.models import DockerComposeContainer
from integrations.docker.models import DockerContainerInspect

from ...models import DockerMatchMount, DockerMatchPort
from ....models import FileMatch
from ....models import MatchResult
from ....packages.models import PackagesMatch

__all__ = ["DockerComposeContainerMatch", "DockerComposeContainersMatch"]


class DockerComposeContainerMatch(MatchResult):
    container: Optional[DockerComposeContainer] = Field(
        default=None,
        description="Container returned by Compose, when available",
    )

    inspect: Optional[DockerContainerInspect] = Field(
        default=None,
        description="Container configuration, when available",
    )

    environment: Dict[str, Optional[str]] = Field(
        default_factory=dict,
        description="Container environment variables",
    )

    ports: List[DockerMatchPort] = Field(
        default_factory=list,
        description="Container port bindings",
    )

    mounts: List[DockerMatchMount] = Field(
        default_factory=list,
        description="Container mounts",
    )

    apt: PackagesMatch = Field(
        default_factory=PackagesMatch,
        description="APT package scan result",
    )

    pip: PackagesMatch = Field(
        default_factory=PackagesMatch,
        description="PIP package scan result",
    )

    apk: PackagesMatch = Field(
        default_factory=PackagesMatch,
        description="APK package scan result",
    )


class DockerComposeContainersMatch(FileMatch):
    containers: List[DockerComposeContainerMatch] = Field(
        default_factory=list,
        description="Running containers of the Compose project",
    )
