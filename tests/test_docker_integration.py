import subprocess
import unittest
from unittest.mock import patch

from integrations.docker import Docker
from integrations.docker.enums import DockerContainerState, DockerMountType
from integrations.docker.models import DockerContainerMount


class DockerIntegrationTests(unittest.TestCase):
    def test_ps_parses_json_lines(self):
        output = (
            '{"ID":"one","Names":"web-1","State":"running"}\n'
            '{"ID":"two","Names":"db-1","State":"running"}\n'
        )
        process = subprocess.CompletedProcess([], 0, stdout=output, stderr="")

        with patch("integrations.docker.docker.subprocess.run", return_value=process) as run:
            docker = Docker(binary="docker-test")
            containers = docker.ps()

        self.assertEqual(docker.binary, "docker-test")
        self.assertEqual([container.name for container in containers], ["web-1", "db-1"])
        self.assertEqual(containers[0].state, DockerContainerState.RUNNING)
        self.assertEqual(run.call_args.args[0], ["docker-test", "ps", "--format", "json", "--no-trunc"])

    def test_exec_and_run_use_expected_commands(self):
        process = subprocess.CompletedProcess([], 0, stdout="output", stderr="")

        with patch("integrations.docker.docker.subprocess.run", return_value=process) as run:
            docker = Docker(binary="docker-test")
            self.assertEqual(docker.exec("container-id", "python", "-V"), "output")
            self.assertEqual(docker.run("image:tag", "python", "-V"), "output")

        self.assertEqual(run.call_args_list[0].args[0], ["docker-test", "exec", "container-id", "python", "-V"])
        self.assertEqual(run.call_args_list[1].args[0], ["docker-test", "run", "--rm", "--network=none", "image:tag", "python", "-V"])

    def test_inspect_parses_container_configuration(self):
        output = (
            '{"Id":"container-id","Image":"sha256:abc",'
            '"Config":{"Image":"app:latest","Env":["KEY=value"]},'
            '"Mounts":[],"NetworkSettings":{"Ports":{}}}'
        )
        process = subprocess.CompletedProcess([], 0, stdout=output, stderr="")

        with patch("integrations.docker.docker.subprocess.run", return_value=process) as run:
            result = Docker().inspect("container-id")

        self.assertEqual(result.config.image, "app:latest")
        self.assertEqual(result.config.environment, ["KEY=value"])
        self.assertEqual(run.call_args.args[0], [
            "docker", "inspect", "--format", "{{json .}}", "container-id",
        ])

    def test_mount_type_is_validated(self):
        mount = DockerContainerMount.model_validate({
            "Type": "bind",
            "Source": "/host",
            "Destination": "/container",
            "RW": False,
        })

        self.assertIs(mount.type, DockerMountType.BIND)

    def test_failed_command_reports_error(self):
        process = subprocess.CompletedProcess([], 1, stdout="", stderr="daemon unavailable")

        with patch("integrations.docker.docker.subprocess.run", return_value=process):
            with self.assertRaisesRegex(ValueError, "daemon unavailable"):
                Docker(binary="docker").ps()


if __name__ == "__main__":
    unittest.main()
