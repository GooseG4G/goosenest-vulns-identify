from typing import TypeAlias, Union

from .models import (
    DockerComposeImageSource, 
    DockerfileImageSource,
)

__all__ = ["ImageSource"]

ImageSource: TypeAlias = Union[
    DockerfileImageSource, 
    DockerComposeImageSource,
]
