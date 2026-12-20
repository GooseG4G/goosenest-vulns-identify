import subprocess

from pathlib import Path
from typing import List

from .models import DockerComposeConfig, DockerComposeContainer

__all__ = ["DockerCompose", "get_docker_compose"]


class DockerCompose:
    def __init__(self, binary: str = "docker") -> None:
        self._binary = binary

    def config(self, filepath: Path) -> DockerComposeConfig:
        command = [
            self._binary,
            "compose",
            "--project-directory", str(filepath.parent),
            "-f", str(filepath),
            "config",
            "--format", "json",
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
                f"Docker Compose config failed: "
                f"{process.stderr.strip()}"
            )

            raise ValueError(error_message)

        config = (
            DockerComposeConfig
            .model_validate_json(process.stdout)
        )

        return config

    def ps(self, filepath: Path) -> List[DockerComposeContainer]:
        command = [
            self._binary,
            "compose",
            "--project-directory", str(filepath.parent),
            "-f", str(filepath),
            "ps",
            "--format", "json",
            "--no-trunc",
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
                f"Docker Compose ps failed: "
                f"{process.stderr.strip()}"
            )

            raise ValueError(error_message)

        containers: List[DockerComposeContainer] = []

        for line in process.stdout.splitlines():
            if not line.strip():
                continue

            container = (
                DockerComposeContainer
                .model_validate_json(line)
            )

            containers.append(container)

        return containers


def get_docker_compose(binary: str = "docker") -> DockerCompose:
    return DockerCompose(binary=binary)
