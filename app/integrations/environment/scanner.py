from typing import List
from pathlib import Path

from dotenv.parser import parse_stream

from .models import (
    EnvironmentError,
    EnvironmentResult,
    EnvironmentVariable,
)

from .settings import EnvironmentSettings

__all__ = ["EnvironmentScanner"]


class EnvironmentScanner:
    def __init__(
        self,
        settings: EnvironmentSettings,
    ) -> None:
        self._settings = settings

    @property
    def settings(self) -> EnvironmentSettings:
        return self._settings

    def _find_files(self, project_root: Path) -> List[Path]:
        project_root = project_root.resolve()
        path_patterns = self._settings.path_patterns

        filepaths = []

        for filepath in project_root.rglob("*"):
            if not filepath.is_file():
                continue

            relative_path = (
                filepath.relative_to(project_root)
                .as_posix()
            )

            pattern_matches = any(
                path_pattern.search(relative_path)
                for path_pattern in path_patterns
            )

            if pattern_matches:
                filepaths.append(filepath)

        return sorted(filepaths)

    def _parse_file(self, filepath: Path) -> EnvironmentResult:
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
                    variable.error = EnvironmentError(
                        type="InvalidBinding",
                        message="Invalid env variable syntax",
                    )

                variables.append(variable)
                
        result = EnvironmentResult(
            file=filepath, 
            variables=variables
        )

        return result

    def exec(self, project_root: Path) -> List[EnvironmentResult]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        results = []

        for filepath in self._find_files(project_root):
            try:
                result = self._parse_file(filepath)

            except (OSError, UnicodeError) as error:
                result = EnvironmentResult(
                    file=filepath,
                    error=EnvironmentError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results
