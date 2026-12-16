from typing import DefaultDict, List, Tuple, TypeAlias

from ...sources.packages.types import PackageSource

from matchers.docker.dockerfile.models import DockerfileMatch, DockerfileRun
from matchers.packages.declarations.models import PackageDeclarationMatch
from matchers.packages.enums import PackageManager
from matchers.requirements.models import RequirementsMatch

PackageVersionKey: TypeAlias = Tuple[str, PackageManager]
PackageVersionSourcesByKey: TypeAlias = DefaultDict[PackageVersionKey, List[PackageSource]]
RequirementItem: TypeAlias = Tuple[PackageDeclarationMatch, RequirementsMatch]
DockerfilePackageItem: TypeAlias = Tuple[PackageDeclarationMatch, PackageManager, DockerfileRun, DockerfileMatch]
