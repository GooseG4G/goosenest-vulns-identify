from html import escape
from typing import List

from ..vulns.sources.models import (
    DockerfileSource,
    DockerImageSource,
    RequirementsSource,
)

from ..vulns.sources.types import VulnSource
from ..vulns.models import VulnPackage, VulnResult

__all__ = ["report_task"]


def _format_source(source: VulnSource) -> str:
    if isinstance(source, DockerImageSource):
        reference = escape(source.reference)
        manager = escape(source.manager)

        return f"- Docker image: {reference} ({manager})"

    if isinstance(source, DockerfileSource):
        location = "Unknown"

        if source.path is not None:
            location = escape(source.path.as_posix())

        if source.line is not None:
            location = f"{location}:{source.line}"

        manager = escape(source.manager.value)
        location = f"{location} ({manager})"

        if source.reference is not None:
            reference = escape(source.reference)
            location = f"{location} — {reference}"

        return f"- {location}"

    if isinstance(source, RequirementsSource):
        location = "Unknown"

        if source.path is not None:
            location = escape(source.path.as_posix())

        if source.line is not None:
            location = f"{location}:{source.line}"

        if source.reference is not None:
            reference = escape(source.reference)
            location = f"{location} — {reference}"

        return f"- {location}"

    error_message = (
        f"Unexpected source type: "
        f"{type(source).__name__}"
    )

    raise TypeError(error_message)


def _format_package(package: VulnPackage) -> str:
    name = escape(package.name)
    version = escape(package.version)

    lines: List[str] = [
        f"### {name} {version}",
        "",
        "<details>",
        "<summary>Источники пакета</summary>",
        "",
    ]

    for source in package.sources:
        formatted = _format_source(source)
        lines.append(formatted)

    lines.extend([
        "",
        "</details>",
    ])

    return "\n".join(lines)


def _format_vuln(vuln: VulnResult) -> str:
    identifier = escape(vuln.id)
    summary = escape(vuln.summary or "Без краткого описания")
    details = escape(vuln.details or "Описание отсутствует.")

    lines: List[str] = [
        f"## {identifier} — {summary}",
        "",
        "<details>",
        "<summary>Описание уязвимости</summary>",
        "",
        details,
    ]

    for package in vuln.packages:
        formatted = _format_package(package)

        lines.append("")
        lines.append(formatted)

    lines.extend([
        "",
        "</details>",
    ])

    return "\n".join(lines)


def report_task(vulns: List[VulnResult]) -> str:
    lines: List[str] = ["# Уязвимости"]

    for vuln in vulns:
        formatted = _format_vuln(vuln)

        lines.append("")
        lines.append(formatted)

    return "\n".join(lines)
