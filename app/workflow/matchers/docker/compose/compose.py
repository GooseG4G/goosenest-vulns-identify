from subprocess import SubprocessError

from pathlib import Path
from typing import List, Optional
from pydantic import ValidationError

from ... import Matcher

from .models import (
    DockerComposeConfig,
    DockerComposeMatch,
)

from .settings import DockerComposeMatcherSettings
from ..models import MatchError

from integrations.docker.compose import get_docker_compose

__all__ = ["DockerComposeMatcher", "get_docker_compose_matcher"]


class DockerComposeMatcher(Matcher):
    def __init__(
        self,
        docker_binary: str,
        settings: DockerComposeMatcherSettings,
    ) -> None:
        self._docker_compose = get_docker_compose(binary=docker_binary)
        self._settings = settings

    @property
    def settings(self) -> DockerComposeMatcherSettings:
        return self._settings

    def _parse_file(self, filepath: Path) -> DockerComposeMatch:
        compose_config = self._docker_compose.config(filepath)

        config = (
            DockerComposeConfig
            .model_validate(compose_config.model_dump())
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
    settings: Optional[DockerComposeMatcherSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> DockerComposeMatcher:
    settings = (
        settings if settings is not None
        else DockerComposeMatcherSettings()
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
        settings = DockerComposeMatcherSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    compose = DockerComposeMatcher(
        docker_binary=docker_binary,
        settings=settings,
    )

    return compose
