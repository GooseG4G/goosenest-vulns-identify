from .scanner import DockerImageScanner

__all__ = ["get_docker_image_scanner"]


def get_docker_image_scanner(docker_binary: str = "docker") -> DockerImageScanner:
    return DockerImageScanner(docker_binary=docker_binary)
