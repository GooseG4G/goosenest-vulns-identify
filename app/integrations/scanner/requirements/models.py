from typing import List
from pydantic import Field

from ..files.models import FileScan
from ..packages.declarations.models import PackageDeclarationScan

__all__ = ["RequirementsScan"]


class RequirementsScan(FileScan):
    packages: List[PackageDeclarationScan] = Field(
        default_factory=list,
        description="Packages parsed from the requirements file",
    )
