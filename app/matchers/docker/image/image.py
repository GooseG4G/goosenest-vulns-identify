import json

import subprocess
from subprocess import SubprocessError

from typing import List, Union

from .models import DockerImageMatch
from ..models import DockerImage

from ...models import MatchError
from ...packages.models import PackageMatch, PackagesMatch


__all__ = [
    "DockerImageMatcher",
    "get_docker_image_matcher",
]


class DockerImageMatcher:
    def __init__(self, docker_binary: str) -> None:
        self._docker_binary = docker_binary

    def _run_docker_command(
        self,
        image: DockerImage,
        *args: str,
    ) -> str:
        command = [
            self._docker_binary,
            "run",
            "--rm",
            "--network=none",
            image.reference,
            *args,
        ]

        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

        if process.returncode != 0:
            error_message = (
                f"Docker command failed: "
                f"{process.stderr.strip()}"
            )

            raise ValueError(error_message)

        return process.stdout

    def _parse_apt_packages(self, output: str) -> List[PackageMatch]:
        packages: List[PackageMatch] = []

        for line in output.splitlines():
            fields = line.split("\t")

            if len(fields) != 2:
                error_message = (
                    "Invalid dpkg-query output line: "
                    f"{line}"
                )

                raise ValueError(error_message)

            name, version = fields

            package = PackageMatch(
                name=name,
                version=version,
            )

            packages.append(package)

        return packages

    def _match_apt_packages(self, image: DockerImage) -> PackagesMatch:
        args = [
            "dpkg-query",
            "-W",
            "-f=${binary:Package}\t${Version}\n",
        ]

        try:
            output = self._run_docker_command(
                image,
                *args,
            )

            packages = self._parse_apt_packages(output)
            result = PackagesMatch(packages=packages)

        except (OSError, ValueError, SubprocessError) as error:
            result = PackagesMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                )
            )

        return result

    def _parse_pip_packages(self, output: str) -> List[PackageMatch]:
        packages: List[PackageMatch] = []

        for item in json.loads(output):
            package = PackageMatch(
                name=item["name"],
                version=item["version"],
            )

            packages.append(package)

        return packages

    def _match_pip_packages(self, image: DockerImage) -> PackagesMatch:
        args = ["python", "-m", "pip", "list", "--format=json"]

        try:
            output = self._run_docker_command(
                image,
                *args
            )

            packages = self._parse_pip_packages(output)

            result = PackagesMatch(packages=packages)

        except (OSError, ValueError, SubprocessError, json.JSONDecodeError) as error:
            result = PackagesMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                )
            )

        return result

    def _parse_apk_packages(self, output: str) -> List[PackageMatch]:
        packages: List[PackageMatch] = []

        for line in output.splitlines():
            name, separator, version = line.rpartition("-")

            if not separator or not name or not version:
                continue

            package = PackageMatch(name=name, version=version)
            packages.append(package)

        return packages

    def _match_apk_packages(self, image: DockerImage) -> PackagesMatch:
        args = ["apk", "info", "-v"]

        try:
            output = self._run_docker_command(
                image,
                *args
            )

            packages = self._parse_apk_packages(output)
            result = PackagesMatch(packages=packages)

        except (OSError, ValueError, SubprocessError) as error:
            result = PackagesMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                )
            )

        return result

    def _match_docker_image(self, image: DockerImage) -> DockerImageMatch:
        if image.error is not None:
            raise ValueError(image.error.message)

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

    def exec(
        self,
        images: List[Union[str, DockerImage]],
    ) -> List[DockerImageMatch]:
        results: List[DockerImageMatch] = []

        for value in images:
            image = (
                value if isinstance(value, DockerImage)
                else DockerImage.model_validate(value)
            )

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


def get_docker_image_matcher(docker_binary: str = "docker") -> DockerImageMatcher:
    return DockerImageMatcher(docker_binary=docker_binary)
