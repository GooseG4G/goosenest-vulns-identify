from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .settings import Settings, get_app_settings

__all__ = ["Settings", "get_app_settings"]


def __getattr__(name: str) -> Any:
    if name == "Settings":
        from .settings import Settings

        return Settings

    if name == "get_app_settings":
        from .settings import get_app_settings

        return get_app_settings

    error_message = (
        f"module {__name__!r} "
        f"has no attribute {name!r}"
    )

    raise AttributeError(error_message)
