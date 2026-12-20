from typing import Dict, Tuple, TypeAlias

from .models import VulnPackage

from workflow.matchers.packages.enums import PackageManager
from workflow.matchers.packages.models import PackageMatch
from workflow.matchers.packages.declarations.models import PackageDeclarationMatch

from workflow.matchers.docker.image.models import DockerImageMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch, DockerfileRun

from workflow.matchers.requirements.models import RequirementsMatch

__all__ = [
    "VulnPackageKey",
    "VulnPackageByKey",
    "DockerfilePackageItem",
    "DockerImagePackageItem",
    "RequirementPackageItem",
]


VulnPackageKey: TypeAlias = Tuple[
    str, str,
    PackageManager
]

VulnPackageByKey: TypeAlias = Dict[
    VulnPackageKey,
    VulnPackage
]

DockerfilePackageItem: TypeAlias = Tuple[
    PackageDeclarationMatch,
    PackageManager,
    DockerfileRun,
    DockerfileMatch,
]

DockerImagePackageItem: TypeAlias = Tuple[
    PackageMatch,
    PackageManager,
    DockerImageMatch,
]

RequirementPackageItem: TypeAlias = Tuple[
    PackageDeclarationMatch,
    RequirementsMatch,
]
