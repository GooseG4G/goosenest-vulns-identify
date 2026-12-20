from typing import Dict, List, Optional, Tuple, TypeAlias

from .settings import ServiceTaskSettings

from workflow.matchers.docker.models import DockerMatchMount, DockerMatchPort
from workflow.matchers.models import MatchResult

__all__ = ["ServiceData", "ServiceItem"]

ServiceData: TypeAlias = Tuple[
    List[DockerMatchPort],
    List[DockerMatchMount],
    Dict[str, Optional[str]],
]

ServiceItem: TypeAlias = Tuple[
    str,
    ServiceTaskSettings,
    ServiceData,
    Tuple[MatchResult, ...],
]
