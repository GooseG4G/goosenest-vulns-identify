import io
import subprocess
import tarfile
import unittest
from unittest.mock import patch

from app.integrations.docker.image.image import get_docker_image_scanner


class DockerImageScannerTests(unittest.TestCase):
    def setUp(self):
        self.scanner = get_docker_image_scanner(docker_binary="docker-test")

    def status_archive(self, content):
        buffer = io.BytesIO()

        with tarfile.open(fileobj=buffer, mode="w") as archive:
            data = content.encode("utf-8")
            member = tarfile.TarInfo("status")
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))

        return buffer.getvalue()

    def test_scans_installed_packages_and_removes_container(self):
        status = (
            "Package: curl\n"
            "Status: install ok installed\n"
            "Architecture: amd64\n"
            "Version: 7.88.1-10\n\n"
            "Package: old-package\n"
            "Status: deinstall ok config-files\n"
            "Architecture: all\n"
            "Version: 1.0\n\n"
        )

        processes = [
            subprocess.CompletedProcess([], 0, stdout="container-id\n", stderr=""),
            subprocess.CompletedProcess([], 0, stdout=self.status_archive(status), stderr=b""),
            subprocess.CompletedProcess([], 0, stdout="container-id\n", stderr=""),
        ]

        with patch("app.integrations.docker.image.scanner.subprocess.run", side_effect=processes) as run:
            result = self.scanner.exec(["debian:12"])[0]

        self.assertIsNone(result.error)
        self.assertIsNone(result.apt.error)
        self.assertEqual(len(result.apt.packages), 1)
        self.assertEqual(result.apt.packages[0].name, "curl")
        self.assertEqual(result.apt.packages[0].version, "7.88.1-10")
        self.assertEqual(result.apt.packages[0].architecture, "amd64")
        self.assertEqual(
            run.call_args_list[0].args[0],
            ["docker-test", "create", "debian:12", "true"],
        )
        self.assertEqual(run.call_args_list[2].args[0], ["docker-test", "rm", "-f", "container-id"])

    def test_copy_error_is_reported_and_container_is_removed(self):
        processes = [
            subprocess.CompletedProcess([], 0, stdout="container-id\n", stderr=""),
            subprocess.CompletedProcess([], 1, stdout=b"", stderr=b"missing status"),
            subprocess.CompletedProcess([], 0, stdout="container-id\n", stderr=""),
        ]

        with patch("app.integrations.docker.image.scanner.subprocess.run", side_effect=processes) as run:
            result = self.scanner.exec(["alpine:3.20"])[0]

        self.assertIsNone(result.error)
        self.assertEqual(result.apt.error.type, "ValueError")
        self.assertIn("missing status", result.apt.error.message)
        self.assertEqual(run.call_args_list[-1].args[0], ["docker-test", "rm", "-f", "container-id"])

    def test_create_error_does_not_remove_unknown_container(self):
        process = subprocess.CompletedProcess([], 1, stdout="", stderr="image not found")

        with patch("app.integrations.docker.image.scanner.subprocess.run", return_value=process) as run:
            result = self.scanner.exec(["missing:latest"])[0]

        self.assertEqual(result.error.type, "ValueError")
        self.assertIn("image not found", result.error.message)
        run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
