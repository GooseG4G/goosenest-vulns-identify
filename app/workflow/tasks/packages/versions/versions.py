from collections import defaultdict
from typing import Iterator, List

from .models import PackageVersionResult
from .types import DockerfilePackageItem, PackageVersionSourcesByKey, RequirementPackageItem

from ...matches.models import MatchesTaskResult

from workflow.matchers.packages.enums import PackageManager
from workflow.matchers.requirements.models import RequirementsMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch

__all__ = ["package_versions_task"]


def _iter_requirement_packages(
    requirements_matches: List[RequirementsMatch],
) -> Iterator[RequirementPackageItem]:
    for requirements_match in requirements_matches:
        for package_match in requirements_match.packages:
            yield package_match, requirements_match


def _collect_requirement_sources(
    requirements_matches: List[RequirementsMatch],
) -> PackageVersionSourcesByKey:
    sources: PackageVersionSourcesByKey = defaultdict(list)
    items = _iter_requirement_packages(requirements_matches)

    for package_match, requirements_match in items:
        is_package_invalid = (
            package_match.error is not None
            or package_match.name is None
            or package_match.pinned is None
        )

        if is_package_invalid:
            continue

        if package_match.pinned:
            continue

        key = (package_match.name, PackageManager.PIP)

        source = (requirements_match, package_match)

        sources[key].append(source)

    return sources


def _iter_dockerfile_packages(
    dockerfile_matches: List[DockerfileMatch],
) -> Iterator[DockerfilePackageItem]:
    for dockerfile_match in dockerfile_matches:
        for dockerfile_run in dockerfile_match.runs:
            metadata = [
                (dockerfile_run.apt, PackageManager.APT),
                (dockerfile_run.pip, PackageManager.PIP),
            ]

            for packages_match, package_manager in metadata:
                if packages_match.error is not None:
                    continue

                for package_match in packages_match.packages:
                    item = (
                        package_match, package_manager,
                        dockerfile_run, dockerfile_match,
                    )

                    yield item


def _collect_dockerfile_package_sources(
    dockerfile_matches: List[DockerfileMatch],
) -> PackageVersionSourcesByKey:
    sources: PackageVersionSourcesByKey = defaultdict(list)

    items = _iter_dockerfile_packages(dockerfile_matches)

    for package_match, manager, dockerfile_run, dockerfile_match in items:
        is_package_invalid = (
            package_match.error is not None
            or package_match.name is None
            or package_match.pinned is None
        )

        if is_package_invalid:
            continue

        if package_match.pinned:
            continue

        key = (package_match.name, manager)
        
        source = (dockerfile_match, dockerfile_run, package_match)

        sources[key].append(source)

    return sources


def package_versions_task(
    matches_result: MatchesTaskResult,
) -> List[PackageVersionResult]:
    sources: PackageVersionSourcesByKey = defaultdict(list)

    requirement_sources = (
        _collect_requirement_sources
        (matches_result.requirements)
    )

    for key, items in requirement_sources.items():
        sources[key].extend(items)

    dockerfile_sources = (
        _collect_dockerfile_package_sources
        (matches_result.docker.dockerfiles)
    )

    for key, items in dockerfile_sources.items():
        sources[key].extend(items)

    results: List[PackageVersionResult] = []

    for key, items in sources.items():
        name, manager = key

        result = PackageVersionResult(
            name=name,
            manager=manager,
            sources=items,
        )
        
        results.append(result)

    return results
