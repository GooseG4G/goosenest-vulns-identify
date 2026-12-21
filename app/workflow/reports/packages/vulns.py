from html import escape
from typing import List, Optional, Tuple

from workflow.matchers.models import MatchResult
from workflow.matchers.requirements.models import RequirementsMatch
from workflow.matchers.packages.declarations.models import PackageDeclarationMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch, DockerfileRunMatch
from workflow.matchers.packages.models import PackageMatch
from workflow.matchers.docker.images.models import DockerImageMatch
from workflow.matchers.docker.compose.containers.models import (
    DockerComposeContainerMatch,
    DockerComposeContainersMatch,
)

from ...tasks.packages.vulns.models import PackageVulnResult, VulnTaskPackage


def _format_requirement_source(
    requirements: RequirementsMatch,
    package: PackageDeclarationMatch,
) -> Optional[str]:
    location = (
        escape(requirements.path.as_posix())
        if requirements.path is not None else ""
    )

    if package.line is not None:
        location = (
            f"{location}:{package.line}"
            if location else f"строка {package.line}"
        )

    if package.reference:
        reference = escape(package.reference)
        location = (
            f"{location} – {reference}"
            if location else reference
        )

    if not location:
        return None

    return f"- {location}"


def _format_dockerfile_source(
    dockerfile: DockerfileMatch,
    run: DockerfileRunMatch,
    package: PackageDeclarationMatch,
) -> Optional[str]:
    location = (
        escape(dockerfile.path.as_posix())
        if dockerfile.path is not None else ""
    )

    if run.line is not None:
        location = (
            f"{location}:{run.line}"
            if location else f"строка {run.line}"
        )

    if package.reference:
        reference = escape(package.reference)
        location = (
            f"{location} – {reference}"
            if location else reference
        )

    if not location:
        return None

    return f"- {location}"


def _format_image_source(
    image: DockerImageMatch,
) -> Optional[str]:
    has_image_reference = (
        image.image is not None and
        bool(image.image.reference)
    )

    if not has_image_reference:
        return None

    return f"- образ: {escape(image.image.reference)}"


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


def _format_package_source(chain: Tuple[MatchResult, ...]) -> Optional[str]:
    if len(chain) == 2:
        requirements, package = chain

        if isinstance(requirements, RequirementsMatch):
            if isinstance(package, PackageDeclarationMatch):
                return _format_requirement_source(requirements, package)

        image, package = chain

        if isinstance(image, DockerImageMatch):
            if isinstance(package, PackageMatch):
                return _format_image_source(image)

    if len(chain) == 3:
        dockerfile, run, package = chain

        if isinstance(dockerfile, DockerfileMatch):
            if isinstance(run, DockerfileRunMatch):
                if isinstance(package, PackageDeclarationMatch):
                    return _format_dockerfile_source(dockerfile, run, package)

        compose, container, package = chain

        if isinstance(compose, DockerComposeContainersMatch):
            if isinstance(container, DockerComposeContainerMatch):
                if isinstance(package, PackageMatch):
                    return _format_container_source(compose, container)

    raise ValueError("Unsupported package source")


def _format_package(package: VulnTaskPackage) -> str:
    name = escape(package.name)
    version = escape(package.version)

    lines: List[str] = [
        f"#### Пакет {name}, версия {version}",
        "",
    ]

    sources: List[str] = []

    for chain in package.sources:
        source = _format_package_source(chain)

        if source is None:
            continue

        sources.append(source)

    if sources:
        content = ["Источники:", "", *sources]
        lines.extend(content)

    return "\n".join(lines)


def _format_package_vuln(vuln: PackageVulnResult) -> str:
    identifier = escape(vuln.id)
    summary = (
        f" – {escape(vuln.summary)}"
        if vuln.summary else ""
    )
    details = escape(vuln.details or "Описание отсутствует.")

    lines: List[str] = [
        f"### {identifier}{summary}",
        "",
        "Описание:",
        "",
        details,
    ]

    for package in vuln.packages:
        content = ["", _format_package(package)]
        lines.extend(content)

    return "\n".join(lines)
