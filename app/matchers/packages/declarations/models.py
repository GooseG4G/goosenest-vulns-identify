
from typing import List, Optional

from pydantic import Field

from ..models import PackageMatch

from ...lines.models import LineMatch
from ...models import MatchResult

__all__ = [
    "PackageDeclarationMatch",
    "PackageDeclarationsMatch",
]


class PackageDeclarationMatch(LineMatch, PackageMatch):
    reference: Optional[str] = Field(
        default=None,
        description="Original package declaration",
    )

    pinned: Optional[bool] = Field(
        default=None,
        description="Whether the declaration pins an exact version, when known",
    )

    specifier: List[str] = Field(
        default_factory=list,
        description="Package version constraints",
    )

class PackageDeclarationsMatch(MatchResult):
    packages: List[PackageDeclarationMatch] = Field(
        default_factory=list,
        description="Scanned package declarations",
    )

