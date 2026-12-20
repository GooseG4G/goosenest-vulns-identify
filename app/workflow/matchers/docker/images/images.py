import json

from subprocess import SubprocessError

from typing import List

from .models import DockerImageMatch
from ..models import DockerMatchImage

from ...models import MatchError
from ...packages.models import PackagesMatch
from ...packages.packages import PackageMatcher

from integrations.docker import get_docker


__all__ = [
    "DockerImagesMatcher",
    "get_docker_images_matcher",
]


class DockerImagesMatcher(PackageMatcher):
    def __init__(self, docker_binary: str) -> None:
        self._docker = get_docker(binary=docker_binary)

    def _match_apt_packages(self, image: DockerMatchImage) -> PackagesMatch:
        args = [
            "dpkg-query", "-W",
            "-f=${binary:Package}\t${Version}\n",
        ]

        try:
            stdout = self._docker.run(
                image.reference,
                *args
            )

            packages = self._parse_apt_packages(stdout)
            result = PackagesMatch(packages=packages)

        except (OSError, ValueError, SubprocessError) as error:
            result = PackagesMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                )
            )

        return result


    def _match_pip_packages(self, image: DockerMatchImage) -> PackagesMatch:
        args = [
            "python", "-m", "pip", "list",
            "--format=json",
        ]

        try:
            stdout = self._docker.run(
                image.reference,
                *args
            )

            packages = self._parse_pip_packages(stdout)
            result = PackagesMatch(packages=packages)

        except (OSError, ValueError, SubprocessError, json.JSONDecodeError) as error:
            result = PackagesMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                )
            )

        return result


    def _match_apk_packages(self, image: DockerMatchImage) -> PackagesMatch:
        args = [
            "apk", "info",
            "-v",
        ]

        try:
            stdout = self._docker.run(
                image.reference,
                *args
            )

            packages = self._parse_apk_packages(stdout)
            result = PackagesMatch(packages=packages)

        except (OSError, ValueError, SubprocessError) as error:
            result = PackagesMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                )
            )

        return result

    def _match_docker_image(self, image: DockerMatchImage) -> DockerImageMatch:
        apt_result = self._match_apt_packages(image)
        pip_result = self._match_pip_packages(image)
        apk_result = self._match_apk_packages(image)

        result = DockerImageMatch(
            image=image,
            apt=apt_result,
            pip=pip_result,
            apk=apk_result,
        )

        return result

    def __call__(
        self,
        images: List[DockerMatchImage],
    ) -> List[DockerImageMatch]:
        results: List[DockerImageMatch] = []

        for image in images:
            try:
                result = self._match_docker_image(image)

            except (OSError, ValueError, SubprocessError) as error:
                result = DockerImageMatch(
                    image=image,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results


def get_docker_images_matcher(docker_binary: str = "docker") -> DockerImagesMatcher:
    return DockerImagesMatcher(docker_binary=docker_binary)
