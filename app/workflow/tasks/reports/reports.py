from html import escape
from typing import List, Optional

from typing import Tuple

from workflow.matchers.models import MatchResult
from workflow.matchers.models import FileMatch
from workflow.matchers.models import LineMatch
from workflow.matchers.packages.declarations.models import PackageDeclarationMatch
from workflow.matchers.docker.images.models import DockerImageMatch
from workflow.matchers.docker.dockerfile.models import DockerfileStageMatch
from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch, DockerComposeServiceMatch
from workflow.matchers.docker.compose.containers.models import DockerComposeContainerMatch
from workflow.matchers.secrets.content.models import SecretsContentMatch

from ..packages.vulns.models import VulnPackage, VulnResult
from ..packages.versions.models import PackageVersionResult
from ..images.versions.models import ImageVersionResult
from ..issues.nginx.models import NginxTaskResult
from ..issues.nginx.enums import NginxIssueType
from ..issues.postgres.models import PostgresIssue
from ..services.models import ServiceTaskResult
from ..git.models import GitTaskResult

__all__ = ["report_task"]


def _format_source(source: Tuple[MatchResult, ...]) -> str:
    location = "Unknown"
    reference = None
    service = None
    image = None
    container = None

    for node in source:
        if isinstance(node, DockerImageMatch) and node.image is not None:
            image = node.image.reference

        if isinstance(node, FileMatch) and node.path is not None:
            location = escape(node.path.as_posix())

        if isinstance(node, LineMatch) and node.line is not None:
            location = f"{location}:{node.line}"

        if isinstance(node, PackageDeclarationMatch):
            reference = node.reference

        if isinstance(node, DockerfileStageMatch) and node.image is not None:
            reference = node.image.reference

        if isinstance(node, DockerComposeServiceMatch):
            service = node.name

            if node.image is not None:
                reference = node.image.reference

        if isinstance(node, DockerComposeContainerMatch) and node.container is not None:
            service = node.container.service
            container = node.container.name


    if image is not None:
        return f"- Docker image: {escape(image)}"

    if service is not None:
        location = f"{location} ({escape(service)})"

    if container is not None:
        location = f"{location} — container: {escape(container)}"

    if reference:
        location = f"{location} — {escape(reference)}"

    return f"- {location}"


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


def _format_git_secrets(secrets: List[SecretsContentMatch]) -> List[str]:
    lines: List[str] = []

    for match in secrets:
        if match.path is None:
            continue

        path = escape(match.path.as_posix())

        for secret in match.matches:
            location = path

            if secret.line is not None:
                location = f"{location}:{secret.line}"

            kind = escape(str(secret.type)) if secret.type is not None else "потенциальный секрет"
            reference = f" — {escape(secret.reference)}" if secret.reference is not None else ""
            lines.append(f"- {location}: {kind}{reference}")

    return lines


def report_task(
    vulns: List[VulnResult],
    *,
    issues: Optional[List[NginxTaskResult]] = None,
    postgres_issues: Optional[List[PostgresIssue]] = None,
    services: Optional[List[ServiceTaskResult]] = None,
    package_versions: Optional[List[PackageVersionResult]] = None,
    image_versions: Optional[List[ImageVersionResult]] = None,
    git: Optional[GitTaskResult] = None,
) -> str:
    lines: List[str] = ["# Уязвимости"]

    for vuln in vulns:
        formatted = _format_vuln(vuln)

        lines.append("")
        lines.append(formatted)

    if issues or postgres_issues:
        lines.extend(["", "# Недостатки конфигурации"])

        descriptions = {
            NginxIssueType.HTTP_WITHOUT_HTTPS_REDIRECT:
                "HTTP server has no detected HTTPS redirect",
        }

        for nginx_result in issues or []:
            path = escape(nginx_result.path.as_posix())
            lines.extend(["", f"## Nginx: {path}"])

            for issue in nginx_result.issues:
                location = path

                if issue.line is not None:
                    location = f"{location}:{issue.line}"

                description = escape(descriptions[issue.type])
                lines.extend(["", f"- **nginx_http**: {description} ({location})"])

                for source in issue.sources:
                    compose_path = "Unknown"
                    service = None

                    for node in source:
                        if isinstance(node, DockerComposeConfigMatch) and node.path is not None:
                            compose_path = escape(node.path.as_posix())

                        if isinstance(node, DockerComposeServiceMatch):
                            service = node.name

                    if service is not None:
                        compose_path = f"{compose_path} ({escape(service)})"

                    lines.append(f"  - {compose_path}")

        for issue in postgres_issues or []:
            location = escape(issue.path.as_posix()) if issue.path is not None else "Unknown"
            source = f"{location} ({escape(issue.service)})"

            if issue.container is not None:
                source = f"{source} — container: {escape(issue.container)}"

            lines.append(f"- **postgres_trust**: POSTGRES_HOST_AUTH_METHOD=trust ({source})")

    if package_versions or image_versions:
        lines.extend(["", "# Незакреплённые версии"])

        for version in [*(package_versions or []), *(image_versions or [])]:
            name = escape(version.name)
            lines.extend(["", f"## {name}", "", "<details>", "<summary>Источники</summary>", ""])

            for source in version.sources:
                formatted = _format_source(source)
                lines.append(formatted)

            lines.extend(["", "</details>"])

    if services:
        if not issues and not postgres_issues:
            lines.extend(["", "# Недостатки конфигурации"])

        for service in services:
            for check in service.violations:
                location = "Unknown"
                container = None

                for node in check.source:
                    if isinstance(node, FileMatch) and node.path is not None:
                        location = escape(node.path.as_posix())

                    if isinstance(node, DockerComposeContainerMatch) and node.container is not None:
                        container = node.container.name

                source = f"{location} ({escape(service.name)})"

                if container is not None:
                    source = f"{source} — container: {escape(container)}"

                for port in check.ports:
                    protocol = port.protocol.value if port.protocol else "tcp"
                    lines.append(f"- **published_port**: {port.published}:{port.target}/{escape(protocol)} ({source})")

                for variable in sorted(check.secrets.access.environment):
                    lines.append(f"- **secret_environment**: {escape(variable)} ({source})")

                for path in sorted(check.secrets.access.mounts):
                    lines.append(f"- **secret_mount**: {escape(path.as_posix())} ({source})")

                for path in sorted(check.secrets.permissions.mounts):
                    lines.append(f"- **secret_mount_writable**: {escape(path.as_posix())} ({source})")

    if git is not None:
        lines.extend(["", "# Секреты в репозитории Git", "", f"Ветвь: {escape(git.branch)}"])

        current = _format_git_secrets(git.secrets)

        if current:
            lines.extend(["", "## Текущие отслеживаемые файлы", "", *current])

        for commit in git.history:
            history = _format_git_secrets(commit.secrets)

            if not history:
                continue

            lines.extend(["", f"## Коммит {escape(commit.id)}", "", *history])

    return "\n".join(lines)
