from typing import List
from pydantic import Field

from ..files.models import FileMatch
from ..packages.declarations.models import PackageDeclarationMatch

__all__ = ["RequirementsMatch"]


class RequirementsMatch(FileMatch):
    packages: List[PackageDeclarationMatch] = Field(
        default_factory=list,
        description="Packages parsed from the requirements file",
    )
