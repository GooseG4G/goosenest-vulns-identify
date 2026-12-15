import re

from pathlib import Path
from typing import List, Optional

from packaging.requirements import Requirement

from .models import (
    RequirementsScan
)

from .settings import (
    RequirementsSettings,
    get_requirements_settings,
)

from ..models import ScanError
from ..scanner import Scanner
from ..packages.declarations.models import PackageDeclarationScan

__all__ = ["RequirementsScanner", "get_requirements_scanner"]


class RequirementsScanner(Scanner):
    def __init__(
        self,
        settings: RequirementsSettings,
    ) -> None:
        self._settings = settings

    @property
    def settings(self) -> RequirementsSettings:
        return self._settings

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

    def _parse_line(self, line: str, number: int) -> Optional[PackageDeclarationScan]:
        reference = line
        line = line.strip()

        if not line:
            return None

        if line.startswith("#"):
            return None

        line, *_ = re.split(r"\s+#", line, maxsplit=1)

        package = PackageDeclarationScan(line=number, reference=reference)
        requirement = Requirement(line.strip())

        package.name = requirement.name
        package.specifier = sorted(str(item) for item in requirement.specifier)

        if requirement.url is not None:
            raise ValueError("URL requirements are not supported")

        package.version = self._parse_version(requirement)
        package.pinned = (package.version is not None)

        return package

    def _parse_file(self, filepath: Path) -> RequirementsScan:
        packages: List[PackageDeclarationScan] = []

        lines = (
            filepath.read_text(encoding="utf-8-sig")
            .splitlines()
        )

        for number, line in enumerate(lines, start=1):
            try:
                package = self._parse_line(line, number)

            except ValueError as error:
                package = PackageDeclarationScan(
                    line=number,
                    reference=line,
                    error=ScanError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            if package is None:
                continue

            packages.append(package)

        result = RequirementsScan(
            path=filepath,
            packages=packages
        )

        return result

    def exec(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[RequirementsScan]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        ignore = [*(ignore or []), *self._settings.ignore]
        results: List[RequirementsScan] = []

        filepaths = self._walk_root(
            project_root,
            self._settings.match,
            ignore
        )

        for filepath in sorted(filepaths):
            try:
                result = self._parse_file(filepath)

            except (OSError, UnicodeError) as error:
                result = RequirementsScan(
                    path=filepath,
                    error=ScanError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results


def get_requirements_scanner(
    settings: Optional[RequirementsSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> RequirementsScanner:
    settings = (
        settings if settings is not None
        else get_requirements_settings()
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
        settings = RequirementsSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    return RequirementsScanner(settings=settings)
