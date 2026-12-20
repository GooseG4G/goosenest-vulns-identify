from fnmatch import fnmatchcase

from pathlib import Path
from typing import Iterator, List, Set

from .models import SecretsTaskResult
from .settings import SecretsTaskSettingsEnvironment

from ..matches.models import MatchesTaskResult

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.docker.compose.containers.models import DockerComposeContainersMatch
from workflow.matchers.secrets.content.models import SecretsContentMatch
from workflow.matchers.secrets.files.models import SecretFileMatch

__all__ = ["secrets_task"]


def _iter_config_variables(
    compose_matches: List[DockerComposeConfigMatch],
) -> Iterator[str]:
    for compose_match in compose_matches:
        is_compose_invalid = (
            compose_match.error is not None
        )

        if is_compose_invalid:
            continue

        for service in compose_match.services.values():
            for variable in service.environment:
                yield variable


def _iter_container_variables(
    compose_matches: List[DockerComposeContainersMatch],
) -> Iterator[str]:
    for compose_match in compose_matches:
        if compose_match.error is not None:
            continue

        for container_match in compose_match.containers:
            if container_match.error is not None:
                continue

            if container_match.container is None:
                continue

            for variable in container_match.environment:
                yield variable


def _collect_environment(
    compose_matches: List[DockerComposeConfigMatch],
    container_matches: List[DockerComposeContainersMatch],
    settings: SecretsTaskSettingsEnvironment,
) -> Set[str]:
    environment: Set[str] = set()

    variables = [
        _iter_config_variables(compose_matches),
        _iter_container_variables(container_matches),
    ]

    for items in variables:
        for variable in items:
            matches = any(
                fnmatchcase(variable, pattern)
                for pattern in settings.match
            )

            if not matches:
                continue

            ignored = any(
                fnmatchcase(variable, pattern)
                for pattern in settings.ignore
            )

            if ignored:
                continue

            environment.add(variable)

    return environment


def _collect_files(
    content_matches: List[SecretsContentMatch],
    file_matches: List[SecretFileMatch],
) -> Set[Path]:
    content_paths: Set[Path] = set()

    for secret_match in content_matches:
        is_secret_invalid = (
            secret_match.path is None or
            secret_match.error is not None
        )

        if is_secret_invalid:
            continue

        if not secret_match.matches:
            continue

        content_paths.add(secret_match.path.resolve())

    files: Set[Path] = set()

    for file_match in file_matches:
        is_file_invalid = (
            file_match.path is None or
            file_match.error is not None
        )

        if is_file_invalid:
            continue

        if file_match.path.resolve() not in content_paths:
            continue

        files.add(file_match.path.resolve())

    return files


def secrets_task(
    matches_result: MatchesTaskResult,
    settings: SecretsTaskSettingsEnvironment,
) -> SecretsTaskResult:
    environment = _collect_environment(
        matches_result.docker.compose.configs,
        matches_result.docker.compose.containers,
        settings,
    )

    files = _collect_files(
        matches_result.secrets.content,
        matches_result.secrets.files,
    )

    result = SecretsTaskResult(
        environment=environment,
        files=files,
    )

    return result
