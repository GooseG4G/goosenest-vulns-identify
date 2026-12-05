from typing import List, Optional, Pattern

from .scanner import DockerComposeScanner
from .settings import DockerComposeSettings, get_docker_compose_settings

__all__ = ["get_docker_compose_scanner"]


def get_docker_compose_scanner(
    settings: Optional[DockerComposeSettings] = None,
    *,
    docker_binary: str = "docker",
    path_patterns: Optional[List[Pattern[str]]] = None,
) -> DockerComposeScanner:
    settings = (
        settings if settings is not None
        else get_docker_compose_settings()
    )

    overrides = {
        "DOCKER_COMPOSE_PATH_PATTERNS": path_patterns,
    }

    overrides = {
        key: value for key, value in overrides.items()
        if value is not None
    }

    if overrides:
        settings = DockerComposeSettings.model_validate({
            **settings.model_dump(by_alias=True),
            **overrides,
        })

    return DockerComposeScanner(
        settings=settings,
        docker_binary=docker_binary,
    )
