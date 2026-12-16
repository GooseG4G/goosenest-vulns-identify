import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from integrations.docker.compose import get_docker_compose
from matchers.docker.compose import get_docker_compose_matcher


class DockerComposeIntegrationTests(unittest.TestCase):
    def test_config_is_normalized_and_matcher_parses_image(self):
        payload = {"services": {"web": {
            "image": "nginx:1.27",
            "ports": [{"target": 80, "published": "8080"}],
        }}}
        process = Mock(returncode=0, stderr="", stdout=json.dumps(payload))
        filepath = Path("docker-compose.yml").resolve()

        with patch("integrations.docker.compose.compose.subprocess.run", return_value=process):
            config = get_docker_compose().config(filepath)
            match = get_docker_compose_matcher()._parse_file(filepath)

        self.assertEqual(config.services["web"].image, "nginx:1.27")
        self.assertEqual(match.config.services["web"].image.name, "nginx")
        self.assertEqual(match.config.services["web"].ports[0].published, "8080")


if __name__ == "__main__":
    unittest.main()
