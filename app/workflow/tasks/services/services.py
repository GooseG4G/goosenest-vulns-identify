from collections import defaultdict

from pathlib import Path
from typing import DefaultDict, Dict, Iterator, List, Set, Tuple

from .models import (
    ServiceTaskResult, ServiceTaskViolation, ServiceTaskSecrets,
    ServiceTaskAccess, ServiceTaskPermissions,
)
from .settings import ServiceTaskSettings
from .types import ServiceData, ServiceItem

from ..matches.models import MatchesTaskResult
from workflow.secrets.environment.settings import SecretSettingsEnvironment
from workflow.secrets.environment import get_secret_environment
from workflow.secrets.files import get_secret_files

from integrations.docker.enums import DockerMountType
from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.docker.compose.containers.models import DockerComposeContainersMatch
from workflow.matchers.docker.models import DockerMatchMount, DockerMatchPort
from workflow.matchers.models import FileMatch, MatchResult

__all__ = ["services_task"]


def _get_service_port(
    *,
    service_port: DockerMatchPort,
    service_settings: ServiceTaskSettings,
) -> List[DockerMatchPort]:
    results: List[DockerMatchPort] = []

    if service_port.published is None:
        return results

    start, separator, end = (
        service_port.published
        .partition("-")
    )

    if not separator:
        end = start

    start, end = int(start), int(end)

    for published in range(start, end + 1):
        if published in service_settings.ports:
            continue

        update = {"published": str(published)}
        result = service_port.model_copy(update=update)

        results.append(result)

    return results


def _get_service_ports(
    *,
    service_ports: List[DockerMatchPort],
    service_settings: ServiceTaskSettings,
) -> List[DockerMatchPort]:
    results: List[DockerMatchPort] = []

    for port in service_ports:
        matches = _get_service_port(
            service_port=port,
            service_settings=service_settings,
        )

        results.extend(matches)

    return results


def _get_secret_mounts(
    compose_root: Path,
    *,
    service_mounts: List[DockerMatchMount],
    secret_filepaths: Set[Path],
) -> Dict[Path, List[DockerMatchMount]]:
    results: DefaultDict[Path, List[DockerMatchMount]] = defaultdict(list)

    for service_mount in service_mounts:
        is_mount_invalid = (
            service_mount.type != DockerMountType.BIND
            or service_mount.source is None
        )

        if is_mount_invalid:
            continue

        mount_path = Path(service_mount.source)

        if not mount_path.is_absolute():
            mount_path = compose_root / mount_path

        mount_path = mount_path.resolve()

        for secret_filepath in secret_filepaths:
            if not secret_filepath.is_relative_to(mount_path):
                continue

            results[secret_filepath].append(service_mount)

    return {**results}


def _get_secret_access(
    project_root: Path,
    *,
    secret_variables: Set[str],
    secret_filepaths: Set[Path],
    service_variables: Set[str],
    service_settings: ServiceTaskSettings,
) -> ServiceTaskAccess:
    variables: Set[str] = set()

    for variable in service_variables:
        if variable not in secret_variables:
            continue

        if variable in service_settings.secrets.environment:
            continue

        variables.add(variable)

    secret_mounts = {
        (project_root / path).resolve()
        for path in service_settings.secrets.mounts
    }

    filepaths: Set[Path] = set()

    for filepath in secret_filepaths:
        if filepath in secret_mounts:
            continue

        filepaths.add(filepath)

    result = ServiceTaskAccess(
        environment=variables,
        mounts=filepaths,
    )

    return result


def _get_secret_permissions(
    secret_mounts: Dict[Path, List[DockerMatchMount]],
) -> ServiceTaskPermissions:
    filepaths: Set[Path] = set()

    for secret_filepath, service_mounts in secret_mounts.items():
        mount_writable = any(
            not mount.read_only
            for mount in service_mounts
        )

        if not mount_writable:
            continue

        filepaths.add(secret_filepath)

    result = (
        ServiceTaskPermissions
        (mounts=filepaths)
    )

    return result


