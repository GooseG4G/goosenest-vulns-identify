from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Iterator, Set

if TYPE_CHECKING:
    from .git import Git

__all__ = ["GitContext"]


class GitContext:
    def __init__(self, git: Git, root: Path, branch: str) -> None:
        self._git = git
        self._root = root
        self._branch = branch

    @property
    def root(self) -> Path:
        return self._root

    @property
    def branch(self) -> str:
        return self._branch

    def tracked(self) -> Set[Path]:
        return self._git.tracked(self._root)

    def __iter__(self) -> Iterator[str]:
        args = [
            "rev-list",
            "--reverse", "HEAD",
        ]

        stdout = self._git.execute(
            *args,
            cwd=self._root
        )

        yield from stdout.splitlines()

    def checkout(self, commit: str) -> None:
        args = [
            "checkout",
            "--quiet", "--detach",
            commit,
        ]

        self._git.execute(
            *args,
            cwd=self._root,
        )
