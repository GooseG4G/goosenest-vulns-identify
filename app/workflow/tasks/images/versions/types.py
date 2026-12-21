from typing import DefaultDict, List, Tuple, TypeAlias

from workflow.matchers.docker.compose.config.models import (
    DockerComposeConfigMatch,
    DockerComposeServiceMatch,
)

from workflow.matchers.docker.dockerfile.models import (
    DockerfileMatch,
    DockerfileStageMatch,
)

from workflow.matchers.models import MatchResult


__all__ = [
    "ImageVersionSourcesByName",
    "DockerfileStageItem",
    "ComposeServiceItem",
]


ImageVersionSourcesByName: TypeAlias = DefaultDict[
    str, 
    List[Tuple[MatchResult, ...]],
]

DockerfileStageItem: TypeAlias = Tuple[
    DockerfileStageMatch,
    DockerfileMatch,
]

ComposeServiceItem: TypeAlias = Tuple[
    str,
    DockerComposeServiceMatch,
    DockerComposeConfigMatch,
]
