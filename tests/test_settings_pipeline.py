import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from environment import get_app_environment
from workflow.settings.settings import get_workflow_settings
from workflow.tasks.matches.matches import matches_task


class SettingsPipelineTests(unittest.TestCase):
    def test_docker_matches_collects_compose_containers(self):
        from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
        from workflow.matchers.docker.compose.containers.models import DockerComposeContainersMatch
        from workflow.settings.matchers.docker import DockerMatchersSettings
        from workflow.tasks.matches.matches import _match_docker

        config = DockerComposeConfigMatch(path=Path("docker-compose.yml"))
        containers = DockerComposeContainersMatch(path=config.path)
        config_matcher = Mock(return_value=[config])
        container_matcher = Mock(return_value=[containers])
        dockerfile_matcher = Mock(return_value=[])
        image_matcher = Mock(return_value=[])

        with patch("workflow.tasks.matches.matches.get_docker_compose_config_matcher", return_value=config_matcher):
            with patch("workflow.tasks.matches.matches.get_docker_compose_containers_matcher", return_value=container_matcher):
                with patch("workflow.tasks.matches.matches.get_dockerfile_matcher", return_value=dockerfile_matcher):
                    with patch("workflow.tasks.matches.matches.get_docker_images_matcher", return_value=image_matcher):
                        result = _match_docker(Path("."), "docker-test", DockerMatchersSettings(), ignore=[])

        container_matcher.assert_called_once_with([config])
        self.assertEqual(result.compose.configs, [config])
        self.assertEqual(result.compose.containers, [containers])

    def test_yaml_settings_reach_matchers(self):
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
                "tasks": {"services": {"web": {"ports": [80]}}},
            }

            filepath = Path(directory) / "settings.yaml"
            filepath.write_text(yaml.safe_dump(config), encoding="utf-8")

            compose = Mock(returncode=0, stderr="", stdout=json.dumps({
                "services": {"web": {"ports": [{"target": 80, "published": "8080"}]}}
            }))

            get_app_environment.cache_clear()
            get_workflow_settings.cache_clear()
            self.addCleanup(get_app_environment.cache_clear)
            self.addCleanup(get_workflow_settings.cache_clear)

            with patch.dict("os.environ", {"SETTINGS_PATH": str(filepath)}, clear=True):
                settings = get_workflow_settings()

            with patch("integrations.docker.compose.compose.subprocess.run", return_value=compose) as run:
                with patch("integrations.docker.compose.compose.DockerCompose.ps", return_value=[]) as ps:
                    collected = matches_task(settings.project, settings.matchers, settings.docker)

            self.assertEqual(len(collected.docker.compose.configs), 1)
            self.assertEqual(len(collected.docker.compose.containers), 1)
            self.assertEqual(collected.docker.compose.containers[0].containers, [])
            ps.assert_called_once_with(root / "stack.yaml")

            self.assertEqual(run.call_args.args[0][0], "custom-docker")
            self.assertEqual([item.path.name for item in collected.requirements], ["dependencies.txt"])
            self.assertEqual([item.path.name for item in collected.environment], [".env"])
            self.assertEqual([item.path.name for item in collected.secrets.files], ["secret.key"])
            self.assertIn("secret.key", [item.path.name for item in collected.secrets.content])
            self.assertEqual(settings.tasks.services["web"].ports, [80])


if __name__ == "__main__":
    unittest.main()
