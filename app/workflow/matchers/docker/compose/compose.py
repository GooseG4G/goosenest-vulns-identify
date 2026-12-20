from integrations.docker.compose import get_docker_compose

from ... import Matcher

__all__ = ["DockerComposeMatcher"]


class DockerComposeMatcher(Matcher):
    def __init__(self, docker_binary: str) -> None:
        self._compose = get_docker_compose(binary=docker_binary)
