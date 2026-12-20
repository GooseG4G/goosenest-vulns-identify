from fnmatch import fnmatchcase

from pathlib import Path
from typing import List, Set

from .models import SecretsTaskResult
from .settings import SecretsTaskSettingsEnvironment

from ..matches.models import MatchesTaskResult

from workflow.matchers.docker.compose.models import DockerComposeMatch
from workflow.matchers.secrets.content.models import SecretsContentMatch
from workflow.matchers.secrets.files.models import SecretFileMatch

__all__ = ["secrets_task"]


def _collect_environment(
    compose_matches: List[DockerComposeMatch],
    settings: SecretsTaskSettingsEnvironment,
) -> Set[str]:
    environment: Set[str] = set()

    for compose_match in compose_matches:
        is_compose_invalid = (
            compose_match.config is None or
            compose_match.error is not None
        )

        if is_compose_invalid:
            continue

        for service in compose_match.config.services.values():
            for variable in service.environment:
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
        matches_result.docker.compose,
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
