import re
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from integrations.docker.dockerfile.dockerfile import get_dockerfile_scanner
from integrations.docker.dockerfile.settings import DockerfileSettings


class DockerfileScannerTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.scanner = get_dockerfile_scanner(DockerfileSettings(_env_file=None))

    def scan(self, source):
        (self.root / "Dockerfile").write_text(source, encoding="utf-8")
        return self.scanner.exec(self.root)[0]

    def test_stages_and_multiline_install(self):
        result = self.scan(
            "FROM --platform=linux/amd64 debian:12 AS base\n"
            "RUN apt-get update && apt-get install -y curl=1:2.3-4 \\\n"
            " ca-certificates $PACKAGES\n"
            "FROM base AS final\n"
            'RUN ["apt-get", "install", "nano"]\n'
        )
        self.assertIsNone(result.error)
        self.assertEqual([item.reference for item in result.stages], ["debian:12", "base"])
        self.assertEqual(result.stages[0].image.name, "debian")
        self.assertEqual(result.stages[0].image.tag, "12")
        self.assertIsNone(result.stages[0].platform)
        self.assertEqual(result.stages[1].image.name, "base")
        self.assertEqual([item.name for item in result.packages], ["curl", "ca-certificates", "nano"])
        self.assertEqual(result.packages[0].version, "1:2.3-4")
        self.assertTrue(result.packages[0].pinned)
        self.assertFalse(result.packages[1].pinned)
        self.assertEqual(result.packages[0].line, 2)
        self.assertEqual(result.packages[-1].stage, 1)

    def test_package_error_does_not_stop_file(self):
        result = self.scan("FROM debian:12\nRUN apt install bad=good vim\nRUN apt install nano\n")
        self.assertIsNone(result.error)
        self.assertIsNotNone(result.packages[0].error)
        self.assertEqual([item.name for item in result.packages[1:]], ["vim", "nano"])

    def test_from_scratch_variable_and_digest(self):
        digest = "sha256:" + "a" * 64
        result = self.scan(
            "FROM scratch AS empty\n"
            "FROM $BASE AS dynamic\n"
            f"FROM registry.example/team/app:1@{digest} AS final\n"
        )
        self.assertIsNone(result.error)
        self.assertIsNone(result.stages[0].image)
        self.assertEqual(result.stages[0].reference, "scratch")
        self.assertIsNone(result.stages[1].image)
        self.assertEqual(result.stages[1].reference, "$BASE")
        self.assertEqual(result.stages[2].image.registry, "registry.example")
        self.assertEqual(result.stages[2].image.namespace, "team")
        self.assertEqual(result.stages[2].image.digest, digest)

    def test_invalid_from_does_not_stop_later_stage(self):
        result = self.scan("FROM debian:12 WRONG base\nFROM scratch\n")
        self.assertIsNotNone(result.stages[0].error)
        self.assertEqual(result.stages[1].reference, "scratch")

    def test_complex_commands_are_skipped(self):
        result = self.scan(
            "FROM debian:12\n"
            "RUN echo apt install fake\n"
            "RUN apt install $(cat packages)\n"
            "RUN if true; then apt install fake; fi\n"
            "RUN apt install -o option=value fake\n"
            "RUN apt install $PACKAGES curl=1.* vim\n"
        )
        self.assertEqual([item.name for item in result.packages], ["vim"])

    def test_custom_path_pattern_and_file_error(self):
        scanner = get_dockerfile_scanner(
            DockerfileSettings(_env_file=None),
            path_patterns=[re.compile(r"custom$")],
        )
        (self.root / "custom").write_bytes(bytes([255]))
        result = scanner.exec(self.root)[0]
        self.assertIsNotNone(result.error)


if __name__ == "__main__":
    unittest.main()
