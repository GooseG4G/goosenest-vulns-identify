from typing import TypeAlias, Union

from .git.models import GitTaskResult
from .images.types import ImageTaskResult
from .issues.types import IssueTaskResult
from .packages.types import PackageTaskResult
from .services.models import ServiceTaskResult

__all__ = ["TaskResult"]


TaskResult: TypeAlias = Union[
    ImageTaskResult,
    PackageTaskResult,
    IssueTaskResult,
    ServiceTaskResult,
    GitTaskResult,
]
