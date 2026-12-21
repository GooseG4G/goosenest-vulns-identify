from pathlib import Path
from typing import Dict, List, Tuple, TypeAlias

from workflow.matchers.docker.compose.config.models import (
    DockerComposeConfigMatch,
    DockerComposeServiceMatch,
)
from workflow.matchers.docker.models import DockerMatchMount
from workflow.matchers.nginx.models import NginxMatch
from workflow.matchers.models import MatchResult

__all__ = [
    "NginxSourceItem",
    "NginxSourcesByPath",
]


NginxSourceItem: TypeAlias = Tuple[
    DockerComposeServiceMatch,
    DockerComposeConfigMatch,
    DockerMatchMount,
    NginxMatch,
]

NginxSourcesByPath: TypeAlias = Dict[
    Path,
    List[Tuple[MatchResult, ...]],
]
