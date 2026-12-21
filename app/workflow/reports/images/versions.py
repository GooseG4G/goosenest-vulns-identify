from html import escape
from typing import Tuple

from workflow.matchers.models import MatchResult
from workflow.matchers.docker.compose.config.models import (
    DockerComposeConfigMatch,
    DockerComposeServiceMatch,
)
from workflow.matchers.docker.dockerfile.models import (
    DockerfileMatch,
    DockerfileStageMatch,
)

from ...tasks.images.versions.models import ImageVersionResult


def _format_dockerfile_source(
    dockerfile: DockerfileMatch,
    stage: DockerfileStageMatch,
) -> str:
    location = "расположение не указано"

    if dockerfile.path is not None:
        location = escape(dockerfile.path.as_posix())

    if stage.line is not None:
        location = f"{location}:{stage.line}"

    has_image_reference = (
        stage.image is not None and
        bool(stage.image.reference)
    )

    if has_image_reference:
        location = (
            f"{location} "
            f"– {escape(stage.image.reference)}"
        )

    return f"- {location}"


def _format_compose_source(
    compose: DockerComposeConfigMatch,
    service: DockerComposeServiceMatch,
) -> str:
    location = "расположение не указано"

    if compose.path is not None:
        location = escape(compose.path.as_posix())

    location = (
        f"{location}, "
        f"сервис {escape(service.name)}"
    )

    has_image_reference = (
        service.image is not None and
        bool(service.image.reference)
    )

    if has_image_reference:
        location = (
            f"{location} "
            f"– образ {escape(service.image.reference)}"
        )

    return f"- {location}"


def _format_image_source(chain: Tuple[MatchResult, ...]) -> str:
    parent, child = chain

    if isinstance(parent, DockerfileMatch):
        if isinstance(child, DockerfileStageMatch):
            return _format_dockerfile_source(parent, child)

    if isinstance(parent, DockerComposeConfigMatch):
        if isinstance(child, DockerComposeServiceMatch):
            return _format_compose_source(parent, child)

    raise ValueError("Unsupported image source")


def _format_image_version(version: ImageVersionResult) -> str:
    name = escape(version.name)
    lines = [f"### {name}", "", "Источники:", ""]

    for source in version.sources:
        lines.append(_format_image_source(source))

    return "\n".join(lines)
