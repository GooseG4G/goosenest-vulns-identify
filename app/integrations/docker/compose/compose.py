import subprocess

from pathlib import Path
from typing import List

from .models import DockerComposeConfig, DockerComposeContainer

__all__ = [
    "DockerCompose",
    "get_docker_compose",
]


class DockerCompose:
    def __init__(self, binary: str = "docker") -> None:
        self._binary = binary

    def _execute(self, filepath: Path, *args: str) -> str:
        command = [
            self._binary,
            "compose",
            "--project-directory", str(filepath.parent),
            "-f", str(filepath),
            *args,
        ]

        process = subprocess.run(
            command,
            cwd=filepath.parent,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

        if process.returncode != 0:
            error_message = (
                f"Docker Compose command failed: "
                f"{process.stderr.strip()}"
            )

            raise ValueError(error_message)

        return process.stdout

    def config(self, filepath: Path) -> DockerComposeConfig:
        stdout = self._execute(
            filepath,
            "config",
            "--format", "json",
        )

        result = (
            DockerComposeConfig
            .model_validate_json(stdout)
        )

        return result

    def ps(self, filepath: Path) -> List[DockerComposeContainer]:
        stdout = self._execute(
            filepath,
            "ps",
            "--format", "json",
            "--no-trunc",
        )

        results: List[DockerComposeContainer] = []

        for line in stdout.splitlines():
            if not line.strip():
                continue

            result = (
                DockerComposeContainer
                .model_validate_json(line)
            )

            results.append(result)

        return results


def get_docker_compose(binary: str = "docker") -> DockerCompose:
    return DockerCompose(binary=binary)
