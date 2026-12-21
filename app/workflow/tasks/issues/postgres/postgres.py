from typing import List

from .models import PostgresIssue

from ...matches.models import MatchesTaskResult

__all__ = ["postgres_issue_task"]


def postgres_issue_task(matches_result: MatchesTaskResult) -> List[PostgresIssue]:
    results: List[PostgresIssue] = []

    for config_match in matches_result.docker.compose.configs:
        if config_match.error is not None:
            continue

        for service_name, service_match in config_match.services.items():
            if service_match.error is not None:
                continue

            if service_match.image is None or service_match.image.name != "postgres":
                continue

            if service_match.environment.get("POSTGRES_HOST_AUTH_METHOD") == "trust":
                result = PostgresIssue(
                    path=config_match.path,
                    service=service_name,
                )

                results.append(result)

            if config_match.path is None:
                continue

            for compose_match in matches_result.docker.compose.containers:
                if compose_match.error is not None or compose_match.path is None:
                    continue

                if compose_match.path.resolve() != config_match.path.resolve():
                    continue

                for container_match in compose_match.containers:
                    if container_match.error is not None:
                        continue

                    if container_match.container is None:
                        continue

                    if container_match.container.service != service_name:
                        continue

                    if container_match.environment.get("POSTGRES_HOST_AUTH_METHOD") != "trust":
                        continue

                    result = PostgresIssue(
                        path=compose_match.path,
                        service=service_name,
                        container=container_match.container.name,
                    )

                    results.append(result)

    return results
