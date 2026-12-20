from pathlib import Path
from typing import Optional, Tuple, TypeAlias

from .settings import ServiceTaskSettings

from workflow.matchers.docker.compose.models import DockerComposeService

__all__ = ["ComposeServiceItem"]

ComposeServiceItem: TypeAlias = Tuple[
    str,
    ServiceTaskSettings,
    DockerComposeService,
    Optional[Path],
]
