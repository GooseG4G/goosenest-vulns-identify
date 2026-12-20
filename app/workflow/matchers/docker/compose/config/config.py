from subprocess import SubprocessError

from pathlib import Path
from typing import List, Optional
from pydantic import ValidationError

from .. import DockerComposeMatcher

from .models import (
    DockerComposeConfigMatch,
)

from .settings import DockerComposeConfigMatcherSettings
from ....models import MatchError


__all__ = ["DockerComposeConfigMatcher", "get_docker_compose_config_matcher"]


class DockerComposeConfigMatcher(DockerComposeMatcher):
    def __init__(
        self,
        docker_binary: str,
        settings: DockerComposeConfigMatcherSettings,
    ) -> None:
        super().__init__(docker_binary)
        self._settings = settings

    @property
    def settings(self) -> DockerComposeConfigMatcherSettings:
        return self._settings

    def _parse_file(self, filepath: Path) -> DockerComposeConfigMatch:
        compose_config = self._compose.config(filepath)

        result = DockerComposeConfigMatch.model_validate({
            **compose_config.model_dump(),
            "path": filepath,
        })

        return result

    def __call__(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[DockerComposeConfigMatch]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        results: List[DockerComposeConfigMatch] = []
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

                result = DockerComposeConfigMatch(
                    path=filepath,
                    error=MatchError(
                        type=type(error).__name__,
                        message=error_message,
                    ),
                )

            results.append(result)

        return results


def get_docker_compose_config_matcher(
    docker_binary: str = "docker",
    settings: Optional[DockerComposeConfigMatcherSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> DockerComposeConfigMatcher:
    settings = (
        settings if settings is not None
        else DockerComposeConfigMatcherSettings()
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
        settings = DockerComposeConfigMatcherSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    compose = DockerComposeConfigMatcher(
        docker_binary=docker_binary,
        settings=settings,
    )

    return compose
