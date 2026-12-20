from pathlib import Path
from typing import List, Optional

from detect_secrets import SecretsCollection
from detect_secrets.settings import default_settings

from .enums import SecretContentType
from .models import SecretMatchContent, SecretsContentMatch
from .settings import SecretContentMatcherSettings

from ...models import MatchError
from ... import Matcher

__all__ = [
    "SecretContentMatcher",
    "get_secret_content_matcher",
]


class SecretContentMatcher(Matcher):
    def __init__(self, settings: SecretContentMatcherSettings) -> None:
        self._settings = settings

    @property
    def settings(self) -> SecretContentMatcherSettings:
        return self._settings

    def _parse_secrets(self, filepath: Path) -> Optional[SecretsContentMatch]:
        matches: List[SecretMatchContent] = []

        with filepath.open("rb"):
            pass

        collection = SecretsCollection()

        with default_settings():
            collection.scan_file(str(filepath))

        if not collection:
            return None

        for _, secret in collection:
            secret_type = None

            if secret.type in SecretContentType:
                secret_type = SecretContentType(secret.type)

            match = SecretMatchContent(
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

        result = SecretsContentMatch(
            path=filepath,
            matches=matches,
        )

        return result

    def __call__(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[SecretsContentMatch]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        ignore = [*(ignore or []), *self._settings.ignore]
        results: List[SecretsContentMatch] = []

        filepaths = self._walk_root(
            project_root,
            self._settings.match,
            ignore,
        )

        for filepath in sorted(filepaths):
            try:
                result = self._parse_secrets(filepath)

            except (OSError, UnicodeError) as error:
                result = SecretsContentMatch(
                    path=filepath,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            if result is None:
                continue

            results.append(result)

        return results


def get_secret_content_matcher(
    settings: Optional[SecretContentMatcherSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> SecretContentMatcher:
    settings = (
        settings if settings is not None
        else SecretContentMatcherSettings()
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
        settings = SecretContentMatcherSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    return SecretContentMatcher(settings=settings)
