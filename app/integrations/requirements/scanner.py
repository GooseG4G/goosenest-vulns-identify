import re

from pathlib import Path
from typing import List, Optional
from packaging.requirements import Requirement

from .models import (
    RequirementError,
    RequirementPackage,
    RequirementResult
)

from .settings import RequirementsSettings

__all__ = ["RequirementsScanner"]


class RequirementsScanner:
    def __init__(
        self,
        settings: RequirementsSettings,
    ) -> None:
        self._settings = settings

    @property
    def settings(self) -> RequirementsSettings:
        return self._settings

    def _find_files(self, project_root: Path) -> List[Path]:
        project_root = project_root.resolve()
        path_patterns = self._settings.path_patterns

        file_paths: List[Path] = []

        for file_path in project_root.rglob("*"):
            if not file_path.is_file():
                continue

            relative_path = (
                file_path.relative_to(project_root)
                .as_posix()
            )

            pattern_matches = any(
                path_pattern.search(relative_path)
                for path_pattern in path_patterns
            )

            if pattern_matches:
                file_paths.append(file_path)

        return sorted(file_paths)

    def _parse_version(self, requirement: Requirement) -> Optional[str]:
        for item in requirement.specifier:
            exact_match = (
                item.operator == "===" or (
                    item.operator == "=="
                    and "*" not in item.version
                )
            )

            if not exact_match:
                continue

            matches = requirement.specifier.contains(
                item.version,
                prereleases=True,
            )

            if not matches:
                raise ValueError("conflicting version specifier")

            return item.version

        return None

    def _parse_line(self, line: str, number: int) -> Optional[RequirementPackage]:
        line = line.strip()

        if not line or line.startswith("#"):
            return None

        line = re.split(r"\s+#", line, maxsplit=1)[0].strip()
        package = RequirementPackage(line=number)

        requirement = Requirement(line)

        package.name = requirement.name
        package.specifier = sorted(str(item) for item in requirement.specifier)

        if requirement.url is not None:
            raise ValueError("URL requirements are not supported")

        package.version = self._parse_version(requirement)
        package.pinned = (package.version is not None)

        return package

    def _parse_file(self, filepath: Path) -> RequirementResult:
        packages: List[RequirementPackage] = []

        lines = (
            filepath.read_text(encoding="utf-8-sig")
            .splitlines()
        )

        for number, line in enumerate(lines, start=1):
            try:
                package = self._parse_line(line, number)

            except ValueError as error:
                package = RequirementPackage(
                    line=number,
                    error=RequirementError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            if package is None:
                continue

            packages.append(package)

        result = RequirementResult(
            file=filepath,
            packages=packages
        )

        return result

    def exec(self, project_root: Path) -> List[RequirementResult]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        results: List[RequirementResult] = []

        for filepath in self._find_files(project_root):
            try:
                result = self._parse_file(filepath)

            except (OSError, UnicodeError) as error:
                result = RequirementResult(
                    file=filepath,
                    error=RequirementError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results
