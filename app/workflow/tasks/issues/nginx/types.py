from typing import Tuple, TypeAlias

from workflow.matchers.docker.compose.config.models import (
    DockerComposeConfigMatch,
    DockerComposeServiceMatch,
)
from workflow.matchers.docker.models import DockerMatchMount
from workflow.matchers.nginx.models import NginxMatch

__all__ = [
    "NginxIssueItem",
]


NginxIssueItem: TypeAlias = Tuple[
    DockerComposeServiceMatch,
    DockerComposeConfigMatch,
    DockerMatchMount,
    NginxMatch,
]
