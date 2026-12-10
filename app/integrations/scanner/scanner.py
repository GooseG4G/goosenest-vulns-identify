import os

from pathlib import Path
from typing import Iterator, List, Pattern

__all__ = ["Scanner"]


class Scanner:
    def _filter_directories(
        self,
        project_root: Path,
        exclude: List[Pattern[str]],
        *,
        root: Path,
        directories: List[str],
    ) -> Iterator[str]:
        for directory in directories:
            directory_path = root / directory

            relative_path = (
                directory_path.relative_to(project_root)
                .as_posix()
            )

            skip_matches = any(
                pattern.search(relative_path)
                for pattern in exclude
            )

            if skip_matches:
                continue

            yield directory

    def _filter_filenames(
        self,
        project_root: Path,
        include: List[Pattern[str]],
        exclude: List[Pattern[str]],
        *,
        root: Path,
        filenames: List[str],
    ) -> Iterator[Path]:
        for filename in filenames:
            filepath = root / filename

            relative_path = (
                filepath.relative_to(project_root)
                .as_posix()
            )

            skip_matches = any(
                pattern.search(relative_path)
                for pattern in exclude
            )

            if skip_matches:
                continue

            scan_matches = any(
                pattern.search(relative_path)
                for pattern in include
            )

            if not scan_matches:
                continue

            yield filepath


    def _walk_root(
        self,
        project_root: Path,
        include: List[Pattern[str]],
        exclude: List[Pattern[str]],
    ) -> Iterator[Path]:
        project_root = project_root.resolve()

        for root, directories, filenames in os.walk(project_root):
            root = Path(root)

            directories[:] = self._filter_directories(
                project_root,
                exclude,
                root=root,
                directories=directories,
            )

            yield from self._filter_filenames(
                project_root,
                include,
                exclude,
                root=root,
                filenames=filenames,
            )
