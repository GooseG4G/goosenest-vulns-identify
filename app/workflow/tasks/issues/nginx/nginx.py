from pathlib import Path
from typing import Iterator, List, Optional, Tuple

from .models import NginxIssueResult
from .enums import NginxIssueType
from .types import NginxIssueItem

from ...matches.models import MatchesTaskResult

from integrations.docker.enums import DockerMountType
from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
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
    source: Tuple[MatchResult, ...],
) -> Optional[NginxIssueResult]:
    if not _has_nginx_http_listener(nginx_server):
        return None

    if _has_nginx_https_redirect(nginx_server):
        return None

    if _has_nginx_unknown_redirect(nginx_server.nodes):
        return None

    result = NginxIssueResult(
        type=NginxIssueType.HTTP_WITHOUT_HTTPS_REDIRECT,
        line=nginx_server.line,
        source=source,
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


def _iter_nginx_issue_items(
    nginx_matches: List[NginxMatch],
    *,
    compose_matches: List[DockerComposeConfigMatch],
) -> Iterator[NginxIssueItem]:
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


def _get_nginx_issues(
    compose_matches: List[DockerComposeConfigMatch],
    *,
    project_root: Path,
    nginx_matches: List[NginxMatch],
) -> List[NginxIssueResult]:
    results: List[NginxIssueResult] = []
    service_items = _iter_nginx_issue_items(
        nginx_matches,
        compose_matches=compose_matches,
    )

    for service_match, compose_match, service_mount, nginx_match in service_items:
        if service_match.image is None:
            continue

        if service_match.image.name != "nginx":
            continue

        compose_root = project_root

        if compose_match.path is not None:
            compose_root = (
                compose_match.path
                .resolve().parent
            )

        if service_mount.type != DockerMountType.BIND:
            continue

        if service_mount.source is None:
            continue

        mount_path = Path(service_mount.source)

        if not mount_path.is_absolute():
            mount_path = compose_root / mount_path

        mount_path = mount_path.resolve()

        if nginx_match.path is None:
            continue

        config_path = nginx_match.path

        if not config_path.is_absolute():
            config_path = project_root / config_path

        config_path = config_path.resolve()

        if not config_path.is_relative_to(mount_path):
            continue

        nginx_servers = _iter_nginx_servers(nginx_match.nodes)

        for nginx_server in nginx_servers:
            source = (compose_match, service_match, nginx_match)

            result = _get_nginx_issue(
                nginx_server,
                source=source,
            )

            if result is None:
                continue

            results.append(result)

    return results


def nginx_issue_task(matches_result: MatchesTaskResult) -> List[NginxIssueResult]:
    raise NotImplementedError("Nginx issue task is being reworked")
