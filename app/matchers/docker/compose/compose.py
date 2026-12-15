import subprocess
from subprocess import SubprocessError

from pathlib import Path
from typing import List, Optional
from pydantic import ValidationError

from ... import Matcher

from .models import (
    DockerComposeConfig,
    DockerComposeMatch,
)

from .settings import DockerComposeSettings
from ..models import MatchError

__all__ = ["DockerComposeMatcher", "get_docker_compose_matcher"]


class DockerComposeMatcher(Matcher):
    def __init__(
        self,
        docker_binary: str,
        settings: DockerComposeSettings,
    ) -> None:
        self._docker_binary = docker_binary
        self._settings = settings

    @property
    def settings(self) -> DockerComposeSettings:
        return self._settings

    def _parse_file(self, filepath: Path) -> DockerComposeMatch:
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

        result =  DockerComposeMatch(
            path=filepath,
            config=config,
        )

        return result

    def exec(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[DockerComposeMatch]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        results: List[DockerComposeMatch] = []
        ignore = [*(ignore or []), *self._settings.ignore]

        for filepath in sorted(self._walk_root(project_root, self._settings.match, ignore)):
            try:
                result = self._parse_file(filepath)

            except (OSError, ValueError, SubprocessError) as error:
                error_message = str(error)

                if isinstance(error, ValidationError):
                    error_message = error.json(
                        include_input=False,
                        include_url=False,
                    )

                result = DockerComposeMatch(
                    path=filepath,
                    error=MatchError(
                        type=type(error).__name__,
                        message=error_message,
                    ),
                )

            results.append(result)

        return results


def get_docker_compose_matcher(
    docker_binary: str = "docker",
    settings: Optional[DockerComposeSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> DockerComposeMatcher:
    settings = (
        settings if settings is not None
        else DockerComposeSettings()
    )

    overrides = {
        "match": match,
        "ignore": ignore,
    }

    overrides = {
        key: value for key, value in overrides.items()
        if value is not None
    }

    if overrides:
        settings = DockerComposeSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    compose = DockerComposeMatcher(
        docker_binary=docker_binary,
        settings=settings,
    )

    return compose
