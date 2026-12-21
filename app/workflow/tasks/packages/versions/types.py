from typing import DefaultDict, List, Tuple, TypeAlias

from workflow.matchers.models import MatchResult
from workflow.matchers.packages.enums import PackageManager
from workflow.matchers.packages.declarations.models import PackageDeclarationMatch

from workflow.matchers.docker.dockerfile.models import (
    DockerfileMatch,
    DockerfileRunMatch,
)

from workflow.matchers.requirements.models import RequirementsMatch

__all__ = [
    "PackageVersionKey",
    "PackageVersionSourcesByKey",
    "RequirementPackageItem",
    "DockerfilePackageItem",
]


PackageVersionKey: TypeAlias = Tuple[
    str,
    PackageManager,
]

PackageVersionSourcesByKey: TypeAlias = DefaultDict[
    PackageVersionKey,
    List[Tuple[MatchResult, ...]],
]

RequirementPackageItem: TypeAlias = Tuple[
    PackageDeclarationMatch,
    RequirementsMatch,
]

DockerfilePackageItem: TypeAlias = Tuple[
    PackageDeclarationMatch,
    PackageManager,
    DockerfileRunMatch,
    DockerfileMatch,
]
