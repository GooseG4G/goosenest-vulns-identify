from typing import DefaultDict, Dict, List, Tuple, TypeAlias

from .models import VulnPackage
from .sources.types import VulnSource

from integrations.scanner.packages.enums import PackageManager

__all__ = [
    "VulnPackageKey",
    "VulnSourcesByPackage",
    "VulnPackageByKey",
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

