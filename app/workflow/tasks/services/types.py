from pathlib import Path
from typing import Optional, Tuple, TypeAlias

from .settings import ServiceTaskSettings

from workflow.matchers.docker.compose.config.models import DockerComposeServiceMatch

__all__ = ["ComposeServiceItem"]

ComposeServiceItem: TypeAlias = Tuple[
    str,
    ServiceTaskSettings,
    DockerComposeServiceMatch,
    Optional[Path],
]
