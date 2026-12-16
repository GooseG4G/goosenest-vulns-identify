from typing import Dict, Tuple, TypeAlias

from .models import VulnPackage

from matchers.packages.enums import PackageManager
from matchers.packages.models import PackageMatch
from matchers.packages.declarations.models import PackageDeclarationMatch

from matchers.docker.image.models import DockerImageMatch
from matchers.docker.dockerfile.models import DockerfileMatch, DockerfileRun

from matchers.requirements.models import RequirementsMatch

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
