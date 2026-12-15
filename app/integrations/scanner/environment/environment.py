from typing import List, Optional
from pathlib import Path

from dotenv.parser import parse_stream

from .models import (
    ScanError,
    EnvironmentScan,
    EnvironmentVariable,
)

from .settings import EnvironmentSettings, get_environment_settings
from ..scanner import Scanner

__all__ = ["EnvironmentScanner", "get_environment_scanner"]


class EnvironmentScanner(Scanner):
    def __init__(
        self,
        settings: EnvironmentSettings,
    ) -> None:
        self._settings = settings

    @property
    def settings(self) -> EnvironmentSettings:
        return self._settings

    def _parse_file(self, filepath: Path) -> EnvironmentScan:
        variables = []

        with filepath.open(encoding="utf-8-sig") as stream:
            for binding in parse_stream(stream):
                if binding.key is None and not binding.error:
                    continue

                leading = binding.original.string
                leading = leading[:len(leading) - len(leading.lstrip())]
                
                number = binding.original.line + leading.count("\n")

                variable = EnvironmentVariable(
                    key=binding.key,
                    value=binding.value,
                    line=number,
                )

                if binding.error:
                    variable.error = ScanError(
                        type="InvalidBinding",
                        message="Invalid env variable syntax",
                    )

                variables.append(variable)
                
        result = EnvironmentScan(
            path=filepath, 
            variables=variables
        )

        return result

    def exec(
        self, project_root: Path, *,
        ignore: Optional[List[str]] = None,
    ) -> List[EnvironmentScan]:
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
                result = EnvironmentScan(
                    path=filepath,
                    error=ScanError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results


def get_environment_scanner(
    settings: Optional[EnvironmentSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> EnvironmentScanner:
    settings = (
        settings if settings is not None
        else get_environment_settings()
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
        settings = EnvironmentSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    return EnvironmentScanner(settings=settings)
