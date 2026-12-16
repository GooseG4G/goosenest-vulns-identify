from typing import DefaultDict, Dict, List, Tuple, TypeAlias

from .models import VulnPackage
from .sources.types import VulnSource

from matchers.packages.enums import PackageManager
from matchers.packages.models import PackageMatch
from matchers.packages.declarations.models import PackageDeclarationMatch
from matchers.requirements.models import RequirementsMatch
from matchers.docker.dockerfile.models import DockerfileMatch, DockerfileRun
from matchers.docker.image.models import DockerImageMatch

__all__ = [
    "VulnPackageKey",
    "VulnSourcesByPackage",
    "VulnPackageByKey",
    "RequirementPackageItem",
    "DockerfilePackageItem",
    "DockerImagePackageItem",
]


VulnPackageKey: TypeAlias = Tuple[
    str, str, 
    PackageManager
]

VulnPackageByKey: TypeAlias = Dict[
    VulnPackageKey,
    VulnPackage
]

VulnSourcesByPackage: TypeAlias = DefaultDict[
    VulnPackageKey,
    List[VulnSource]
]

RequirementPackageItem: TypeAlias = Tuple[
    PackageDeclarationMatch,
    RequirementsMatch,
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

