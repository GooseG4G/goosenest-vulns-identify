import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.tasks.matches.models import MatchesTaskResult, DockerMatches
from workflow.tasks.reports import report_task
from workflow.tasks.secrets.models import SecretsTaskResult
from workflow.tasks.services import services_task
from pydantic import TypeAdapter
from workflow.tasks.services.settings import ServiceTaskSettings

service_settings_adapter = TypeAdapter(dict[str, ServiceTaskSettings])


class ServicesTaskTests(unittest.TestCase):
    def test_automatic_published_port_is_not_allowed_by_default(self):
        root = Path(".").resolve()
        compose = DockerComposeConfigMatch(services={"web": {"ports": [
            {"target": 80, "published": "0"},
        ]}})
        collected = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))

        result = services_task(collected, SecretsTaskResult(), service_settings_adapter.validate_python({"web": None}))

        self.assertEqual(result[0].compose[0].ports[0].published, "0")

    def test_single_published_port(self):
        root = Path(".").resolve()
        compose = DockerComposeConfigMatch(services={"web": {"ports": [
            {"target": 80, "published": "8080"},
        ]}})
        collected = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))

        result = services_task(collected, SecretsTaskResult(), service_settings_adapter.validate_python({"web": None}))

        self.assertEqual(result[0].compose[0].ports[0].published, "8080")

    def test_service_ports_and_secret_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            secret = root / "secrets" / "db_password"
            compose = DockerComposeConfigMatch(path=root / "docker-compose.yml", services={
                    "web": {
                        "environment": {"DB_PASSWORD": "value", "API_TOKEN": "value"},
                        "ports": [{"target": 80, "published": "80-81"}],
                        "volumes": [{
                            "type": "bind", "source": "./secrets",
                            "target": "/run/secrets", "read_only": False,
                        }],
                    },
                })
            collected = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))
            secrets = SecretsTaskResult(
                environment={"DB_PASSWORD", "API_TOKEN"},
                files={secret},
            )
            settings = service_settings_adapter.validate_python({"web": {
                "ports": [80],
                "secrets": {"environment": ["DB_PASSWORD"], "mounts": ["secrets/db_password"]},
            }})

            result = services_task(collected, secrets, settings)

            service = result[0].compose[0]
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
        compose = DockerComposeConfigMatch(services={"web": {"volumes": [{
            "type": "bind", "source": str(secret), "target": "/secret", "read_only": True,
        }]}})
        collected = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))

        result = services_task(collected, SecretsTaskResult(files={secret}), service_settings_adapter.validate_python({"web": None}))

        self.assertEqual(result[0].compose[0].secrets.access.mounts, {secret})
        self.assertEqual(result[0].compose[0].secrets.permissions.mounts, set())

    def test_unallowed_writable_secret_reports_both_findings(self):
        root = Path(".").resolve()
        secret = root / "secret.key"
        compose = DockerComposeConfigMatch(services={"web": {"volumes": [{
            "type": "bind", "source": str(secret), "target": "/secret", "read_only": False,
        }]}})
        collected = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))

        result = services_task(collected, SecretsTaskResult(files={secret}), service_settings_adapter.validate_python({"web": None}))

        service = result[0].compose[0]
        self.assertEqual(service.secrets.access.mounts, {secret})
        self.assertEqual(service.secrets.permissions.mounts, {secret})

        report = report_task([], services=result)
        self.assertIn("secret_mount**", report)
        self.assertIn("secret_mount_writable**", report)

    def test_allowed_read_only_secret_has_no_findings(self):
        root = Path(".").resolve()
        secret = root / "secret.key"
        compose = DockerComposeConfigMatch(services={"web": {"volumes": [{
            "type": "bind", "source": str(secret), "target": "/secret", "read_only": True,
        }]}})
        collected = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))
        settings = service_settings_adapter.validate_python({"web": {"secrets": {"mounts": ["secret.key"]}}})

        result = services_task(collected, SecretsTaskResult(files={secret}), settings)

        service = result[0].compose[0]
        self.assertEqual(service.secrets.access.mounts, set())
        self.assertEqual(service.secrets.permissions.mounts, set())

    def test_service_not_in_settings_is_skipped(self):
        compose = DockerComposeConfigMatch(services={"web": {"ports": [
            {"target": 80, "published": "8080"},
        ]}})
        collected = MatchesTaskResult(project=Path("."), docker=DockerMatches(compose={"configs": [compose]}))
        settings = service_settings_adapter.validate_python({"db": None})

        result = services_task(collected, SecretsTaskResult(), settings)

        self.assertEqual(result, [])

    def test_configured_service_collects_each_compose(self):
        compose_files = [
            DockerComposeConfigMatch(path="first.yml", services={
                "web": {"ports": [{"target": 80, "published": "8080"}]},
                "other": {"ports": [{"target": 80, "published": "9999"}]},
            }),
            DockerComposeConfigMatch(path="second.yml", services={
                "web": {"ports": [{"target": 80, "published": "8081"}]},
            }),
        ]
        collected = MatchesTaskResult(project=Path("."), docker=DockerMatches(compose={"configs": compose_files}))
        settings = service_settings_adapter.validate_python({"web": None, "missing": None})

        results = services_task(collected, SecretsTaskResult(), settings)

        self.assertEqual([result.name for result in results], ["web"])
        self.assertEqual([item.path for item in results[0].compose], [Path("first.yml"), Path("second.yml")])
        self.assertEqual([item.ports[0].published for item in results[0].compose], ["8080", "8081"])


if __name__ == "__main__":
    unittest.main()
