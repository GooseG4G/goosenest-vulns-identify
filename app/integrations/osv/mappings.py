from typing import Dict

from integrations.scanner.packages.enums import PackageManager

from .enums import OsvPackageEcosystem

__all__ = ["OSV_PACKAGE_ECOSYSTEM_BY_MANAGER"]

OSV_PACKAGE_ECOSYSTEM_BY_MANAGER: Dict[PackageManager, OsvPackageEcosystem] = {
    PackageManager.APT: OsvPackageEcosystem.DEBIAN,
    PackageManager.PIP: OsvPackageEcosystem.PYPI,
}
