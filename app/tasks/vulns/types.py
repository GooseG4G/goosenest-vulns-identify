from typing import DefaultDict, Dict, List, Tuple, TypeAlias

from integrations.scanner.packages.enums import PackageManager

from .models import VulnPackage
from .sources.types import VulnSource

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

