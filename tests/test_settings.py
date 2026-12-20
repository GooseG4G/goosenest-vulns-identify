import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from environment import get_app_environment
from workflow.settings.settings import WorkflowSettings, get_workflow_settings


class IssuesEnvironmentSettingsTests(unittest.TestCase):
    def test_matcher_short_list_and_full_form(self):
        settings = WorkflowSettings.model_validate({
            "project": ".",
            "matchers": {
                "docker": {"dockerfile": ["Containerfile"]},
                "requirements": {"match": ["deps.txt"], "ignore": ["vendor/"]},
                "secrets": {"content": ["*.py"]},
            },
        })

        self.assertEqual(settings.matchers.docker.dockerfile.match, ["Containerfile"])
        self.assertEqual(settings.matchers.docker.dockerfile.ignore, [])
        self.assertEqual(settings.matchers.requirements.match, ["deps.txt"])
        self.assertEqual(settings.matchers.requirements.ignore, ["vendor/"])
        self.assertEqual(settings.matchers.secrets.content.match, ["*.py"])
        self.assertEqual(settings.matchers.secrets.content.ignore, [".env"])

    def test_git_and_secret_file_settings(self):
        settings = WorkflowSettings.model_validate({
            "project": {"root": ".", "branch": "main"},
            "tasks": {"services": {
                "web": {"secrets": {"mounts": ["secrets/db_password"]}},
                "db": {"secrets": {"mounts": ["secrets/db_password"]}},
            }},
        })

        self.assertEqual(settings.project.branch, "main")
        self.assertEqual(settings.tasks.services["web"].secrets.mounts, ["secrets/db_password"])
        self.assertEqual(settings.tasks.services["db"].secrets.mounts, ["secrets/db_password"])

    def test_empty_service_settings(self):
        settings = WorkflowSettings.model_validate({
            "project": ".",
            "tasks": {"services": {"db": None}},
        })

        service = settings.tasks.services["db"]
        self.assertEqual(service.ports, [])
        self.assertEqual(service.secrets.environment, [])
        self.assertEqual(service.secrets.mounts, [])

    def test_git_settings_short_and_full_forms(self):
        cases = [
            ({}, "docker", "git"),
            ({"git": None}, "docker", "git"),
            ({"docker": "custom-docker", "git": "custom-git"}, "custom-docker", "custom-git"),
            ({"docker": {"binary": "custom-docker"}, "git": {"binary": "custom-git"}}, "custom-docker", "custom-git"),
        ]

        for values, docker_binary, git_binary in cases:
            with self.subTest(values=values):
                settings = WorkflowSettings.model_validate({"project": ".", **values})
                self.assertEqual(settings.docker.binary, docker_binary)
                self.assertEqual(settings.git.binary, git_binary)
                self.assertEqual(settings.git.depth, 5)
                self.assertIsNone(settings.project.branch)

        settings = WorkflowSettings.model_validate({"project": ".", "git": {"depth": 10}})
        self.assertEqual(settings.git.depth, 10)

    def test_loads_yaml_from_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            filepath = Path(directory) / "settings.yaml"
            filepath.write_text(
                "project: ./example\nsecrets:\n  environment:\n    match: ['*PASSWORD*']\n    ignore: ['*PASSWORD_FILE*']\ntasks:\n  services:\n    web:\n      ports: [80, 443]\n      secrets:\n        environment: [DB_PASSWORD]\n",
                encoding="utf-8",
            )

            get_app_environment.cache_clear()
            get_workflow_settings.cache_clear()
            self.addCleanup(get_app_environment.cache_clear)
            self.addCleanup(get_workflow_settings.cache_clear)

            with patch.dict("os.environ", {"SETTINGS_PATH": str(filepath)}, clear=True):
                settings = get_workflow_settings()

            self.assertEqual(settings.project.root, Path("example"))
            self.assertEqual(settings.tasks.services["web"].ports, [80, 443])
            self.assertEqual(settings.tasks.services["web"].secrets.environment, ["DB_PASSWORD"])
            self.assertEqual(settings.secrets.environment.match, ["*PASSWORD*"])
            self.assertEqual(settings.secrets.environment.ignore, ["*PASSWORD_FILE*"])


if __name__ == "__main__":
    unittest.main()
