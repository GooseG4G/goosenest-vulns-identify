from typing import List

from ...tasks.images.versions.models import ImageVersionResult
from ...tasks.types import TaskResult

from .versions import _format_image_version


def format_image_results(results: List[TaskResult]) -> str:
    if not results:
        return ""

    lines = ["## Незакреплённые версии"]

    for result in results:
        if not isinstance(result, ImageVersionResult):
            error_message = (
                f"Unsupported image result: "
                f"{type(result).__name__}"
            )

            raise TypeError(error_message)

        content = ["", _format_image_version(result)]
        lines.extend(content)

    return "\n".join(lines)
