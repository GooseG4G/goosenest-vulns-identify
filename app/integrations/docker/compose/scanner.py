import subprocess
from subprocess import SubprocessError

from typing import List
from pathlib import Path
from pydantic import ValidationError

from .models import (
    DockerComposeConfig,
    DockerComposeResult,
)

from .settings import DockerComposeSettings
from ..models import DockerError

__all__ = ["DockerComposeScanner"]


class DockerComposeScanner:
    def __init__(
        self,
        settings: DockerComposeSettings,
        *,
        docker_binary: str = "docker",
    ) -> None:
        self._settings = settings
        self._docker_binary = docker_binary

    @property
    def settings(self) -> DockerComposeSettings:
        return self._settings

    def _find_files(self, project_root: Path) -> List[Path]:
        filepaths: List[Path] = []
        path_patterns = self._settings.path_patterns

        for filepath in project_root.rglob("*"):
            if not filepath.is_file():
                continue

            relative_path = (
                filepath.relative_to(project_root)
                .as_posix()
            )

            pattern_matches = any(
                pattern.search(relative_path)
                for pattern in path_patterns
            )

            if pattern_matches:
                filepaths.append(filepath)

        return sorted(filepaths)

    def _parse_file(self, filepath: Path) -> DockerComposeResult:
        command = [
            self._docker_binary,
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

        result =  DockerComposeResult(
            file=filepath,
            config=config,
        )

        return result

    def exec(self, project_root: Path) -> List[DockerComposeResult]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        results: List[DockerComposeResult] = []

        for filepath in self._find_files(project_root):
            try:
                result = self._parse_file(filepath)

            except (OSError, ValueError, SubprocessError) as error:
                error_message = str(error)

                if isinstance(error, ValidationError):
                    error_message = error.json(
                        include_input=False,
                        include_url=False,
                    )

                result = DockerComposeResult(
                    file=filepath,
                    error=DockerError(
                        type=type(error).__name__,
                        message=error_message,
                    ),
                )

            results.append(result)

        return results
