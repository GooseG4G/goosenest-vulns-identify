import json
import subprocess
from subprocess import SubprocessError

from typing import List, Union

from .models import (
    DockerImageAptPackage,
    DockerImageAptResult,
    DockerImageApkPackage,
    DockerImageApkResult,
    DockerImagePipPackage,
    DockerImagePipResult,
    DockerImageResult,
)

from ..models import DockerError, DockerImage

__all__ = ["DockerImageScanner"]


class DockerImageScanner:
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

    def _parse_apt_packages(self, output: str) -> List[DockerImageAptPackage]:
        packages: List[DockerImageAptPackage] = []

        for line in output.splitlines():
            fields = line.split("\t")

            if len(fields) != 3:
                error_message = (
                    "Invalid dpkg-query output line: "
                    f"{line}"
                )

                raise ValueError(error_message)

            name, version, architecture = fields

            package = DockerImageAptPackage(
                name=name,
                version=version,
                architecture=architecture,
            )

            packages.append(package)

        return packages

    def _scan_apt_packages(self, image: DockerImage) -> DockerImageAptResult:
        args = [
            "dpkg-query",
            "-W",
            "-f=${binary:Package}\t${Version}\t${Architecture}\n",
        ]

        try:
            output = self._run_docker_command(
                image,
                *args,
            )

            packages = self._parse_apt_packages(output)
            result = DockerImageAptResult(packages=packages)

        except (OSError, ValueError, SubprocessError) as error:
            result = DockerImageAptResult(
                error=DockerError(
                    type=type(error).__name__,
                    message=str(error),
                )
            )

        return result

    def _parse_pip_packages(self, output: str) -> List[DockerImagePipPackage]:
        packages: List[DockerImagePipPackage] = []

        for item in json.loads(output):
            package = DockerImagePipPackage(
                name=item["name"],
                version=item["version"],
            )

            packages.append(package)

        return packages

    def _scan_pip_packages(self, image: DockerImage) -> DockerImagePipResult:
        args = ["python", "-m", "pip", "list", "--format=json"]

        try:
            output = self._run_docker_command(
                image,
                *args
            )
            
            packages = self._parse_pip_packages(output)
            
            result = DockerImagePipResult(packages=packages)

        except (OSError, ValueError, SubprocessError, json.JSONDecodeError) as error:
            result = DockerImagePipResult(
                error=DockerError(
                    type=type(error).__name__,
                    message=str(error),
                )
            )

        return result

    def _parse_apk_packages(self, output: str) -> List[DockerImageApkPackage]:
        packages: List[DockerImageApkPackage] = []

        for line in output.splitlines():
            name, separator, version = line.rpartition("-")

            if not separator or not name or not version:
                continue

            package = DockerImageApkPackage(name=name, version=version)
            packages.append(package)

        return packages

    def _scan_apk_packages(self, image: DockerImage) -> DockerImageApkResult:
        args = ["apk", "info", "-v"]

        try:
            output = self._run_docker_command(
                image, 
                *args
            )

            packages = self._parse_apk_packages(output)
            result = DockerImageApkResult(packages=packages)

        except (OSError, ValueError, SubprocessError) as error:
            result = DockerImageApkResult(
                error=DockerError(
                    type=type(error).__name__,
                    message=str(error),
                )
            )

        return result

    def _scan_docker_image(self, image: DockerImage) -> DockerImageResult:
        if image.error is not None:
            raise ValueError(image.error.message)

        apt_result = self._scan_apt_packages(image)
        pip_result = self._scan_pip_packages(image)
        apk_result = self._scan_apk_packages(image)

        result = DockerImageResult(
            image=image,
            apt=apt_result,
            pip=pip_result,
            apk=apk_result,
        )

        return result

    def exec(
        self,
        images: List[Union[str, DockerImage]],
    ) -> List[DockerImageResult]:
        results: List[DockerImageResult] = []

        for value in images:
            image = (
                value if isinstance(value, DockerImage)
                else DockerImage.model_validate(value)
            )

            try:
                result = self._scan_docker_image(image)

            except (OSError, ValueError, SubprocessError) as error:
                result = DockerImageResult(
                    image=image,
                    error=DockerError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results
