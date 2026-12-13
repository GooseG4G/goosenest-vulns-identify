from enum import StrEnum

__all__ = ["PackageManager"]


class PackageManager(StrEnum):
    APT = "apt"
    PIP = "pip"
