import re

from pathlib import Path
from typing import List, Optional

from packaging.requirements import Requirement

from .models import (
    RequirementsMatch
)

from .settings import (
    RequirementsMatcherSettings,
)

from ..models import MatchError
from .. import Matcher
from ..packages.declarations.models import PackageDeclarationMatch

__all__ = ["RequirementsMatcher", "get_requirements_matcher"]


class RequirementsMatcher(Matcher):
    def __init__(
        self,
        settings: RequirementsMatcherSettings,
    ) -> None:
        self._settings = settings

    @property
    def settings(self) -> RequirementsMatcherSettings:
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

    def _parse_line(self, line: str, number: int) -> Optional[PackageDeclarationMatch]:
        reference = line
        line = line.strip()

        if not line:
            return None

        if line.startswith("#"):
            return None

        line, *_ = re.split(r"\s+#", line, maxsplit=1)

        package = PackageDeclarationMatch(line=number, reference=reference)
        requirement = Requirement(line.strip())

        package.name = requirement.name
        package.specifier = sorted(str(item) for item in requirement.specifier)

        if requirement.url is not None:
            raise ValueError("URL requirements are not supported")

        package.version = self._parse_version(requirement)
        package.pinned = (package.version is not None)

        return package

    def _parse_file(self, filepath: Path) -> RequirementsMatch:
        packages: List[PackageDeclarationMatch] = []

        lines = (
            filepath.read_text(encoding="utf-8-sig")
            .splitlines()
        )

        for number, line in enumerate(lines, start=1):
            try:
                package = self._parse_line(line, number)

            except ValueError as error:
                package = PackageDeclarationMatch(
                    line=number,
                    reference=line,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            if package is None:
                continue

            packages.append(package)

        result = RequirementsMatch(
            path=filepath,
            packages=packages
        )

        return result

    def __call__(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[RequirementsMatch]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        ignore = [*(ignore or []), *self._settings.ignore]
        results: List[RequirementsMatch] = []

        filepaths = self._walk_root(
            project_root,
            self._settings.match,
            ignore
        )

        for filepath in sorted(filepaths):
            try:
                result = self._parse_file(filepath)

            except (OSError, UnicodeError) as error:
                result = RequirementsMatch(
                    path=filepath,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results


def get_requirements_matcher(
    settings: Optional[RequirementsMatcherSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> RequirementsMatcher:
    settings = (
        settings if settings is not None
        else RequirementsMatcherSettings()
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
        settings = RequirementsMatcherSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    return RequirementsMatcher(settings=settings)
