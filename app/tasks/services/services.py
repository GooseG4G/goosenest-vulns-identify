from collections import defaultdict
from pathlib import Path
from typing import DefaultDict, Dict, List, Set

from .models import (
    ServiceTaskResult, ServicesTaskResult, ServiceTaskSecrets,
    ServiceTaskAccess, ServiceTaskPermissions,
)
from .settings import ServiceTaskSettings, ServicesTaskSettings

from ..matches.models import MatchesTaskResult
from ..secrets.models import SecretsTaskResult

from integrations.docker.compose.models import DockerComposePort, DockerComposeVolume
from matchers.docker.compose.models import DockerComposeMatch, DockerComposeService
from matchers.docker.enums import DockerVolumeType

__all__ = ["services_task"]


def _collect_service_port(
    settings: ServiceTaskSettings,
    *,
    port: DockerComposePort,
) -> List[DockerComposePort]:
    results: List[DockerComposePort] = []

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
    ports: List[DockerComposePort],
) -> List[DockerComposePort]:
    results: List[DockerComposePort] = []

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
    service_volumes: List[DockerComposeVolume],
    secret_filepaths: Set[Path],
) -> Dict[Path, List[DockerComposeVolume]]:
    results: DefaultDict[Path, List[DockerComposeVolume]] = defaultdict(list)

    for service_volume in service_volumes:
        is_volume_invalid = (
            service_volume.type != DockerVolumeType.BIND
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
    secret_mounts: Dict[Path, List[DockerComposeVolume]],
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
    settings: ServiceTaskSettings,
    project_root: Path,
    compose_root: Path,
    *,
    service_name: str,
    compose_service: DockerComposeService,
    secrets_result: SecretsTaskResult,
) -> ServiceTaskResult:
    compose_ports = _collect_service_ports(
        settings,
        ports=compose_service.ports,
    )

    secret_mounts = _collect_secret_mounts(
        compose_root,
        service_volumes=compose_service.volumes,
        secret_filepaths=secrets_result.files,
    )

    secret_access = _collect_secret_access(
        settings,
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

    result = ServiceTaskResult(
        name=service_name,
        ports=compose_ports,
        secrets=service_secrets,
    )

    return result


def _collect_docker_compose(
    settings: ServicesTaskSettings,
    project_root: Path,
    *,
    compose_match: DockerComposeMatch,
    secrets_result: SecretsTaskResult,
) -> ServicesTaskResult:
    compose_root = project_root

    if compose_match.path is not None:
        compose_root = compose_match.path.resolve().parent

    results: List[ServiceTaskResult] = []

    for service_name, service_settings in settings:
        service = (
            compose_match.config.services
            .get(service_name, None)
        )

        if service is None:
            continue

        result = _collect_compose_service(
            service_settings,
            project_root,
            compose_root,
            service_name=service_name,
            compose_service=service,
            secrets_result=secrets_result,
        )

        results.append(result)

    result = ServicesTaskResult(
        path=compose_match.path,
        services=results,
    )

    return result


def services_task(
    matches_result: MatchesTaskResult,
    secrets_result: SecretsTaskResult,
    settings: ServicesTaskSettings,
) -> List[ServicesTaskResult]:
    results: List[ServicesTaskResult] = []
    project_root = matches_result.project.resolve()

    for compose_match in matches_result.docker.compose:
        is_compose_invalid = (
            compose_match.config is None or
            compose_match.error is not None
        )

        if is_compose_invalid:
            continue

        result = _collect_docker_compose(
            settings,
            project_root,
            compose_match=compose_match,
            secrets_result=secrets_result,
        )

        results.append(result)

    return results
