import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from environment import get_app_environment
from settings.settings import get_app_settings
from tasks.collect.collect import collect_task
from tasks.issues.ports import ports_task


class SettingsPipelineTests(unittest.TestCase):
    def test_yaml_settings_reach_matchers_and_port_task(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "project"
            root.mkdir()

            (root / "dependencies.txt").write_text("requests==2.0\n", encoding="utf-8")
            (root / "requirements.txt").write_text("ignored==1\n", encoding="utf-8")
            (root / "stack.yaml").write_text("services: {}\n", encoding="utf-8")
            (root / ".env").write_text("PROJECT_TEST=value\n", encoding="utf-8")
            (root / "secret.key").write_text("-----BEGIN PRIVATE KEY-----\nexample\n", encoding="utf-8")
            (root / "skip.key").write_text("-----BEGIN PRIVATE KEY-----\nexample\n", encoding="utf-8")

            config = {
                "project": {"root": str(root), "ignore": ["skip.key"]},
                "docker": "custom-docker",
                "matchers": {
                    "docker": {"compose": {"match": ["stack.yaml"]}},
                    "requirements": {"match": ["dependencies.txt"]},
                    "secrets": {
                        "content": ["*.py", "*.key"],
                        "files": ["*.key"],
                    },
                },
                "tasks": {"issues": {"ports": {"web": [80]}}},
            }

            filepath = Path(directory) / "settings.yaml"
            filepath.write_text(yaml.safe_dump(config), encoding="utf-8")

            compose = Mock(returncode=0, stderr="", stdout=json.dumps({
                "services": {"web": {"ports": [{"target": 80, "published": "8080"}]}}
            }))

            get_app_environment.cache_clear()
            get_app_settings.cache_clear()
            self.addCleanup(get_app_environment.cache_clear)
            self.addCleanup(get_app_settings.cache_clear)

            with patch.dict("os.environ", {"SETTINGS_PATH": str(filepath)}, clear=True):
                settings = get_app_settings()

            with patch("integrations.docker.compose.compose.subprocess.run", return_value=compose) as run:
                collected = collect_task(settings.project, settings.matchers, settings.docker)

            ports = ports_task(collected.docker, settings.tasks.issues.ports)

            self.assertEqual(run.call_args.args[0][0], "custom-docker")
            self.assertEqual([item.path.name for item in collected.requirements], ["dependencies.txt"])
            self.assertEqual([item.path.name for item in collected.environment], [".env"])
            self.assertEqual([item.path.name for item in collected.secrets.files], ["secret.key"])
            self.assertIn("secret.key", [item.path.name for item in collected.secrets.content])
            self.assertEqual([item.published for item in ports], [8080])


if __name__ == "__main__":
    unittest.main()
