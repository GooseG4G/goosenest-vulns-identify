import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from matchers.docker.compose.models import DockerComposeMatch
from tasks.matches.models import MatchesTaskResult, DockerCollect
from tasks.report import report_task
from tasks.secrets.models import SecretsTaskResult
from tasks.services import services_task
from tasks.services.settings import ServicesTaskSettings


class ServicesTaskTests(unittest.TestCase):
    def test_automatic_published_port_is_not_allowed_by_default(self):
        root = Path(".").resolve()
        compose = DockerComposeMatch(config={"services": {"web": {"ports": [
            {"target": 80, "published": "0"},
        ]}}})
        collected = MatchesTaskResult(project=root, docker=DockerCollect(compose=[compose]))

        result = services_task(collected, SecretsTaskResult(), ServicesTaskSettings.model_validate({"web": None}))

        self.assertEqual(result[0].services[0].ports[0].published, "0")

    def test_single_published_port(self):
        root = Path(".").resolve()
        compose = DockerComposeMatch(config={"services": {"web": {"ports": [
            {"target": 80, "published": "8080"},
        ]}}})
        collected = MatchesTaskResult(project=root, docker=DockerCollect(compose=[compose]))

        result = services_task(collected, SecretsTaskResult(), ServicesTaskSettings.model_validate({"web": None}))

        self.assertEqual(result[0].services[0].ports[0].published, "8080")

    def test_service_ports_and_secret_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            secret = root / "secrets" / "db_password"
            compose = DockerComposeMatch(path=root / "docker-compose.yml", config={
                "services": {
                    "web": {
                        "environment": {"DB_PASSWORD": "value", "API_TOKEN": "value"},
                        "ports": [{"target": 80, "published": "80-81"}],
                        "volumes": [{
                            "type": "bind", "source": "./secrets",
                            "target": "/run/secrets", "read_only": False,
                        }],
                    },
                },
            })
            collected = MatchesTaskResult(project=root, docker=DockerCollect(compose=[compose]))
            secrets = SecretsTaskResult(
                environment={"DB_PASSWORD", "API_TOKEN"},
                files={secret},
            )
            settings = ServicesTaskSettings.model_validate({"web": {
                "ports": [80],
                "secrets": {"environment": ["DB_PASSWORD"], "mounts": ["secrets/db_password"]},
            }})

            result = services_task(collected, secrets, settings)

            service = result[0].services[0]
            self.assertEqual([port.published for port in service.ports], ["81"])
            self.assertEqual(service.secrets.access.environment, {"API_TOKEN"})
            self.assertEqual(service.secrets.permissions.mounts, {secret})
            self.assertEqual(service.secrets.access.mounts, set())
            report = report_task([], services=result)
            self.assertIn("81:80/tcp", report)
            self.assertIn("API_TOKEN", report)
            self.assertNotIn("value", report)

    def test_unallowed_read_only_secret_mount(self):
        root = Path(".").resolve()
        secret = root / "secret.key"
        compose = DockerComposeMatch(config={"services": {"web": {"volumes": [{
            "type": "bind", "source": str(secret), "target": "/secret", "read_only": True,
        }]}}})
        collected = MatchesTaskResult(project=root, docker=DockerCollect(compose=[compose]))

        result = services_task(collected, SecretsTaskResult(files={secret}), ServicesTaskSettings.model_validate({"web": None}))

        self.assertEqual(result[0].services[0].secrets.access.mounts, {secret})
        self.assertEqual(result[0].services[0].secrets.permissions.mounts, set())

    def test_unallowed_writable_secret_reports_both_findings(self):
        root = Path(".").resolve()
        secret = root / "secret.key"
        compose = DockerComposeMatch(config={"services": {"web": {"volumes": [{
            "type": "bind", "source": str(secret), "target": "/secret", "read_only": False,
        }]}}})
        collected = MatchesTaskResult(project=root, docker=DockerCollect(compose=[compose]))

        result = services_task(collected, SecretsTaskResult(files={secret}), ServicesTaskSettings.model_validate({"web": None}))

        service = result[0].services[0]
        self.assertEqual(service.secrets.access.mounts, {secret})
        self.assertEqual(service.secrets.permissions.mounts, {secret})

        report = report_task([], services=result)
        self.assertIn("secret_mount**", report)
        self.assertIn("secret_mount_writable**", report)

    def test_allowed_read_only_secret_has_no_findings(self):
        root = Path(".").resolve()
        secret = root / "secret.key"
        compose = DockerComposeMatch(config={"services": {"web": {"volumes": [{
            "type": "bind", "source": str(secret), "target": "/secret", "read_only": True,
        }]}}})
        collected = MatchesTaskResult(project=root, docker=DockerCollect(compose=[compose]))
        settings = ServicesTaskSettings.model_validate({"web": {"secrets": {"mounts": ["secret.key"]}}})

        result = services_task(collected, SecretsTaskResult(files={secret}), settings)

        service = result[0].services[0]
        self.assertEqual(service.secrets.access.mounts, set())
        self.assertEqual(service.secrets.permissions.mounts, set())

    def test_service_not_in_settings_is_skipped(self):
        compose = DockerComposeMatch(config={"services": {"web": {"ports": [
            {"target": 80, "published": "8080"},
        ]}}})
        collected = MatchesTaskResult(project=Path("."), docker=DockerCollect(compose=[compose]))
        settings = ServicesTaskSettings.model_validate({"db": None})

        result = services_task(collected, SecretsTaskResult(), settings)

        self.assertEqual(result[0].services, [])


if __name__ == "__main__":
    unittest.main()
