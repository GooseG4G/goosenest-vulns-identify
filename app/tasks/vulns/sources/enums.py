from enum import StrEnum

__all__ = ["VulnSourceType"]


class VulnSourceType(StrEnum):
    REQUIREMENTS = "requirements"
    DOCKERFILE = "dockerfile"
    DOCKER_IMAGE = "docker.image"
