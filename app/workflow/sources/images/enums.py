from enum import StrEnum

__all__ = ["ImageSourceType"]


class ImageSourceType(StrEnum):
    DOCKERFILE = "dockerfile"
    COMPOSE = "compose"
