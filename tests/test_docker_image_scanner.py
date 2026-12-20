import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.image.image import get_docker_image_matcher


class DockerImageMatcherTests(unittest.TestCase):
    def setUp(self):
        self.matcher = get_docker_image_matcher(docker_binary="docker-test")

    def test_scans_installed_packages(self):
        processes = [
            subprocess.CompletedProcess([], 0, stdout="curl\t7.88.1\n", stderr=""),
            subprocess.CompletedProcess([], 0, stdout='[{"name": "requests", "version": "2.0"}]', stderr=""),
            subprocess.CompletedProcess([], 0, stdout="busybox-1.36\n", stderr=""),
        ]

        with patch("workflow.matchers.docker.image.image.subprocess.run", side_effect=processes) as run:
            result = self.matcher.exec(["debian:12"])[0]

        self.assertIsNone(result.error)
        self.assertEqual([(p.name, p.version) for p in result.apt.packages], [("curl", "7.88.1")])
        self.assertEqual([(p.name, p.version) for p in result.pip.packages], [("requests", "2.0")])
        self.assertEqual([(p.name, p.version) for p in result.apk.packages], [("busybox", "1.36")])
        self.assertEqual(run.call_count, 3)
        self.assertEqual(run.call_args_list[0].args[0][:5], ["docker-test", "run", "--rm", "--network=none", "debian:12"])

    def test_package_manager_error_is_reported(self):
        processes = [
            subprocess.CompletedProcess([], 1, stdout="", stderr="dpkg unavailable"),
            subprocess.CompletedProcess([], 0, stdout="[]", stderr=""),
            subprocess.CompletedProcess([], 0, stdout="", stderr=""),
        ]

        with patch("workflow.matchers.docker.image.image.subprocess.run", side_effect=processes):
            result = self.matcher.exec(["alpine:3.20"])[0]

        self.assertIsNone(result.error)
        self.assertEqual(result.apt.error.type, "ValueError")
        self.assertIn("dpkg unavailable", result.apt.error.message)
        self.assertIsNone(result.pip.error)

    def test_invalid_image_is_reported_without_running_docker(self):
        with patch("workflow.matchers.docker.image.image.subprocess.run") as run:
            result = self.matcher.exec(["invalid image"])[0]

        self.assertEqual(result.error.type, "ValueError")
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
