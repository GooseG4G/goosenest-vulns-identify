from collections import defaultdict
from pathlib import Path
from typing import Iterator, List

from .enums import PostgresIssueType
from .models import PostgresTaskIssue, PostgresIssueResult
from .types import PostgresIssueItem, PostgresSourcesByIssue

from ...matches.models import DockerComposeMatches, MatchesTaskResult

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch

__all__ = ["postgres_issue_task"]


def _iter_config_issues(
    compose_matches: List[DockerComposeConfigMatch],
) -> Iterator[PostgresIssueItem]:
    for compose_match in compose_matches:
        if compose_match.error is not None:
            continue

        service_matches = compose_match.services.values()

        for service_match in service_matches:
            if service_match.error is not None:
                continue

            item = (
                service_match.image,
                service_match.environment,
                (compose_match, service_match),
            )

            yield item


def _iter_container_issues(
    project_root: Path,
    *,
    compose_matches: DockerComposeMatches,
) -> Iterator[PostgresIssueItem]:
    for config_match in compose_matches.configs:
        if config_match.error is not None:
            continue

        if config_match.path is None:
            continue

        config_path = (project_root / config_match.path).resolve()

        for containers_match in compose_matches.containers:
            if containers_match.error is not None:
                continue

            if containers_match.path is None:
                continue

            containers_path = (project_root / containers_match.path).resolve()

            if containers_path != config_path:
                continue

            for container_match in containers_match.containers:
                if container_match.error is not None:
                    continue

                if container_match.container is None:
                    continue

                service_name = container_match.container.service
                service_match = config_match.services.get(service_name)

                if service_match is None:
                    continue

                if service_match.error is not None:
                    continue

                item = (
                    service_match.image,
                    container_match.environment,
                    (containers_match, container_match),
                )

                yield item


def _get_postgres_issues(
    items: Iterator[PostgresIssueItem],
) -> PostgresSourcesByIssue:
    results: PostgresSourcesByIssue = defaultdict(list)

    for image, environment, source in items:
        if image is None:
            continue

        if image.name != "postgres":
            continue

        if environment.get("POSTGRES_HOST_AUTH_METHOD") != "trust":
            continue

        issue_type = PostgresIssueType.TRUST_AUTHENTICATION

        if source in results[issue_type]:
            continue

        results[issue_type].append(source)

    return results


def postgres_issue_task(matches_result: MatchesTaskResult) -> PostgresIssueResult:
    sources: PostgresSourcesByIssue = defaultdict(list)

    config_items = _iter_config_issues(
        matches_result.docker.compose.configs,
    )

    config_sources = _get_postgres_issues(config_items)

    for issue_type, items in config_sources.items():
        sources[issue_type].extend(items)

    container_items = _iter_container_issues(
        matches_result.project.resolve(),
        compose_matches=matches_result.docker.compose,
    )

    container_sources = _get_postgres_issues(container_items)

    for issue_type, items in container_sources.items():
        sources[issue_type].extend(items)

    issues: List[PostgresTaskIssue] = []

    for issue_type, items in sources.items():
        issue = PostgresTaskIssue(
            type=issue_type,
            sources=items,
        )

        issues.append(issue)

    result = PostgresIssueResult(issues=issues)
    return result
