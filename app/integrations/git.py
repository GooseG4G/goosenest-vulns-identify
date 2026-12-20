import subprocess

from pathlib import Path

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
