from typing import Set, Tuple, TypeAlias, Union

from integrations.osv.enums import OsvPackageEcosystem
from integrations.osv.query.models import OsvQueryResponse

__all__ = [
    "PackageKey", 
    "PackageKeys", 
    "PackageVuln"
]

PackageKey: TypeAlias = Tuple[str, str, OsvPackageEcosystem]
PackageKeys: TypeAlias = Set[PackageKey]

PackageVuln: TypeAlias = Union[OsvQueryResponse,]
