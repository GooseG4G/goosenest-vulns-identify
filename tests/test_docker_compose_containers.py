import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.docker.compose.containers.containers import DockerComposeContainersMatcher
from integrations.docker.models import DockerContainerInspect, DockerContainerNetworkSettings


class ComposeContainersTests(unittest.TestCase):
    def test_running_containers_are_parsed(self):
        payload = (
            '{"ID":"one","Name":"app-1","Project":"demo","Service":"web","State":"running"}\n'
            '{"ID":"two","Name":"app-2","Project":"demo","Service":"web","State":"running"}\n'
        )
        process = subprocess.CompletedProcess([], 0, stdout=payload, stderr="")
        path = Path("demo/docker-compose.yml").resolve()

        inspect = DockerContainerInspect.model_validate({
            "Id": "one",
            "Image": "sha256:abc",
            "Config": {"Image": "app:latest", "Env": ["PASSWORD=secret"]},
            "Mounts": [{"Type": "bind", "Source": "/host", "Destination": "/data", "RW": False}],
            "NetworkSettings": {"Ports": {"80/tcp": [{"HostIp": "127.0.0.1", "HostPort": "8080"}]}},
        })

        with patch("integrations.docker.compose.compose.subprocess.run", return_value=process) as run:
            with patch("integrations.docker.docker.Docker.inspect", return_value=inspect):
                with patch("integrations.docker.docker.Docker.exec", side_effect=[
                    "curl\t7.0\n", '[{"name":"requests","version":"2.0"}]', ValueError("apk missing"),
                    "curl\t7.0\n", '[{"name":"requests","version":"2.0"}]', ValueError("apk missing"),
                ]):
                    result = DockerComposeContainersMatcher("docker-test")([
                        DockerComposeConfigMatch(path=path),
                    ])

        self.assertEqual([item.container.id for item in result[0].containers], ["one", "two"])
        self.assertEqual([item.container.service for item in result[0].containers], ["web", "web"])
        first = result[0].containers[0]
        self.assertEqual(first.inspect.network.ports["80/tcp"][0].host_port, "8080")
        self.assertFalse(first.inspect.mounts[0].writable)
        self.assertEqual(first.inspect.config.environment, ["PASSWORD=secret"])
        self.assertEqual(first.environment["PASSWORD"], "secret")
        self.assertEqual(first.ports[0].target, 80)
        self.assertEqual(first.ports[0].published, "8080")
        self.assertTrue(first.mounts[0].read_only)
        self.assertEqual(first.apt.packages[0].name, "curl")
        self.assertEqual(first.pip.packages[0].name, "requests")
        self.assertEqual(first.apk.error.type, "ValueError")
        self.assertIn("ps", run.call_args.args[0])
        self.assertNotIn("--all", run.call_args.args[0])

    def test_ports_preserve_unpublished_and_multiple_bindings(self):
        network = DockerContainerNetworkSettings.model_validate({
            "Ports": {
                "80/tcp": None,
                "443/tcp": [
                    {"HostIp": "0.0.0.0", "HostPort": "8443"},
                    {"HostIp": "::", "HostPort": "8443"},
                ],
            },
        })

        ports = DockerComposeContainersMatcher("docker")._parse_container_ports(network)

        self.assertEqual([(port.target, port.published, port.host_ip) for port in ports], [
            (80, None, None),
            (443, "8443", "0.0.0.0"),
            (443, "8443", "::"),
        ])

    def test_inspect_error_is_attached_to_container(self):
        payload = '{"ID":"one","Name":"app-1","Project":"demo","Service":"web","State":"running"}\n'
        process = subprocess.CompletedProcess([], 0, stdout=payload, stderr="")
        path = Path("docker-compose.yml").resolve()

        with patch("integrations.docker.compose.compose.subprocess.run", return_value=process):
            with patch("integrations.docker.docker.Docker.inspect", side_effect=ValueError("gone")):
                with patch("integrations.docker.docker.Docker.exec") as execute:
                    result = DockerComposeContainersMatcher("docker")([DockerComposeConfigMatch(path=path)])

        self.assertEqual(result[0].containers[0].error.message, "gone")
        execute.assert_not_called()

    def test_empty_result_and_errors(self):
        path = Path("docker-compose.yml").resolve()
        process = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        with patch("integrations.docker.compose.compose.subprocess.run", return_value=process):
            result = DockerComposeContainersMatcher("docker")([DockerComposeConfigMatch(path=path)])
        self.assertEqual(result[0].containers, [])
        self.assertIsNone(result[0].error)

        process = subprocess.CompletedProcess([], 1, stdout="", stderr="daemon unavailable")
        with patch("integrations.docker.compose.compose.subprocess.run", return_value=process):
            result = DockerComposeContainersMatcher("docker")([DockerComposeConfigMatch(path=path)])
        self.assertIn("daemon unavailable", result[0].error.message)


if __name__ == "__main__":
    unittest.main()
