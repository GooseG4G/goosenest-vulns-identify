from enum import StrEnum

__all__ = ["OsvPackageEcosystem"]


class OsvPackageEcosystem(StrEnum):
    PYPI = "PyPI"
    DEBIAN = "Debian"
