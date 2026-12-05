from typing import List, Optional, Pattern

from .scanner import DockerfileScanner
from .settings import DockerfileSettings, get_dockerfile_settings

__all__ = ["get_dockerfile_scanner"]


def get_dockerfile_scanner(
    settings: Optional[DockerfileSettings] = None,
    *,
    path_patterns: Optional[List[Pattern[str]]] = None,
) -> DockerfileScanner:
    settings = (
        settings if settings is not None
        else get_dockerfile_settings()
    )

    overrides = {
        "DOCKERFILE_PATH_PATTERNS": path_patterns,
    }
    
    overrides = {
        key: value for key, value in overrides.items()
        if value is not None
    }

    if overrides:
        settings = DockerfileSettings.model_validate({
            **settings.model_dump(by_alias=True),
            **overrides,
        })

    return DockerfileScanner(settings=settings)
