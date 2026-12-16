from typing import TypeAlias, Union

from .models import (
    DockerfilePackageSource,
    DockerImagePackageSource,
    RequirementsPackageSource,
)

__all__ = ["PackageSource"]

PackageSource: TypeAlias = Union[
    RequirementsPackageSource,
    DockerfilePackageSource,
    DockerImagePackageSource,
]
