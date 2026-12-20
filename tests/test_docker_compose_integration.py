import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from integrations.docker.compose import get_docker_compose
from integrations.docker.compose.models import DockerComposePort
from workflow.matchers.docker.compose.config import get_docker_compose_config_matcher


class DockerComposeIntegrationTests(unittest.TestCase):
    def test_published_port_format(self):
        for value in (None, "0", "8080", "8000-8010", "65535"):
            with self.subTest(value=value):
                self.assertEqual(DockerComposePort(target=80, published=value).published, value)

        for value in ("", "8000-", "-8000", "80-81-82", "abc", "65536", "9000-8000"):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    DockerComposePort(target=80, published=value)

    def test_config_is_normalized_and_matcher_parses_image(self):
        payload = {"services": {"web": {
            "image": "nginx:1.27",
            "ports": [{"target": 80, "published": "8080"}],
        }}}
        process = Mock(returncode=0, stderr="", stdout=json.dumps(payload))
        filepath = Path("docker-compose.yml").resolve()

        with patch("integrations.docker.compose.compose.subprocess.run", return_value=process):
            config = get_docker_compose().config(filepath)
            match = get_docker_compose_config_matcher()._parse_file(filepath)

        self.assertEqual(config.services["web"].image, "nginx:1.27")
        self.assertEqual(match.services["web"].image.name, "nginx")
        self.assertEqual(match.services["web"].ports[0].published, "8080")


if __name__ == "__main__":
    unittest.main()
