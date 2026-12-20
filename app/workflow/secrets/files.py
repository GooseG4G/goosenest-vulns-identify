from pathlib import Path
from typing import List, Set

from workflow.matchers.secrets.content.models import SecretsContentMatch
from workflow.matchers.secrets.files.models import SecretFileMatch

__all__ = ["get_secret_files"]


def get_secret_files(
    content_matches: List[SecretsContentMatch],
    file_matches: List[SecretFileMatch],
) -> Set[Path]:
    content_paths: Set[Path] = set()

    for secret_match in content_matches:
        is_secret_invalid = (
            secret_match.path is None or
            secret_match.error is not None
        )

        if is_secret_invalid:
            continue

        if not secret_match.matches:
            continue

        content_paths.add(secret_match.path.resolve())

    files: Set[Path] = set()

    for file_match in file_matches:
        is_file_invalid = (
            file_match.path is None or
            file_match.error is not None
        )

        if is_file_invalid:
            continue

        if file_match.path.resolve() not in content_paths:
            continue

        files.add(file_match.path.resolve())

    return files
