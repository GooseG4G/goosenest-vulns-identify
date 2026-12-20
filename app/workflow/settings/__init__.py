from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .settings import WorkflowSettings, get_workflow_settings

__all__ = ["WorkflowSettings", "get_workflow_settings"]


def __getattr__(name: str) -> Any:
    if name == "WorkflowSettings":
        from .settings import WorkflowSettings

        return WorkflowSettings

    if name == "get_workflow_settings":
        from .settings import get_workflow_settings

        return get_workflow_settings

    error_message = (
        f"module {__name__!r} "
        f"has no attribute {name!r}"
    )

    raise AttributeError(error_message)
