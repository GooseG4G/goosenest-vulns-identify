import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.models import DockerImage
from workflow.matchers.docker.compose.models import DockerComposeConfig


class DockerImageTests(unittest.TestCase):
    def test_string_references(self):
        cases = [
            ('nginx', None, None, 'nginx', None, None),
            ('team/app:latest', None, 'team', 'app', 'latest', None),
            ('localhost:5000/team/sub/app:v1@sha256:abc', 'localhost:5000', 'team/sub', 'app', 'v1', 'sha256:abc'),
            ('registry.example/app', 'registry.example', None, 'app', None, None),
        ]
        for reference, registry, namespace, name, tag, digest in cases:
            with self.subTest(reference=reference):
                image = DockerImage.model_validate(reference)
                self.assertEqual((image.registry, image.namespace, image.name, image.tag, image.digest), (registry, namespace, name, tag, digest))
                self.assertEqual(image.reference, reference)
                self.assertIsNone(image.error)

    def test_structured_input_and_round_trip(self):
        image = DockerImage.model_validate({'reference': 'app', 'name': 'custom'})
        self.assertEqual(image.name, 'custom')
        self.assertIs(DockerImage.model_validate(image), image)
        self.assertEqual(DockerImage.model_validate_json(image.model_dump_json()), image)

    def test_invalid_reference_preserves_error(self):
        image = DockerImage.model_validate('invalid image')
        self.assertEqual(image.reference, 'invalid image')
        self.assertEqual(image.error.type, 'ValueError')
        self.assertIsNone(image.name)

    def test_compose_json_parses_nested_image(self):
        config = DockerComposeConfig.model_validate_json('{"services":{"web":{"image":"localhost:5000/team/web:v1"},"build_only":{}}}')
        self.assertEqual(config.services['web'].image.registry, 'localhost:5000')
        self.assertEqual(config.services['web'].image.namespace, 'team')
        self.assertEqual(config.services['web'].image.tag, 'v1')
        self.assertIsNone(config.services['build_only'].image)
