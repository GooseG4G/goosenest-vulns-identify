from pathlib import Path
from typing import List, Optional

from .models import SecretFileMatch
from .settings import SecretFileMatcherSettings

from ... import Matcher

__all__ = [
    "SecretFileMatcher",
    "get_secret_file_matcher",
]

class SecretFileMatcher(Matcher):
    def __init__(self, settings: SecretFileMatcherSettings) -> None:
        self._settings = settings

    @property
    def settings(self) -> SecretFileMatcherSettings:
        return self._settings

    def __call__(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[SecretFileMatch]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        ignore = [*(ignore or []), *self._settings.ignore]
        results: List[SecretFileMatch] = []

        filepaths = self._walk_root(
            project_root,
            self._settings.match,
            ignore,
        )

        for filepath in sorted(filepaths):
            result = SecretFileMatch(
                path=filepath,
            )

            results.append(result)

        return results


def get_secret_file_matcher(
    settings: Optional[SecretFileMatcherSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> SecretFileMatcher:
    settings = (
        settings if settings is not None
        else SecretFileMatcherSettings()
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
        settings = SecretFileMatcherSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    return SecretFileMatcher(settings=settings)
