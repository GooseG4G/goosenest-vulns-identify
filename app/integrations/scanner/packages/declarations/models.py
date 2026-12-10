from pydantic import Field
from typing import List, Optional

from ..models import ScanPackage

__all__ = ["PackageDeclaration"]


class PackageDeclaration(ScanPackage):
    pinned: Optional[bool] = Field(
        default=None,
        description="Whether the declaration pins an exact version, when known",
    )

    specifier: List[str] = Field(
        default_factory=list,
        description="Package version constraints",
    )
