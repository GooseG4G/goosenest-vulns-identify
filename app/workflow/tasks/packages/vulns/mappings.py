from integrations.osv.enums import OsvPackageEcosystem
from workflow.matchers.packages.enums import PackageManager

__all__ = ["OSV_PACKAGE_ECOSYSTEM_BY_MANAGER"]

OSV_PACKAGE_ECOSYSTEM_BY_MANAGER = {
    PackageManager.APT: OsvPackageEcosystem.DEBIAN,
    PackageManager.PIP: OsvPackageEcosystem.PYPI,
}