def _iter_config_service_items(
    settings_by_service: Dict[str, ServiceTaskSettings],
    *,
    compose_matches: List[DockerComposeConfigMatch],
) -> Iterator[ServiceItem]:
    for compose_match in compose_matches:
        if compose_match.error is not None:
            continue

        services = compose_match.services.items()

        for service_name, service_match in services:
            service_settings = (
                settings_by_service
                .get(service_name, None)
            )

            if service_settings is None:
                continue

            service_data = (
                service_match.ports,
                service_match.volumes,
                service_match.environment,
            )

            service_source = (compose_match, service_match)

            item = (
                service_name, service_settings,
                service_data, service_source,
            )

            yield item

def _iter_container_service_items(
    settings_by_service: Dict[str, ServiceTaskSettings],
    *,
    compose_matches: List[DockerComposeContainersMatch],
) -> Iterator[ServiceItem]:
    for compose_match in compose_matches:
        if compose_match.error is not None:
            continue

        for container_match in compose_match.containers:
            if container_match.error is not None:
                continue

            if container_match.container is None:
                continue

            service_name = (
                container_match.container
                .service
            )

            service_settings = (
                settings_by_service
                .get(service_name, None)
            )

            if service_settings is None:
                continue

            service_data = (
                container_match.ports,
                container_match.mounts,
                container_match.environment,
            )

            service_source = (compose_match, container_match)

            item = (
                service_name, service_settings,
                service_data, service_source,
            )

            yield item


def _get_service_violation(
    project_root: Path,
    secret_variables: Set[str],
    secret_filepaths: Set[Path],
    *,
    service_data: ServiceData,
    service_source: Tuple[MatchResult, ...],
    service_settings: ServiceTaskSettings,
) -> ServiceTaskViolation:
    ports, mounts, environment = service_data
    compose_root = project_root

    for node in service_source:
        if isinstance(node, FileMatch) and node.path is not None:
            compose_root = (project_root / node.path).resolve().parent
            break

    port_violations = _get_service_ports(
        service_ports=ports,
        service_settings=service_settings,
    )

    secret_mounts = _get_secret_mounts(
        compose_root,
        service_mounts=mounts,
        secret_filepaths=secret_filepaths,
    )

    secret_access = _get_secret_access(
        project_root,
        secret_variables=secret_variables,
        secret_filepaths=set(secret_mounts),
        service_variables=set(environment),
        service_settings=service_settings,
    )

    secret_permissions = _get_secret_permissions(secret_mounts)

    secrets = ServiceTaskSecrets(
        access=secret_access,
        permissions=secret_permissions,
    )

    result = ServiceTaskViolation(
        source=service_source,
        ports=port_violations,
        secrets=secrets,
    )

    return result


def _get_service_violations(
    project_root: Path,
    secret_variables: Set[str],
    secret_filepaths: Set[Path],
    *,
    items: Iterator[ServiceItem],
) -> Dict[str, List[ServiceTaskViolation]]:
    results: DefaultDict[str, List[ServiceTaskViolation]] = defaultdict(list)

    for name, settings, data, source in items:
        result = _get_service_violation(
            project_root,
            secret_variables,
            secret_filepaths,
            service_settings=settings,
            service_data=data,
            service_source=source,
        )

        results[name].append(result)

    return {**results}


def services_task(
    matches_result: MatchesTaskResult,
    settings_by_service: Dict[str, ServiceTaskSettings],
    secrets_settings: SecretSettingsEnvironment,
) -> List[ServiceTaskResult]:
    project_root = matches_result.project.resolve()

    secret_variables = get_secret_environment(
        matches_result.docker.compose,
        secrets_settings,
    )

    secret_filepaths = get_secret_files(
        matches_result.secrets.content,
        matches_result.secrets.files,
    )

    config_items = _iter_config_service_items(
        settings_by_service,
        compose_matches=matches_result.docker.compose.configs,
    )

    config_results = _get_service_violations(
        project_root,
        secret_variables,
        secret_filepaths,
        items=config_items,
    )

    container_items = _iter_container_service_items(
        settings_by_service,
        compose_matches=matches_result.docker.compose.containers,
    )

    container_results = _get_service_violations(
        project_root,
        secret_variables,
        secret_filepaths,
        items=container_items,
    )

    violations: DefaultDict[str, List[ServiceTaskViolation]] = defaultdict(list)

    for name, items in config_results.items():
        violations[name].extend(items)

    for name, items in container_results.items():
        violations[name].extend(items)

    results: List[ServiceTaskResult] = []

    for name, items in violations.items():
        result = ServiceTaskResult(
            name=name,
            violations=items,
        )

        results.append(result)

    return results
