from html import escape
from typing import List, Optional, Tuple

from workflow.matchers.models import MatchResult
from workflow.matchers.nginx.models import NginxMatch

from workflow.matchers.docker.compose.config.models import (
    DockerComposeConfigMatch,
    DockerComposeServiceMatch,
)

from ...tasks.issues.nginx.enums import NginxIssueType
from ...tasks.issues.nginx.models import NginxIssueResult


def _format_nginx_source(chain: Tuple[MatchResult, ...]) -> Optional[str]:
    if len(chain) != 3:
        raise ValueError("Invalid Nginx source")

    compose, service, nginx = chain

    if not isinstance(compose, DockerComposeConfigMatch):
        raise ValueError("Unsupported Nginx source")

    if not isinstance(service, DockerComposeServiceMatch):
        raise ValueError("Unsupported Nginx source")

    if not isinstance(nginx, NginxMatch):
        raise ValueError("Unsupported Nginx source")

    parts: List[str] = []

    if compose.path is not None:
        parts.append(escape(compose.path.as_posix()))

    if service.name:
        parts.append(f"сервис {escape(service.name)}")

    if not parts:
        return None

    location = ", ".join(parts)
    return f"- {location}"


def _format_nginx_issue(result: NginxIssueResult) -> str:
    if not result.issues:
        return ""

    descriptions = {
        NginxIssueType.HTTP_WITHOUT_HTTPS_REDIRECT:
            "HTTP без обнаруженного перенаправления на HTTPS для основной обработки запросов.",
    }

    path = escape(result.path.as_posix())
    lines = [f"### {path}"]

    for issue in result.issues:
        location = "Строка не указана"

        if issue.line is not None:
            location = f"Строка {issue.line}"

        description = escape(descriptions[issue.type])

        content = ["", f"**{location}:** {description}"]
        lines.extend(content)

        sources: List[str] = []

        for chain in issue.sources:
            source = _format_nginx_source(chain)

            if source is None:
                continue

            sources.append(source)

        if sources:
            content = [
                "", "Используется:",
                "", *sources,
            ]

            lines.extend(content)

    return "\n".join(lines)
