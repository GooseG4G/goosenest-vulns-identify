from typing import List, Optional, Pattern

from .scanner import EnvironmentScanner
from .settings import EnvironmentSettings, get_environment_settings

__all__ = ["get_environment_scanner"]


def get_environment_scanner(
    settings: Optional[EnvironmentSettings] = None,
    *,
    path_patterns: Optional[List[Pattern[str]]] = None,
) -> EnvironmentScanner:
    settings = (
        settings if settings is not None
        else get_environment_settings()
    )

    overrides = {
        "ENVIRONMENT_PATH_PATTERNS": path_patterns,
    }
    
    overrides = {
        key: value for key, value in overrides.items()
        if value is not None
    }

    if overrides:
        settings = EnvironmentSettings.model_validate({
            **settings.model_dump(by_alias=True),
            **overrides,
        })

    return EnvironmentScanner(settings=settings)
