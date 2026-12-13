from typing import TypeAlias, Union

from .models import (
    DockerfileSource,
    DockerImageSource,
    RequirementsSource,
)

__all__ = ["VulnSource"]

VulnSource: TypeAlias = Union[
    RequirementsSource,
    DockerfileSource,
    DockerImageSource,
]
