from pathlib import Path
from typing import List, Optional

from dotenv.parser import parse_stream

from .models import (
    MatchError,
    EnvironmentMatch,
    EnvironmentVariableMatch,
)

from .settings import EnvironmentMatcherSettings
from .. import Matcher

__all__ = [
    "EnvironmentMatcher",
    "get_environment_matcher",
]


class EnvironmentMatcher(Matcher):
    def __init__(
        self,
        settings: EnvironmentMatcherSettings,
    ) -> None:
        self._settings = settings

    @property
    def settings(self) -> EnvironmentMatcherSettings:
        return self._settings

    def _parse_file(self, filepath: Path) -> EnvironmentMatch:
        variables = []

        with filepath.open(encoding="utf-8-sig") as stream:
            for binding in parse_stream(stream):
                if binding.key is None and not binding.error:
                    continue

                leading = binding.original.string
                leading = leading[:len(leading) - len(leading.lstrip())]
                
                number = binding.original.line + leading.count("\n")

                variable = EnvironmentVariableMatch(
                    key=binding.key,
                    value=binding.value,
                    line=number,
                )

                if binding.error:
                    variable.error = MatchError(
                        type="InvalidBinding",
                        message="Invalid env variable syntax",
                    )

                variables.append(variable)
                
        result = EnvironmentMatch(
            path=filepath, 
            variables=variables
        )

        return result

    def __call__(
        self, project_root: Path, *,
        ignore: Optional[List[str]] = None,
    ) -> List[EnvironmentMatch]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        ignore = [*(ignore or []), *self._settings.ignore]
        results = []

        for filepath in sorted(self._walk_root(project_root, self._settings.match, ignore)):
            try:
                result = self._parse_file(filepath)

            except (OSError, UnicodeError) as error:
                result = EnvironmentMatch(
                    path=filepath,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results


def get_environment_matcher(
    settings: Optional[EnvironmentMatcherSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> EnvironmentMatcher:
    settings = (
        settings if settings is not None
        else EnvironmentMatcherSettings()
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
        settings = EnvironmentMatcherSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    return EnvironmentMatcher(settings=settings)
