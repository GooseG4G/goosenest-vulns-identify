from fnmatch import fnmatchcase
from typing import Iterator, List, Set

from .settings import SecretSettingsEnvironment

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.docker.compose.containers.models import DockerComposeContainersMatch
from workflow.tasks.matches.models import DockerComposeMatches

__all__ = ["get_secret_environment"]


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


def get_secret_environment(
    compose_matches: DockerComposeMatches,
    settings: SecretSettingsEnvironment,
) -> Set[str]:
    environment: Set[str] = set()

    variables = [
        _iter_config_variables(compose_matches.configs),
        _iter_container_variables(compose_matches.containers),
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
