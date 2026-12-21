import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from integrations.git import Git, get_git


class GitIntegrationTests(unittest.TestCase):
    def test_execute_uses_binary_arguments_and_working_directory(self):
        process = subprocess.CompletedProcess([], 0, stdout="main\n", stderr="")
        cwd = Path("project")

        with patch("integrations.git.git.subprocess.run", return_value=process) as run:
            git = get_git(binary="git-test")
            result = git.execute("branch", "--show-current", cwd=cwd)

        self.assertEqual(git.binary, "git-test")
        self.assertEqual(result, "main\n")
        self.assertEqual(run.call_args.args[0], ["git-test", "branch", "--show-current"])
        self.assertEqual(run.call_args.kwargs["cwd"], cwd)

    def test_failed_command_reports_error(self):
        process = subprocess.CompletedProcess([], 1, stdout="", stderr="not a repository")

        with patch("integrations.git.git.subprocess.run", return_value=process):
            with self.assertRaisesRegex(ValueError, "not a repository"):
                Git().execute("status", cwd=Path("project"))


if __name__ == "__main__":
    unittest.main()
