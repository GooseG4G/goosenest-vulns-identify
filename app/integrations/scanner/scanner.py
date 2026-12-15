from pathlib import Path
from typing import Iterator, List

from py_walk import walk

__all__ = ["Scanner"]


class Scanner:
    def _walk_root(
        self,
        project_root: Path,
        match: List[str],
        ignore: List[str],
    ) -> Iterator[Path]:
        project_root = project_root.resolve()

        iterator = walk(
            project_root,
            match=match,
            ignore=ignore,
            mode="only-files",
        )

        yield from iterator
