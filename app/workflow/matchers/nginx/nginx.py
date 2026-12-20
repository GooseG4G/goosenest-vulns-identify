from pathlib import Path
from typing import List, Optional

import crossplane

from .models import NginxMatch
from .settings import NginxMatcherSettings

from ..models import MatchError
from .. import Matcher

from integrations.crossplane.enums import CrossplaneStatus
from integrations.crossplane.models import CrossplaneResult

__all__ = ["NginxMatcher", "get_nginx_matcher"]


class NginxMatcher(Matcher):
    def __init__(self, settings: NginxMatcherSettings) -> None:
        self._settings = settings

    @property
    def settings(self) -> NginxMatcherSettings:
        return self._settings

    def _parse_file(self, filepath: Path) -> NginxMatch:
        data = crossplane.parse(
            str(filepath),
            single=True,
            check_ctx=False,
            check_args=False,
        )

        crossplane_result = CrossplaneResult.model_validate(data)

        if crossplane_result.status != CrossplaneStatus.OK:
            errors = crossplane_result.errors 

            error_message = next(
                (error.message for error in errors),
                "Invalid Nginx syntax",
            )

            raise ValueError(error_message)

        if not crossplane_result.config:
            raise ValueError("Missing Nginx configuration")

        config, *_ = crossplane_result.config

        nginx_result = NginxMatch(
            path=filepath,
            nodes=config.parsed,
        )

        return nginx_result

    def __call__(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[NginxMatch]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        ignore = [*(ignore or []), *self._settings.ignore]
        results: List[NginxMatch] = []

        filepaths = self._walk_root(
            project_root,
            self._settings.match,
            ignore,
        )

        for filepath in sorted(filepaths):
            try:
                result = self._parse_file(filepath)

            except (OSError, UnicodeError, ValueError) as error:
                result = NginxMatch(
                    path=filepath,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results


def get_nginx_matcher(
    settings: Optional[NginxMatcherSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> NginxMatcher:
    settings = (
        settings if settings is not None
        else NginxMatcherSettings()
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
        settings = NginxMatcherSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    return NginxMatcher(settings=settings)
