from typing import DefaultDict, List, Tuple, TypeAlias

from workflow.matchers.models import MatchResult

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch, DockerComposeServiceMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch, DockerfileStageMatch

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
