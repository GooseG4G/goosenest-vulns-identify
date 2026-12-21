import tempfile
import unittest
from pathlib import Path

from integrations.git import Git
from workflow.tasks.git.git import git_task
from workflow.tasks.reports import report_task
from workflow.tasks.matches.models import MatchesTaskResult, SecretMatches
from workflow.matchers.secrets.content import get_secret_content_matcher
from workflow.matchers.secrets.files import get_secret_file_matcher
from workflow.settings.git import GitSettings
from workflow.settings.matchers.secrets import SecretsSettings
from workflow.settings.project import ProjectSettings


class GitTaskTests(unittest.TestCase):
    def test_project_inside_repository_is_rejected(self):
        git = Git()

        with tempfile.TemporaryDirectory() as directory:
            repository = Path(directory) / "repository"
            repository.mkdir()
            git.execute("init", "--initial-branch=main", cwd=repository)
            git.execute("config", "user.name", "Test", cwd=repository)
            git.execute("config", "user.email", "test@example.invalid", cwd=repository)

            project = repository / "project"
            project.mkdir()
            (project / "secret.key").write_text("key", encoding="utf-8")
            (repository / "outside.key").write_text("outside", encoding="utf-8")
            git.execute("add", ".", cwd=repository)
            git.execute("commit", "--quiet", "-m", "files", cwd=repository)

            matches = MatchesTaskResult(project=project, secrets=SecretMatches(
                files=get_secret_file_matcher()(project),
            ))
            with self.assertRaisesRegex(ValueError, "does not contain a Git repository"):
                git_task(
                    matches,
                    ProjectSettings(root=project, branch="main"),
                    GitSettings(depth=1),
                    SecretsSettings(),
                )

    def test_current_tracked_files_and_removed_history_secrets(self):
        git = Git()

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "project"
            root.mkdir()
            git.execute("init", "--initial-branch=main", cwd=root)
            git.execute("config", "user.name", "Test", cwd=root)
            git.execute("config", "user.email", "test@example.invalid", cwd=root)

            (root / "app.py").write_text("DATABASE_PASSWORD = 'example-value-123'\n", encoding="utf-8")
            (root / "secret.key").write_text("-----BEGIN PRIVATE KEY-----\nexample\n-----END PRIVATE KEY-----\n", encoding="utf-8")
            (root / "candidate.key").write_text("not a secret\n", encoding="utf-8")
            git.execute("add", ".", cwd=root)
            git.execute("commit", "--quiet", "-m", "add secrets", cwd=root)

            (root / "app.py").write_text("name = 'app'\n", encoding="utf-8")
            (root / "secret.key").unlink()
            git.execute("add", "-A", cwd=root)
            git.execute("commit", "--quiet", "-m", "remove secrets", cwd=root)

            (root / "app.py").write_text("DATABASE_PASSWORD = 'current-value-456'\n", encoding="utf-8")
            (root / "untracked-secret.key").write_text("untracked", encoding="utf-8")

            matches = MatchesTaskResult(project=root, secrets=SecretMatches(
                files=get_secret_file_matcher()(root),
                content=get_secret_content_matcher()(root),
            ))
            result = git_task(matches, ProjectSettings(root=root), GitSettings(depth=2), SecretsSettings())

            self.assertEqual(result.branch, "main")
            self.assertEqual(result.secrets.files, [])
            self.assertEqual([item.path for item in result.secrets.content], [Path("app.py")])
            self.assertEqual(result.secrets.content[0].matches[0].reference, "DATABASE_PASSWORD = 'current-value-456'")
            self.assertEqual(len(result.history), 2)
            self.assertEqual([item.path for item in result.history[0].secrets.files], [Path("secret.key")])
            self.assertNotIn(Path("candidate.key"), [item.path for item in result.secrets.files])
            self.assertEqual([item.path for item in result.history[0].secrets.content], [Path("app.py"), Path("secret.key")])
            self.assertEqual(result.history[1].secrets.files, [])
            self.assertEqual(result.history[1].secrets.content, [])

            report = report_task([], git=result)
            self.assertIn("Ветвь: main", report)
            self.assertIn(result.history[0].id, report)
            self.assertIn("secret.key", report)
            self.assertIn("app.py:1", report)
            self.assertNotIn("untracked-secret.key", report)

    def test_clone_depth_and_history_do_not_modify_project(self):
        git = Git()

        with tempfile.TemporaryDirectory() as directory:
            repository = Path(directory) / "source"
            repository.mkdir()
            git.execute("init", "--initial-branch=main", cwd=repository)
            git.execute("config", "user.name", "Test", cwd=repository)
            git.execute("config", "user.email", "test@example.invalid", cwd=repository)

            project = repository / "project"
            project.mkdir()
            filepath = project / "file.txt"

            for value in ("one", "two", "three"):
                filepath.write_text(value, encoding="utf-8")
                git.execute("add", "project/file.txt", cwd=repository)
                git.execute("commit", "--quiet", "-m", value, cwd=repository)

            filepath.write_text("uncommitted", encoding="utf-8")

            with git.clone(repository, branch=None, depth=2) as clone:
                clone_root = clone.root
                self.assertEqual(clone.branch, "main")

                commits = []
                contents = []

                for commit in clone:
                    clone.checkout(commit)
                    commits.append(commit)
                    self.assertEqual(clone.tracked(), {Path("project/file.txt")})
                    contents.append((clone_root / "project" / "file.txt").read_text(encoding="utf-8"))

                self.assertEqual(len(commits), 2)
                self.assertEqual(contents, ["two", "three"])
                self.assertEqual(filepath.read_text(encoding="utf-8"), "uncommitted")

            self.assertFalse(clone_root.exists())


if __name__ == "__main__":
    unittest.main()
