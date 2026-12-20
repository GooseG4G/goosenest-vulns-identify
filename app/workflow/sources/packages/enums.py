from enum import StrEnum

__all__ = ["PackageSourceType"]


class PackageSourceType(StrEnum):
    REQUIREMENTS = "requirements"
    DOCKERFILE = "dockerfile"
    IMAGE = "image"
