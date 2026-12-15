import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from environment import get_app_environment
from app.settings.settings import Settings, get_app_settings
from tasks.issues.secrets.environment.settings import IssuesEnvironmentSettings
from tasks.issues.ports.settings import PortsSettings


class IssuesEnvironmentSettingsTests(unittest.TestCase):
    def test_matcher_short_list_and_full_form(self):
        settings = Settings.model_validate({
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

    def test_ports_short_and_full_service_forms(self):
        settings = PortsSettings.model_validate({
            "web": [80, 443],
            "api": {"publish": [8080]},
            "services": {"db": [], "cache": {"publish": [6379]}},
        })

        self.assertEqual(settings.services["web"].publish, [80, 443])
        self.assertEqual(settings.services["api"].publish, [8080])
        self.assertEqual(settings.services["db"].publish, [])
        self.assertEqual(settings.services["cache"].publish, [6379])

    def test_duplicate_port_service_is_rejected(self):
        with self.assertRaises(ValidationError):
            PortsSettings.model_validate({"web": [80], "services": {"web": [443]}})

    def test_short_and_full_service_forms(self):
        settings = IssuesEnvironmentSettings.model_validate({
            "match": ["*PASSWORD*"],
            "web": ["DB_PASSWORD"],
            "services": {"db": {"variables": ["POSTGRES_PASSWORD"]}, "match": []},
        })

        self.assertEqual(settings.match, ["*PASSWORD*"])
        variables = {
            name: service.variables
            for name, service in settings.services.items()
        }

        self.assertEqual(variables, {
            "web": ["DB_PASSWORD"],
            "db": ["POSTGRES_PASSWORD"],
            "match": [],
        })

    def test_duplicate_service_is_rejected(self):
        with self.assertRaises(ValidationError):
            IssuesEnvironmentSettings.model_validate({
                "web": ["FIRST"],
                "services": {"web": ["SECOND"]},
            })

    def test_service_value_must_be_list(self):
        with self.assertRaises(ValidationError):
            IssuesEnvironmentSettings.model_validate({"web": "DB_PASSWORD"})

    def test_git_and_secret_file_settings(self):
        settings = Settings.model_validate({
            "project": {"root": ".", "branch": "main"},
            "tasks": {"issues": {"secrets": {"files": {"services": {
                "web": ["secrets/db_password"],
                "db": {"files": ["secrets/db_password"]},
            }}}}},
        })

        self.assertEqual(settings.project.branch, "main")
        self.assertEqual(settings.tasks.issues.secrets.files.services["web"].files, ["secrets/db_password"])
        self.assertEqual(settings.tasks.issues.secrets.files.services["db"].files, ["secrets/db_password"])

    def test_git_settings_short_and_full_forms(self):
        cases = [
            ({}, "docker", "git"),
            ({"git": None}, "docker", "git"),
            ({"docker": "custom-docker", "git": "custom-git"}, "custom-docker", "custom-git"),
            ({"docker": {"binary": "custom-docker"}, "git": {"binary": "custom-git"}}, "custom-docker", "custom-git"),
        ]

        for values, docker_binary, git_binary in cases:
            with self.subTest(values=values):
                settings = Settings.model_validate({"project": ".", **values})
                self.assertEqual(settings.docker.binary, docker_binary)
                self.assertEqual(settings.git.binary, git_binary)
                self.assertIsNone(settings.project.branch)

    def test_loads_yaml_from_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            filepath = Path(directory) / "settings.yaml"
            filepath.write_text(
                "project: ./example\ntasks:\n  issues:\n    ports:\n      web: [80, 443]\n",
                encoding="utf-8",
            )

            get_app_environment.cache_clear()
            get_app_settings.cache_clear()
            self.addCleanup(get_app_environment.cache_clear)
            self.addCleanup(get_app_settings.cache_clear)

            with patch.dict("os.environ", {"SETTINGS_PATH": str(filepath)}, clear=True):
                settings = get_app_settings()

            self.assertEqual(settings.project.root, Path("example"))
            self.assertEqual(settings.tasks.issues.ports.services["web"].publish, [80, 443])


if __name__ == "__main__":
    unittest.main()
