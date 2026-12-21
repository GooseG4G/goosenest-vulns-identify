from typing import DefaultDict, Dict, List, Tuple, TypeAlias

from .models import VulnTaskPackage

from workflow.matchers.models import MatchResult
from workflow.matchers.packages.enums import PackageManager
from workflow.matchers.packages.models import PackageMatch
from workflow.matchers.packages.declarations.models import PackageDeclarationMatch

from workflow.matchers.docker.compose.containers.models import (
    DockerComposeContainerMatch,
    DockerComposeContainersMatch,
)

from workflow.matchers.docker.images.models import DockerImageMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch, DockerfileRunMatch

from workflow.matchers.requirements.models import RequirementsMatch

__all__ = [
    "VulnPackageKey",
    "VulnPackageByKey",
    "VulnSourcesByPackageKey",
    "DockerfilePackageItem",
    "DockerImagePackageItem",
    "DockerContainerPackageItem",
    "RequirementPackageItem",
]


VulnPackageKey: TypeAlias = Tuple[
    str, str,
    PackageManager
]

VulnPackageByKey: TypeAlias = Dict[
    VulnPackageKey,
    VulnTaskPackage
]

VulnSourcesByPackageKey: TypeAlias = DefaultDict[
    VulnPackageKey,
    List[Tuple[MatchResult, ...]],
]

DockerfilePackageItem: TypeAlias = Tuple[
    PackageDeclarationMatch,
    PackageManager,
    DockerfileRunMatch,
    DockerfileMatch,
]

DockerImagePackageItem: TypeAlias = Tuple[
    PackageMatch,
    PackageManager,
    DockerImageMatch,
]

DockerContainerPackageItem: TypeAlias = Tuple[
    PackageMatch,
    PackageManager,
    DockerComposeContainerMatch,
    DockerComposeContainersMatch,
]

RequirementPackageItem: TypeAlias = Tuple[
    PackageDeclarationMatch,
    PackageManager,
    RequirementsMatch,
]
