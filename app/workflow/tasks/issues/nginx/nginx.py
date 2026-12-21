from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

from .models import NginxTaskIssue, NginxIssueResult
from .enums import NginxIssueType
from .types import NginxSourceItem, NginxSourcesByPath

from ...matches.models import MatchesTaskResult

from integrations.docker.enums import DockerMountType

from workflow.matchers.docker.compose.config.models import (
    DockerComposeConfigMatch,
    DockerComposeServiceMatch,
)

from workflow.matchers.docker.models import DockerMatchMount
from workflow.matchers.nginx.models import NginxMatch, NginxNode
from workflow.matchers.models import MatchResult

__all__ = ["nginx_issue_task"]


def _is_nginx_http_listener(node: NginxNode) -> bool:
    if node.name != "listen":
        return False

    if not node.args:
        return False

    if "ssl" in node.args:
        return False

    address = node.args[0]

    result = (
        address == "80" or
        address.endswith(":80")
    )

    return result


def _has_nginx_http_listener(nginx_server: NginxNode) -> bool:
    for node in nginx_server.nodes:
        if _is_nginx_http_listener(node):
            return True

    return False


def _is_nginx_https_redirect(node: NginxNode) -> bool:
    if node.name != "return":
        return False

    if len(node.args) < 2:
        return False

    status, destination = node.args[:2]

    is_redirect_status = (
        status in {
            "301",
            "302",
            "303",
            "307",
            "308",
        }
    )

    if not is_redirect_status:
        return False

    is_https_destination = (
        destination.lower()
        .startswith("https://")
    )

    if not is_https_destination:
        return False
    
    return True


def _has_nginx_https_redirect(nginx_server: NginxNode) -> bool:
    for node in nginx_server.nodes:
        if _is_nginx_https_redirect(node):
            return True

        if node.name != "location":
            continue

        if node.args != ["/"]:
            continue

        for directive in node.nodes:
            if not _is_nginx_https_redirect(directive):
                continue

            return True

    return False


def _has_nginx_unknown_redirect(nodes: List[NginxNode]) -> bool:
    for node in nodes:
        if node.name in {"include", "rewrite"}:
            return True

        if _has_nginx_unknown_redirect(node.nodes):
            return True

    return False


def _get_nginx_issue(
    nginx_server: NginxNode,
    *,
    sources: List[Tuple[MatchResult, ...]],
) -> Optional[NginxTaskIssue]:
    if not _has_nginx_http_listener(nginx_server):
        return None

    if _has_nginx_https_redirect(nginx_server):
        return None

    if _has_nginx_unknown_redirect(nginx_server.nodes):
        return None

    result = NginxTaskIssue(
        type=NginxIssueType.HTTP_WITHOUT_HTTPS_REDIRECT,
        line=nginx_server.line,
        sources=sources,
    )

    return result


def _iter_nginx_servers(
    nodes: List[NginxNode],
) -> Iterator[NginxNode]:
    for node in nodes:
        if node.name == "server":
            yield node

        items = _iter_nginx_servers(node.nodes)
        yield from items


def _get_nginx_issues(
    nginx_match: NginxMatch,
    *,
    sources: List[Tuple[MatchResult, ...]],
) -> List[NginxTaskIssue]:
    results: List[NginxTaskIssue] = []
    nginx_servers = _iter_nginx_servers(nginx_match.nodes)

    for nginx_server in nginx_servers:
        result = _get_nginx_issue(
            nginx_server,
            sources=sources,
        )

        if result is None:
            continue

        results.append(result)

    return results


def _iter_nginx_sources(
    nginx_matches: List[NginxMatch],
    *,
    compose_matches: List[DockerComposeConfigMatch],
) -> Iterator[NginxSourceItem]:
    for compose_match in compose_matches:
        if compose_match.error is not None:
            continue

        service_matches = compose_match.services.values()

        for service_match in service_matches:
            if service_match.error is not None:
                continue

            for service_mount in service_match.volumes:
                for nginx_match in nginx_matches:
                    if nginx_match.error is not None:
                        continue

                    item = (
                        service_match, compose_match,
                        service_mount, nginx_match,
                    )

                    yield item


def _get_nginx_source(
    project_root: Path,
    *,
    service_match: DockerComposeServiceMatch,
    compose_match: DockerComposeConfigMatch,
    service_mount: DockerMatchMount,
    nginx_match: NginxMatch,
) -> Optional[Tuple[Path, Tuple[MatchResult, ...]]]:
    if service_match.image is None:
        return None

    if service_match.image.name != "nginx":
        return None

    compose_root = project_root

    if compose_match.path is not None:
        compose_root = (
            (project_root / compose_match.path)
            .resolve().parent
        )

    if service_mount.type != DockerMountType.BIND:
        return None

    if service_mount.source is None:
        return None

    mount_path = Path(service_mount.source)

    if not mount_path.is_absolute():
        mount_path = compose_root / mount_path

    mount_path = mount_path.resolve()

    if nginx_match.path is None:
        return None

    config_path = nginx_match.path

    if not config_path.is_absolute():
        config_path = project_root / config_path

    config_path = config_path.resolve()

    if not config_path.is_relative_to(mount_path):
        return None

    nginx_source = (
        compose_match, 
        service_match, 
        nginx_match,
    )
    
    result = (config_path, nginx_source)
    return result


def _get_nginx_sources(
    compose_matches: List[DockerComposeConfigMatch],
    *,
    project_root: Path,
    nginx_matches: List[NginxMatch],
) -> NginxSourcesByPath:
    results: NginxSourcesByPath = defaultdict(list)
    
    items = _iter_nginx_sources(
        nginx_matches,
        compose_matches=compose_matches,
    )

    for service_match, compose_match, service_mount, nginx_match in items:
        result = _get_nginx_source(
            project_root,
            service_match=service_match,
            compose_match=compose_match,
            service_mount=service_mount,
            nginx_match=nginx_match,
        )

        if result is None:
            continue

        config_path, nginx_source = result

        if nginx_source in results[config_path]:
            continue

        results[config_path].append(nginx_source)

    return results


def nginx_issue_task(matches_result: MatchesTaskResult) -> List[NginxIssueResult]:
    project_root = matches_result.project.resolve()

    sources_by_path = _get_nginx_sources(
        matches_result.docker.compose.configs,
        project_root=project_root,
        nginx_matches=matches_result.nginx,
    )

    matches_by_path: Dict[Path, NginxMatch] = {}

    for nginx_match in matches_result.nginx:
        if nginx_match.error is not None:
            continue

        if nginx_match.path is None:
            continue

        config_path = (project_root / nginx_match.path).resolve()

        if config_path not in sources_by_path:
            continue

        if config_path in matches_by_path:
            is_invalid_match = (
                matches_by_path[config_path].nodes 
                != nginx_match.nodes
            )

            if not is_invalid_match:
                continue

            error_message = (
                f"Conflicting Nginx matches for "
                f"{config_path}"
            )

            raise ValueError(error_message)

        matches_by_path[config_path] = nginx_match

    results: List[NginxIssueResult] = []

    for config_path, nginx_match in matches_by_path.items():
        issues = _get_nginx_issues(
            nginx_match,
            sources=sources_by_path[config_path],
        )

        if not issues:
            continue

        result = NginxIssueResult(
            path=config_path,
            issues=issues,
        )

        results.append(result)

    return results
