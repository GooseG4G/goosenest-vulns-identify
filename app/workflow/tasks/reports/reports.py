from html import escape
from typing import List, Optional

from ...sources.packages.models import (
    DockerfilePackageSource,
    DockerImagePackageSource,
    RequirementsPackageSource,
)

from ...sources.packages.types import PackageSource
from ..vulns.models import VulnPackage, VulnResult
from ..models import IssueResult
from ..versions.packages.models import PackageVersionResult
from ..versions.images.models import ImageVersionResult
from ...sources.images.models import (
    DockerComposeImageSource as VersionDockerComposeImageSource,
    DockerfileImageSource as VersionDockerfileImageSource,
)
from ..nginx.models import NginxIssue
from ..services.models import ServiceTaskResult

__all__ = ["report_task"]


def _format_source(source: PackageSource) -> str:
    if isinstance(source, DockerImagePackageSource):
        reference = escape(source.reference)
        manager = escape(source.manager)

        return f"- Docker image: {reference} ({manager})"

    if isinstance(source, DockerfilePackageSource):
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

    if isinstance(source, RequirementsPackageSource):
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


def report_task(
    vulns: List[VulnResult],
    *,
    issues: Optional[List[IssueResult]] = None,
    services: Optional[List[ServiceTaskResult]] = None,
    package_versions: Optional[List[PackageVersionResult]] = None,
    image_versions: Optional[List[ImageVersionResult]] = None,
) -> str:
    lines: List[str] = ["# Уязвимости"]

    for vuln in vulns:
        formatted = _format_vuln(vuln)

        lines.append("")
        lines.append(formatted)

    if issues:
        lines.extend(["", "# Недостатки конфигурации"])

        for issue in issues:
            location = "Unknown"

            if issue.path is not None:
                location = escape(issue.path.as_posix())

            reference = ""

            if isinstance(issue, NginxIssue):
                if issue.line is not None:
                    location = f"{location}:{issue.line}"

                location = f"{location} ({escape(issue.service)})"

            description = escape(issue.description)
            kind = escape(issue.type)

            lines.append("")
            lines.append(f"- **{kind}**: {description} — {reference} ({location})")

    if package_versions or image_versions:
        lines.extend(["", "# Незакреплённые версии"])

        for version in [*(package_versions or []), *(image_versions or [])]:
            name = escape(version.name)
            lines.extend(["", f"## {name}", "", "<details>", "<summary>Источники</summary>", ""])

            for source in version.sources:
                location = escape(source.path.as_posix()) if source.path else "Unknown"

                if isinstance(source, (RequirementsPackageSource, DockerfilePackageSource, VersionDockerfileImageSource)) and source.line is not None:
                    location = f"{location}:{source.line}"

                if isinstance(source, VersionDockerComposeImageSource):
                    location = f"{location} ({escape(source.service)})"

                if isinstance(source, DockerfilePackageSource):
                    location = f"{location} ({escape(source.manager.value)})"

                reference = escape(source.reference or version.name)
                lines.append(f"- {location} — {reference}")

            lines.extend(["", "</details>"])

    if services:
        if not issues:
            lines.extend(["", "# Недостатки конфигурации"])

        for service in services:
            for compose in service.compose:
                location = escape(compose.path.as_posix()) if compose.path else "Unknown"
                source = f"{location} ({escape(service.name)})"

                for port in compose.ports:
                    protocol = port.protocol.value if port.protocol else "tcp"
                    lines.append(f"- **published_port**: {port.published}:{port.target}/{escape(protocol)} ({source})")

                for variable in sorted(compose.secrets.access.environment):
                    lines.append(f"- **secret_environment**: {escape(variable)} ({source})")

                for path in sorted(compose.secrets.access.mounts):
                    lines.append(f"- **secret_mount**: {escape(path.as_posix())} ({source})")

                for path in sorted(compose.secrets.permissions.mounts):
                    lines.append(f"- **secret_mount_writable**: {escape(path.as_posix())} ({source})")

    return "\n".join(lines)
