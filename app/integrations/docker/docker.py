import subprocess

from typing import List

from .models import DockerContainer, DockerContainerInspect

__all__ = [
    "Docker",
    "get_docker",
]


class Docker:
    def __init__(self, binary: str = "docker") -> None:
        self._binary = binary

    @property
    def binary(self) -> str:
        return self._binary

    def _execute(self, *args: str) -> str:
        command = [
            self._binary,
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

    def ps(self) -> List[DockerContainer]:
        stdout = self._execute(
            "ps",
            "--format", "json",
            "--no-trunc",
        )

        results: List[DockerContainer] = []

        for line in stdout.splitlines():
            if not line.strip():
                continue

            result = (
                DockerContainer
                .model_validate_json(line)
            )

            results.append(result)

        return results

    def inspect(self, container_id: str) -> DockerContainerInspect:
        stdout = self._execute(
            "inspect",
            "--format", "{{json .}}",
            container_id,
        )

        result = (
            DockerContainerInspect
            .model_validate_json(stdout)
        )

        return result

    def exec(self, container_id: str, *args: str) -> str:
        stdout = self._execute(
            "exec",
            container_id,
            *args,
        )

        return stdout

    def run(self, image: str, *args: str) -> str:
        stdout = self._execute(
            "run",
            "--rm",
            "--network=none",
            image,
            *args,
        )

        return stdout


def get_docker(binary: str = "docker") -> Docker:
    return Docker(binary=binary)
