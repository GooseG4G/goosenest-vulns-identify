from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field
from ..models import ScanError as RequirementError
from ..packages.declarations.models import PackageDeclaration

__all__ = [
    "RequirementError",
    "RequirementsScan",
]


class RequirementsScan(BaseModel):
    file: Path = Field(
        ...,
        description="Path to the requirements file",
    )

    packages: List[PackageDeclaration] = Field(
        default_factory=list,
        description="Packages parsed from the requirements file",
    )

    error: Optional[RequirementError] = Field(
        default=None,
        description="Error encountered while reading or parsing the file",
    )
