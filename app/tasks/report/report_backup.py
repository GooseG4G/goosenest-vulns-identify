from pathlib import Path
from typing import Dict, List, Set, Tuple

from integrations.osv.vulns.models import OsvVulnEntity
from tasks.collect import CollectResult
from tasks.vulns.osv import (
    DockerfilePackageSource,
    DockerImagePackageSource,
    OsvPackageSource,
    OsvVulnerabilityResult,
    RequirementPackageSource,
)

__all__ = ["report_task"]


def _truncate(value: str, limit: int = 1000) -> str:
    if len(value) <= limit:
        return value

    return f"{value[:limit].rstrip()}…"


def _get_vulnerability_id(vulnerability: OsvVulnEntity) -> str:
    identifiers = {
        vulnerability.id,
        *vulnerability.aliases,
    }

    for prefix in ("CVE-", "GHSA-"):
        matches = sorted(
            identifier
            for identifier in identifiers
            if identifier.startswith(prefix)
        )

        if matches:
            return matches[0]

    return sorted(identifiers)[0]


def _get_severity(vulnerabilities: List[OsvVulnEntity]) -> str:
    levels = {
        "UNKNOWN": 0,
        "LOW": 1,
        "MODERATE": 2,
        "MEDIUM": 2,
        "HIGH": 3,
        "CRITICAL": 4,
    }

    severity = "UNKNOWN"

    for vulnerability in vulnerabilities:
        database_specific = (
            vulnerability.model_extra
            .get("database_specific", {})
        )

        if not isinstance(database_specific, dict):
            continue

        value = str(
            database_specific.get("severity", "UNKNOWN")
        ).upper()

        if levels.get(value, 0) > levels.get(severity, 0):
            severity = value

    return severity


def _get_relative_path(path: Path, project_root: Path) -> str:
    try:
        relative_path = (
            path.resolve()
            .relative_to(project_root.resolve())
        )

        return relative_path.as_posix()

    except ValueError:
        return path.as_posix()


def _format_source(
    source: OsvPackageSource,
    project_root: Path,
) -> str:
    if isinstance(source, RequirementPackageSource):
        path = _get_relative_path(source.file, project_root)

        return f"`{path}:{source.line}`"

    if isinstance(source, DockerfilePackageSource):
        path = _get_relative_path(source.file, project_root)
        if source.reference is None:
            return f"`{path}:{source.line}`"

        reference = source.reference.replace("`", "'")

        return (
            f"`{path}:{source.line}` — "
            f"`{reference}`"
        )

    if isinstance(source, DockerImagePackageSource):
        return (
            f"Docker image `{source.image}` "
            f"(`{source.manager}`)"
        )

    raise TypeError(type(source).__name__)


def report_task(
    collect_result: CollectResult,
    vulnerability_result: OsvVulnerabilityResult,
) -> str:
    findings: Dict[
        Tuple[str, str, str, str],
        Dict[str, object],
    ] = {}

    for match in vulnerability_result.matches:
        query = match.query

        for vulnerability in match.result.vulns:
            vulnerability_id = _get_vulnerability_id(vulnerability)
            key = (
                vulnerability_id,
                query.package.ecosystem,
                query.package.name,
                query.version,
            )

            finding = findings.setdefault(key, {
                "vulnerabilities": [],
                "sources": match.sources,
            })

            vulnerabilities = finding["vulnerabilities"]

            if isinstance(vulnerabilities, list):
                vulnerabilities.append(vulnerability)

    lines = [
        f"# Уязвимости проекта {collect_result.project.name}",
        "",
        f"Корень проекта: `{collect_result.project}`",
        "",
        "## Сводка",
        "",
        f"- Requirements-файлы: {len(collect_result.requirements)}",
        f"- Dockerfile: {len(collect_result.docker.dockerfiles)}",
        f"- Docker Compose-файлы: {len(collect_result.docker.compose)}",
        f"- Docker-образы: {len(collect_result.docker.images)}",
        f"- Найденные уязвимости: {len(findings)}",
        "",
        "## Уязвимости",
        "",
    ]

    if not findings:
        lines.extend([
            "Уязвимости в пакетах с известными версиями не найдены.",
            "",
        ])

        return "\n".join(lines)

    severity_order = {
        "CRITICAL": 0,
        "HIGH": 1,
        "MODERATE": 2,
        "MEDIUM": 2,
        "LOW": 3,
        "UNKNOWN": 4,
    }

    sorted_findings = []

    for key, finding in findings.items():
        vulnerabilities = finding["vulnerabilities"]

        if not isinstance(vulnerabilities, list):
            continue

        severity = _get_severity(vulnerabilities)
        sorted_findings.append((severity, key, finding))

    sorted_findings.sort(
        key=lambda item: (
            severity_order.get(item[0], 4),
            item[1],
        )
    )

    for severity, key, finding in sorted_findings:
        vulnerability_id, ecosystem, package_name, version = key
        vulnerabilities = finding["vulnerabilities"]
        sources = finding["sources"]

        if not isinstance(vulnerabilities, list):
            continue

        if not isinstance(sources, list):
            continue

        identifiers: Set[str] = set()
        references: Dict[str, str] = {}
        cvss_scores: Set[str] = set()

        for vulnerability in vulnerabilities:
            identifiers.add(vulnerability.id)
            identifiers.update(vulnerability.aliases)

            for reference in vulnerability.references:
                references[reference.url] = reference.type

            for score in vulnerability.severity:
                cvss_scores.add(score.score)

        summary = next((
            vulnerability.summary
            for vulnerability in vulnerabilities
            if vulnerability.summary
        ), None)

        details = next((
            vulnerability.details
            for vulnerability in vulnerabilities
            if vulnerability.details
        ), None)

        lines.extend([
            f"### {vulnerability_id} — {severity}",
            "",
            f"- Пакет: `{package_name}`",
            f"- Версия: `{version}`",
            f"- Экосистема: `{ecosystem}`",
        ])

        if cvss_scores:
            lines.append(
                f"- CVSS: `{sorted(cvss_scores)[0]}`"
            )

        lines.extend([
            "",
            "Где найдено относительно проекта:",
            "",
        ])

        formatted_sources = sorted({
            _format_source(source, collect_result.project)
            for source in sources
        })

        lines.extend(
            f"- {source}"
            for source in formatted_sources
        )

        if summary:
            lines.extend([
                "",
                "Описание:",
                "",
                summary,
            ])

        if details and details != summary:
            lines.extend([
                "",
                _truncate(details),
            ])

        lines.extend([
            "",
            "Идентификаторы:",
            "",
        ])

        lines.extend(
            f"- `{identifier}`"
            for identifier in sorted(identifiers)
        )

        if references:
            lines.extend([
                "",
                "Ссылки:",
                "",
            ])

            lines.extend(
                f"- [{reference_type}]({url})"
                for url, reference_type in sorted(references.items())
            )

        lines.extend(["", "---", ""])

    return "\n".join(lines)
