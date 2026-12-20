from subprocess import SubprocessError
from typing import Dict, List, Optional

from .models import (
    DockerComposeContainerMatch,
    DockerComposeContainersMatch,
)

from .. import DockerComposeMatcher
from ..config.models import DockerComposeConfigMatch

from ...models import DockerMatchMount, DockerMatchPort

from ....models import MatchError
from ....packages.models import PackagesMatch
from ....packages.packages import PackageMatcher

from integrations.docker import get_docker

from integrations.docker.models import (
    DockerContainerMount,
    DockerContainerNetworkSettings,
)

from integrations.docker.enums import DockerPortProtocol
from integrations.docker.compose.models import DockerComposeContainer

__all__ = [
    "DockerComposeContainersMatcher",
    "get_docker_compose_containers_matcher",
]


class DockerComposeContainersMatcher(PackageMatcher, DockerComposeMatcher):
    def __init__(self, docker_binary: str) -> None:
        super().__init__(docker_binary)

        self._docker = get_docker(binary=docker_binary)

    def _match_apt_packages(
        self,
        container_id: str,
    ) -> PackagesMatch:
        args = [
            "dpkg-query", "-W",
            "-f=${binary:Package}\t${Version}\n",
        ]

        try:
            stdout = self._docker.exec(
                container_id,
                *args
            )

            packages = self._parse_apt_packages(stdout)
            result = PackagesMatch(packages=packages)

        except (OSError, ValueError, SubprocessError, KeyError, TypeError) as error:
            result = PackagesMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                ),
            )

        return result


    def _match_pip_packages(
        self,
        container_id: str,
    ) -> PackagesMatch:
        args = [
            "python", "-m", "pip", "list",
            "--format=json",
        ]

        try:
            stdout = self._docker.exec(
                container_id,
                *args
            )

            packages = self._parse_pip_packages(stdout)
            result = PackagesMatch(packages=packages)

        except (OSError, ValueError, SubprocessError, KeyError, TypeError) as error:
            result = PackagesMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                ),
            )

        return result


    def _match_apk_packages(
        self,
        container_id: str,
    ) -> PackagesMatch:
        args = [
            "apk", "info",
            "-v",
        ]

        try:
            stdout = self._docker.exec(
                container_id,
                *args
            )

            packages = self._parse_apk_packages(stdout)
            result = PackagesMatch(packages=packages)

        except (OSError, ValueError, SubprocessError, KeyError, TypeError) as error:
            result = PackagesMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                ),
            )

        return result


    def _parse_container_environment(
        self,
        environment: Optional[List[str]],
    ) -> Dict[str, Optional[str]]:
        result: Dict[str, Optional[str]] = {}

        for item in environment or []:
            name, separator, value = item.partition("=")

            if not separator:
                continue

            result[name] = value

        return result

    def _parse_container_mounts(
        self,
        mounts: List[DockerContainerMount],
    ) -> List[DockerMatchMount]:
        results: List[DockerMatchMount] = []

        for mount in mounts:
            result = DockerMatchMount(
                type=mount.type,
                source=mount.source,
                target=mount.destination,
                read_only=not mount.writable,
            )

            results.append(result)

        return results

    def _parse_container_ports(
        self,
        network: DockerContainerNetworkSettings,
    ) -> List[DockerMatchPort]:
        results: List[DockerMatchPort] = []

        if not network.ports:
            return results

        for key, bindings in network.ports.items():
            target, protocol = key.split("/", 1)
            protocol = DockerPortProtocol(protocol)

            if not bindings:
                result = DockerMatchPort(
                    target=int(target),
                    protocol=protocol,
                )

                results.append(result)
                continue

            for binding in bindings:
                published = binding.host_port or None
                host_ip = binding.host_ip or None

                result = DockerMatchPort(
                    target=int(target),
                    published=published,
                    host_ip=host_ip,
                    protocol=protocol,
                )

                results.append(result)

        return results

    def _parse_docker_container(
        self,
        container: DockerComposeContainer,
    ) -> DockerComposeContainerMatch:
        inspect = self._docker.inspect(container.id)

        environment = self._parse_container_environment(inspect.config.environment)
        mounts = self._parse_container_mounts(inspect.mounts)
        ports = self._parse_container_ports(inspect.network)

        apt_result = self._match_apt_packages(container.id)
        pip_result = self._match_pip_packages(container.id)
        apk_result = self._match_apk_packages(container.id)

        result = DockerComposeContainerMatch(
            container=container,
            inspect=inspect,
            environment=environment,
            mounts=mounts,
            ports=ports,
            apt=apt_result,
            pip=pip_result,
            apk=apk_result,
        )

        return result

    def _parse_config(
        self,
        config: DockerComposeConfigMatch,
    ) -> DockerComposeContainersMatch:
        if config.path is None:
            raise ValueError("Missing Compose configuration path")

        containers = self._compose.ps(config.path)
        results: List[DockerComposeContainerMatch] = []

        for container in containers:
            try:
                result = self._parse_docker_container(container)

            except (OSError, ValueError, SubprocessError) as error:
                result = DockerComposeContainerMatch(
                    container=container,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        result = DockerComposeContainersMatch(
            path=config.path,
            containers=results,
        )

        return result

    def __call__(
        self,
        configs: List[DockerComposeConfigMatch],
    ) -> List[DockerComposeContainersMatch]:
        results: List[DockerComposeContainersMatch] = []

        for config in configs:
            if config.error is not None:
                continue

            try:
                result = self._parse_config(config)

            except (OSError, ValueError, SubprocessError) as error:
                result = DockerComposeContainersMatch(
                    path=config.path,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results


def get_docker_compose_containers_matcher(
    docker_binary: str = "docker",
) -> DockerComposeContainersMatcher:
    return DockerComposeContainersMatcher(docker_binary=docker_binary)
