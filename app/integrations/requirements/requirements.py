from typing import List, Optional, Pattern

from integrations.requirements.scanner import RequirementsScanner
from integrations.requirements.settings import RequirementsSettings, get_requirements_settings

__all__ = ["get_requirements_scanner"]


def get_requirements_scanner(
    settings: Optional[RequirementsSettings] = None,
    *,
    path_patterns: Optional[List[Pattern[str]]] = None,
) -> RequirementsScanner:
    settings = (
        settings if settings is not None
        else get_requirements_settings()
    )

    overrides = {
        "REQUIREMENT_PATH_PATTERNS": path_patterns,
    }
    
    overrides = {
        key: value for key, value in overrides.items()
        if value is not None
    }

    if overrides:
        settings = RequirementsSettings.model_validate({
            **settings.model_dump(by_alias=True),
            **overrides,
        })

    return RequirementsScanner(settings=settings)
