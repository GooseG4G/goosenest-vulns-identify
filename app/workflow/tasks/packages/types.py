from typing import TypeAlias, Union

from .versions.models import PackageVersionResult
from .vulns.models import PackageVulnResult

__all__ = ["PackageTaskResult"]


PackageTaskResult: TypeAlias = Union[
    PackageVulnResult,
    PackageVersionResult,
]
