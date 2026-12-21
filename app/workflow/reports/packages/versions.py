from html import escape
from typing import List, Optional, Tuple

from workflow.matchers.models import MatchResult
from workflow.matchers.requirements.models import RequirementsMatch
from workflow.matchers.packages.declarations.models import PackageDeclarationMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch, DockerfileRunMatch

from ...tasks.packages.versions.models import PackageVersionResult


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


def _format_package_source(chain: Tuple[MatchResult, ...]) -> Optional[str]:
    if len(chain) == 2:
        requirements, package = chain

        if isinstance(requirements, RequirementsMatch):
            if isinstance(package, PackageDeclarationMatch):
                return _format_requirement_source(requirements, package)

    if len(chain) == 3:
        dockerfile, run, package = chain

        if isinstance(dockerfile, DockerfileMatch):
            if isinstance(run, DockerfileRunMatch):
                if isinstance(package, PackageDeclarationMatch):
                    return _format_dockerfile_source(dockerfile, run, package)

    raise ValueError("Unsupported package source")


def _format_package_version(version: PackageVersionResult) -> str:
    name = escape(version.name)
    manager = escape(version.manager.value)
    lines = [f"### {name}", "", f"Менеджер пакетов: {manager}"]

    sources: List[str] = []

    for chain in version.sources:
        source = _format_package_source(chain)

        if source is None:
            continue

        sources.append(source)

    if sources:
        content = ["", "Источники:", "", *sources]
        lines.extend(content)

    return "\n".join(lines)
