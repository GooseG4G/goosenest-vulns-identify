import subprocess

from contextlib import contextmanager

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Generator, Optional, Set, Union

from .clone import GitClone

__all__ = [
    "Git",
    "get_git",
]


class Git:
    def __init__(self, binary: str = "git") -> None:
        self._binary = binary

    @property
    def binary(self) -> str:
        return self._binary

    def _get_root(self, project_root: Union[str, Path]) -> Path:
        project_root = (
            Path(project_root)
            .resolve()
        )

        git_path = (project_root / ".git")

        if not git_path.exists():
            error_message = (
                f"Project root {project_root} "
                "does not contain a Git repository"
            )

            raise ValueError(error_message)

        args = ["rev-parse", "--show-toplevel"]

        stdout = self.execute(
            *args,
            cwd=project_root,
        )

        git_root = (
            Path(stdout.strip())
            .resolve()
        )

        if git_root != project_root:
            error_message = (
                f"Git repository root {git_root} does not match "
                f"project root {project_root}"
            )

            raise ValueError(error_message)

        return git_root

    @contextmanager
    def clone(
        self,
        project_root: Union[str, Path],
        *,
        branch: Optional[str] = None,
        depth: Optional[int] = None,
    ) -> Generator[GitClone, None, None]:
        depth = (
            depth if depth is not None
            else 5
        )

        git_root = self._get_root(project_root)

        if branch is None:
            args = [
                "symbolic-ref", "--quiet", "--short",
                "HEAD",
            ]

            stdout = self.execute(
                *args,
                cwd=git_root
            )

            branch = stdout.strip()

        args = [
            "show-ref", "--verify", "--quiet",
            f"refs/heads/{branch}"
        ]

        self.execute(
            *args,
            cwd=git_root,
        )

        with TemporaryDirectory() as tmpdir:
            clone_root = Path(tmpdir)

            args = [
                "clone", "--single-branch", "--no-checkout",
                f"--branch={branch}", f"--depth={depth}",
                git_root.as_uri(), str(clone_root),
            ]

            self.execute(
                *args,
                cwd=clone_root.parent,
            )

            clone = GitClone(self, clone_root, branch)
            yield clone

    def tracked(self, project_root: Path) -> Set[Path]:
        git_root = (
            self._get_root
            (project_root)
        )

        args = [
            "ls-files", "--cached",
            "-z", "."
        ]

        stdout = self.execute(
            *args,
            cwd=git_root,
        )

        result = {
            Path(path) for path in stdout.split("\0")
            if path
        }

        return result

    def execute(self, *args: str, cwd: Path) -> str:
        command = [
            self._binary,
            *args,
        ]

        process = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

        if process.returncode != 0:
            error_message = (
                f"Git command failed: "
                f"{process.stderr.strip()}"
            )

            raise ValueError(error_message)

        return process.stdout


def get_git(binary: str = "git") -> Git:
    return Git(binary=binary)
