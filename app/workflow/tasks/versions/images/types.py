from typing import DefaultDict, List, Tuple, TypeAlias

from ....sources.images.types import ImageSource

from workflow.matchers.docker.compose.models import DockerComposeMatch, DockerComposeService
from workflow.matchers.docker.dockerfile.models import DockerfileMatch, DockerfileStage

ImageVersionSourcesByName: TypeAlias = DefaultDict[
    str, 
    List[ImageSource],
]

DockerfileStageItem: TypeAlias = Tuple[
    DockerfileStage,
    DockerfileMatch,
]

ComposeServiceItem: TypeAlias = Tuple[
    str,
    DockerComposeService,
    DockerComposeMatch,
]
