from pathlib import Path
from typing import List, Optional

from .models import SecretFileScan
from .settings import SecretFileSettings, get_secret_file_settings

from ...scanner import Scanner

__all__ = ["SecretFileScanner", "get_secret_file_scanner"]


class SecretFileScanner(Scanner):
    def __init__(self, settings: SecretFileSettings) -> None:
        self._settings = settings

    @property
    def settings(self) -> SecretFileSettings:
        return self._settings

    def exec(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[SecretFileScan]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        ignore = [*(ignore or []), *self._settings.ignore]
        results: List[SecretFileScan] = []

        filepaths = self._walk_root(
            project_root,
            self._settings.match,
            ignore,
        )

        for filepath in sorted(filepaths):
            result = SecretFileScan(
                path=filepath,
            )

            results.append(result)

        return results


def get_secret_file_scanner(
    settings: Optional[SecretFileSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> SecretFileScanner:
    settings = (
        settings if settings is not None
        else get_secret_file_settings()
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
        settings = SecretFileSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    return SecretFileScanner(settings=settings)
