from pathlib import Path, PurePosixPath
from typing import Iterator, List

from .models import NginxIssue
from ..matches.models import MatchesTaskResult

from integrations.docker.enums import DockerMountType
from workflow.matchers.nginx.models import NginxNode

from workflow.matchers.docker.models import DockerMatchMount

__all__ = ["nginx_task"]


def _matches_mount(filepath: Path, volume: DockerMatchMount, root: Path) -> bool:
    if volume.type != DockerMountType.BIND or volume.source is None:
        return False

    source = Path(volume.source)

    if not source.is_absolute():
        source = root / source

    source = source.resolve()
    filepath = filepath.resolve()
    target = PurePosixPath(volume.target)

    if filepath != source:
        try:
            relative = filepath.relative_to(source)

        except ValueError:
            return False

        target = target.joinpath(*relative.parts)

    nginx_config = PurePosixPath("/etc/nginx/nginx.conf")
    nginx_conf_d = PurePosixPath("/etc/nginx/conf.d")

    if target == nginx_config:
        return True

    return target.is_relative_to(nginx_conf_d) and target.suffix == ".conf"


def _iter_servers(nodes: List[NginxNode]) -> Iterator[NginxNode]:
    for node in nodes:
        if node.name == "server":
            yield node
            continue

        yield from _iter_servers(node.nodes)


def _has_http_listener(server: NginxNode) -> bool:
    for node in server.nodes:
        if node.name != "listen" or not node.args:
            continue

        if "ssl" in node.args:
            continue

        address = node.args[0]

        if address == "80" or address.endswith(":80"):
            return True

    return False


def _has_unknown_redirect(nodes: List[NginxNode]) -> bool:
    for node in nodes:
        if node.name in {"include", "rewrite", "if", "error_page"}:
            return True

        if node.name == "return" and len(node.args) >= 2:
            code, destination, *_ = node.args

            if code in {"301", "302", "303", "307", "308"}:
                if destination.lower().startswith("https://"):
                    return True

                if "$" in destination:
                    return True

        if _has_unknown_redirect(node.nodes):
            return True

    return False


def nginx_task(matches_result: MatchesTaskResult) -> List[NginxIssue]:
    results: List[NginxIssue] = []

    for compose in matches_result.docker.compose.configs:
        if compose.error is not None:
            continue

        root = matches_result.project

        if compose.path is not None:
            root = compose.path.resolve().parent

        for name, service in compose.services.items():
            if service.image is None:
                continue

            if service.image.name != "nginx":
                continue

            for config in matches_result.nginx:
                if config.path is None or config.error is not None:
                    continue

                mounted = any(
                    _matches_mount(config.path, volume, root)
                    for volume in service.volumes
                )

                if not mounted:
                    continue

                for server in _iter_servers(config.nodes):
                    if not _has_http_listener(server):
                        continue

                    if _has_unknown_redirect(server.nodes):
                        continue

                    result = NginxIssue(
                        type="nginx_http",
                        description="HTTP server has no detected HTTPS redirect",
                        path=config.path,
                        line=server.line,
                        service=name,
                    )

                    results.append(result)

    return results
