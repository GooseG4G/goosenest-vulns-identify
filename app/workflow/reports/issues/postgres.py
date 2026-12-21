from html import escape
from typing import List, Optional, Tuple

from workflow.matchers.models import MatchResult
from workflow.matchers.docker.compose.config.models import (
    DockerComposeConfigMatch,
    DockerComposeServiceMatch,
)
from workflow.matchers.docker.compose.containers.models import (
    DockerComposeContainerMatch,
    DockerComposeContainersMatch,
)

from ...tasks.issues.postgres.models import PostgresIssueResult


def _format_config_source(
    compose: DockerComposeConfigMatch,
    service: DockerComposeServiceMatch,
) -> Optional[str]:
    parts: List[str] = []

    if compose.path is not None:
        parts.append(escape(compose.path.as_posix()))

    if service.name:
        parts.append(f"сервис {escape(service.name)}")

    has_image_reference = (
        service.image is not None and
        bool(service.image.reference)
    )

    location = ", ".join(parts)

    if has_image_reference:
        image = f"образ {escape(service.image.reference)}"

        location = (
            f"{location} – {image}"
            if location else image
        )

    if not location:
        return None

    return f"- {location}"


def _format_container_source(
    compose: DockerComposeContainersMatch,
    container_match: DockerComposeContainerMatch,
) -> Optional[str]:
    parts: List[str] = []

    if compose.path is not None:
        parts.append(escape(compose.path.as_posix()))

    container = container_match.container

    if container is not None and container.service:
        parts.append(f"сервис {escape(container.service)}")

    location = ", ".join(parts)

    if container is not None and container.name:
        name = f"контейнер {escape(container.name)}"

        location = (
            f"{location} – {name}"
            if location else name
        )

    if not location:
        return None

    return f"- {location}"


def _format_postgres_source(
    chain: Tuple[MatchResult, ...],
) -> Optional[str]:
    parent, child = chain

    if isinstance(parent, DockerComposeConfigMatch):
        if isinstance(child, DockerComposeServiceMatch):
            return _format_config_source(parent, child)

    if isinstance(parent, DockerComposeContainersMatch):
        if isinstance(child, DockerComposeContainerMatch):
            return _format_container_source(parent, child)

    raise ValueError("Unsupported PostgreSQL source")


def _format_postgres_issue(result: PostgresIssueResult) -> str:
    lines: List[str] = []

    for issue in result.issues:
        content = [
            "",
            "### Настройка POSTGRES_HOST_AUTH_METHOD=trust",
            "",
            "Обнаружена настройка `POSTGRES_HOST_AUTH_METHOD=trust`.",
        ]

        lines.extend(content)
        sources: List[str] = []

        for chain in issue.sources:
            source = _format_postgres_source(chain)

            if source is None:
                continue

            sources.append(source)

        if sources:
            content = ["", "Источники:", "", *sources]
            lines.extend(content)

    return "\n".join(lines).strip()
