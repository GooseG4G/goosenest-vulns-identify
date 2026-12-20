from ..files.models import FileMatch
from ..packages.declarations.models import PackageDeclarationsMatch

__all__ = ["RequirementsMatch"]


class RequirementsMatch(FileMatch, PackageDeclarationsMatch):
    ...
