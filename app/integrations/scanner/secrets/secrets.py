from pathlib import Path
from typing import List, Optional

from detect_secrets import SecretsCollection
from detect_secrets.settings import default_settings

from .enums import SecretType
from .models import SecretMatch, SecretScan
from .settings import SecretsSettings, get_secrets_settings

from ..models import ScanError
from ..scanner import Scanner

__all__ = [
    "SecretScanner",
    "get_secret_scanner",
]


class SecretScanner(Scanner):
    def __init__(self, settings: SecretsSettings) -> None:
        self._settings = settings

    @property
    def settings(self) -> SecretsSettings:
        return self._settings

    def _parse_secrets(self, filepath: Path) -> Optional[SecretScan]:
        matches: List[SecretMatch] = []

        with filepath.open("rb"):
            pass

        collection = SecretsCollection()

        with default_settings():
            collection.scan_file(str(filepath))

        if not collection:
            return None

        for _, secret in collection:
            secret_type = None

            if secret.type in SecretType:
                secret_type = SecretType(secret.type)

            match = SecretMatch(
                line=secret.line_number,
                type=secret_type,
            )

            matches.append(match)

        with filepath.open(encoding="utf-8", errors="replace") as stream:
            for number, line in enumerate(stream, start=1):
                for match in matches:
                    if match.line != number:
                        continue

                    match.reference = line.rstrip("\r\n")

        result = SecretScan(
            path=filepath,
            matches=matches,
        )

        return result

    def exec(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[SecretScan]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        ignore = [*(ignore or []), *self._settings.ignore]
        results: List[SecretScan] = []

        filepaths = self._walk_root(
            project_root,
            self._settings.match,
            ignore,
        )

        for filepath in sorted(filepaths):
            try:
                result = self._parse_secrets(filepath)

            except (OSError, UnicodeError) as error:
                result = SecretScan(
                    path=filepath,
                    error=ScanError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            if result is None:
                continue

            results.append(result)

        return results


def get_secret_scanner(
    settings: Optional[SecretsSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> SecretScanner:
    settings = (
        settings if settings is not None
        else get_secrets_settings()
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
        settings = SecretsSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    return SecretScanner(settings=settings)
