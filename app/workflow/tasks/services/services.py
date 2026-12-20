from collections import defaultdict

from pathlib import Path
from typing import DefaultDict, Dict, Iterator, List, Optional, Set

from .models import (
    ServiceTaskResult, ServiceTaskCompose, ServiceTaskSecrets,
    ServiceTaskAccess, ServiceTaskPermissions,
)

from .types import ComposeServiceItem
from .settings import ServiceTaskSettings

from ..matches.models import MatchesTaskResult
from ..secrets.models import SecretsTaskResult

from integrations.docker.enums import DockerMountType
from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch, DockerComposeServiceMatch

from workflow.matchers.docker.models import DockerMatchMount, DockerMatchPort

__all__ = ["services_task"]


def _collect_service_port(
    settings: ServiceTaskSettings,
    *,
    port: DockerMatchPort,
) -> List[DockerMatchPort]:
    results: List[DockerMatchPort] = []

    if port.published is None:
        return results

    start, separator, end = (
        port.published
        .partition("-")
    )

    if not separator:
        end = start

    start, end = int(start), int(end)

    for published in range(start, end + 1):
        if published in settings.ports:
            continue

        update = {"published": str(published)}
        result = port.model_copy(update=update)

        results.append(result)

    return results


def _collect_service_ports(
    settings: ServiceTaskSettings,
    *,
    ports: List[DockerMatchPort],
) -> List[DockerMatchPort]:
    results: List[DockerMatchPort] = []

    for port in ports:
        matches = _collect_service_port(
            settings,
            port=port,
        )

        results.extend(matches)

    return results


def _collect_secret_mounts(
    compose_root: Path,
    *,
    service_volumes: List[DockerMatchMount],
    secret_filepaths: Set[Path],
) -> Dict[Path, List[DockerMatchMount]]:
    results: DefaultDict[Path, List[DockerMatchMount]] = defaultdict(list)

    for service_volume in service_volumes:
        is_volume_invalid = (
            service_volume.type != DockerMountType.BIND
            or service_volume.source is None
        )

        if is_volume_invalid:
            continue

        volume_path = Path(service_volume.source)

        if not volume_path.is_absolute():
            volume_path = compose_root / volume_path

        volume_path = volume_path.resolve()

        for secret_filepath in secret_filepaths:
            if not secret_filepath.is_relative_to(volume_path):
                continue

            results[secret_filepath].append(service_volume)

    return {**results}


def _collect_secret_access(
    settings: ServiceTaskSettings,
    project_root: Path,
    *,
    service_variables: Set[str],
    secret_variables: Set[str],
    secret_filepaths: Set[Path],
) -> ServiceTaskAccess:
    variables: Set[str] = set()

    for variable in service_variables:
        if variable not in secret_variables:
            continue

        if variable in settings.secrets.environment:
            continue

        variables.add(variable)

    mount_paths = {
        (project_root / path).resolve()
        for path in settings.secrets.mounts
    }

    filepaths: Set[Path] = set()

    for secret_filepath in secret_filepaths:
        if secret_filepath in mount_paths:
            continue

        filepaths.add(secret_filepath)

    result = ServiceTaskAccess(
        environment=variables,
        mounts=filepaths,
    )

    return result


def _collect_secret_permissions(
    secret_mounts: Dict[Path, List[DockerMatchMount]],
) -> ServiceTaskPermissions:
    filepaths: Set[Path] = set()

    for secret_filepath, service_volumes in secret_mounts.items():
        writable = any(
            not volume.read_only
            for volume in service_volumes
        )

        if not writable:
            continue

        filepaths.add(secret_filepath)

    result = (
        ServiceTaskPermissions
        (mounts=filepaths)
    )

    return result


def _collect_compose_service(
    service_settings: ServiceTaskSettings,
    project_root: Path,
    *,
    compose_service: DockerComposeServiceMatch,
    compose_path: Optional[Path],
    secrets_result: SecretsTaskResult,
) -> ServiceTaskCompose:
    compose_root = project_root

    if compose_path is not None:
        compose_root = compose_path.resolve().parent

    compose_ports = _collect_service_ports(
        service_settings,
        ports=compose_service.ports,
    )

    secret_mounts = _collect_secret_mounts(
        compose_root,
        service_volumes=compose_service.volumes,
        secret_filepaths=secrets_result.files,
    )

    secret_access = _collect_secret_access(
        service_settings,
        project_root,
        service_variables=set(compose_service.environment),
        secret_variables=secrets_result.environment,
        secret_filepaths=set(secret_mounts),
    )

    secret_permissions = (
        _collect_secret_permissions
        (secret_mounts)
    )

    service_secrets = ServiceTaskSecrets(
        access=secret_access,
        permissions=secret_permissions,
    )

    result = ServiceTaskCompose(
        path=compose_path,
        ports=compose_ports,
        secrets=service_secrets,
    )

    return result


def _iter_compose_services(
    settings_by_service: Dict[str, ServiceTaskSettings],
    *,
    compose_matches: List[DockerComposeConfigMatch],
) -> Iterator[ComposeServiceItem]:
    for compose_match in compose_matches:
        is_compose_invalid = (
            compose_match.error is not None
        )

        if is_compose_invalid:
            continue

        compose_by_service = compose_match.services.items()

        for service_name, compose_service in compose_by_service:
            service_settings = (
                settings_by_service
                .get(service_name, None)
            )

            if service_settings is None:
                continue

            item = (
                service_name, service_settings,
                compose_service, compose_match.path,
            )

            yield item


def services_task(
    matches_result: MatchesTaskResult,
    secrets_result: SecretsTaskResult,
    settings_by_service: Dict[str, ServiceTaskSettings],
) -> List[ServiceTaskResult]:
    results: List[ServiceTaskResult] = []

    project_root = matches_result.project.resolve()

    compose_by_service: DefaultDict[
        str,
        List[ServiceTaskCompose],
    ] = defaultdict(list)

    items = _iter_compose_services(
        settings_by_service,
        compose_matches=matches_result.docker.compose.configs,
    )

    for service_name, service_settings, compose_service, compose_path in items:
        result = _collect_compose_service(
            service_settings,
            project_root,
            compose_service=compose_service,
            compose_path=compose_path,
            secrets_result=secrets_result,
        )

        compose_by_service[service_name].append(result)

    for service_name, compose_results in compose_by_service.items():
        result = ServiceTaskResult(
            name=service_name,
            compose=compose_results,
        )

        results.append(result)

    return results
