import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.secrets.content.models import SecretMatchContent, SecretsContentMatch
from workflow.matchers.secrets.files.models import SecretFileMatch
from workflow.tasks.matches.models import MatchesTaskResult, DockerMatches, SecretMatches
from workflow.reports import report_task
from dataclasses import dataclass, field
from unittest.mock import patch

from workflow.secrets.environment.settings import SecretSettingsEnvironment
from workflow.tasks.services import services_task as run_services_task
from pydantic import TypeAdapter
from workflow.tasks.services.settings import ServiceTaskSettings

service_settings_adapter = TypeAdapter(dict[str, ServiceTaskSettings])


@dataclass
class SecretsTaskResult:
    environment: set = field(default_factory=set)
    files: set = field(default_factory=set)


def services_task(matches, secrets, settings):
    with patch("workflow.tasks.services.services.get_secret_environment", return_value=secrets.environment):
        with patch("workflow.tasks.services.services.get_secret_files", return_value=secrets.files):
            return run_services_task(matches, settings, SecretSettingsEnvironment())


class ServicesTaskTests(unittest.TestCase):
    def test_collects_secret_data_from_matches(self):
        root = Path(".").resolve()
        secret = root / "credentials.json"
        compose = DockerComposeConfigMatch(services={"web": {
            "environment": {"API_TOKEN": "value"},
            "volumes": [{"type": "bind", "source": str(secret), "target": "/secret", "read_only": False}],
        }})
        matches = MatchesTaskResult(
            project=root,
            docker=DockerMatches(compose={"configs": [compose]}),
            secrets=SecretMatches(
                files=[SecretFileMatch(path=secret)],
                content=[SecretsContentMatch(path=secret, matches=[SecretMatchContent(line=1)])],
            ),
        )
        settings = service_settings_adapter.validate_python({"web": None})

        result = run_services_task(matches, settings, SecretSettingsEnvironment(match=["*TOKEN*"]))

        access = result[0].violations[0].secrets.access
        self.assertEqual(access.environment, {"API_TOKEN"})
        self.assertEqual(access.mounts, {secret})

    def test_relative_compose_path_uses_project_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            secret = root / "deploy" / "secret.key"
            compose = DockerComposeConfigMatch(path="deploy/compose.yml", services={
                "web": {"volumes": [{
                    "type": "bind", "source": "./secret.key",
                    "target": "/secret", "read_only": False,
                }]},
            })
            matches = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))
            settings = service_settings_adapter.validate_python({"web": None})

            results = services_task(matches, SecretsTaskResult(files={secret}), settings)

            self.assertEqual(results[0].violations[0].secrets.access.mounts, {secret})
            self.assertEqual(results[0].violations[0].secrets.permissions.mounts, {secret})

    def test_container_without_config_has_separate_compose_result(self):
        container = {
            "ID": "one", "Name": "web-1", "Project": "demo",
            "Service": "web", "State": "running",
        }
        matches = MatchesTaskResult(project=Path("."), docker=DockerMatches(compose={
            "configs": [{"path": "first.yml", "services": {"web": {}}}],
            "containers": [{"path": "second.yml", "containers": [{"container": container}]}],
        }))
        settings = service_settings_adapter.validate_python({"web": None})

        results = services_task(matches, SecretsTaskResult(), settings)

        self.assertEqual([item.source[0].path for item in results[0].violations], [Path("first.yml"), Path("second.yml")])
        self.assertEqual(results[0].violations[1].source[1].container.name, "web-1")

    def test_container_checks_are_separate_from_compose(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            secret = root / "secret.key"
            path = root / "compose.yml"
            container = {
                "ID": "one", "Name": "web-1", "Project": "demo",
                "Service": "web", "State": "running",
            }
            matches = MatchesTaskResult(project=root, docker=DockerMatches(compose={
                "configs": [{"path": path, "services": {"web": {"ports": [
                    {"target": 80, "published": "8080"},
                ]}}}],
                "containers": [{"path": path, "containers": [
                    {"container": container, "environment": {"API_TOKEN": "secret"},
                     "ports": [{"target": 80, "published": "8081"}],
                     "mounts": [{"type": "bind", "source": str(secret),
                                 "target": "/secret", "read_only": False}]},
                    {"container": {**container, "ID": "two", "Name": "web-2"},
                     "ports": [{"target": 80, "published": "8082"}]},
                    {"container": container, "error": {"type": "Error", "message": "failed"}},
                ]}],
            }))
            secrets = SecretsTaskResult(environment={"API_TOKEN"}, files={secret})
            settings = service_settings_adapter.validate_python({"web": None})

            results = services_task(matches, secrets, settings)

            self.assertEqual(len(results), 1)
            checks = results[0].violations
            self.assertEqual([check.ports[0].published for check in checks], ["8080", "8081", "8082"])
            self.assertEqual(checks[1].secrets.access.environment, {"API_TOKEN"})
            self.assertEqual(checks[1].secrets.access.mounts, {secret})
            self.assertEqual(checks[1].secrets.permissions.mounts, {secret})
            self.assertEqual(checks[1].source[1].container.name, "web-1")
            report = report_task(results)
            self.assertIn("Контейнер: web-1", report)
            self.assertIn("Контейнер: web-2", report)
            self.assertNotIn("secret_environment**: secret", report)

    def test_automatic_published_port_is_not_allowed_by_default(self):
        root = Path(".").resolve()
        compose = DockerComposeConfigMatch(services={"web": {"ports": [
            {"target": 80, "published": "0"},
        ]}})
        collected = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))

        result = services_task(collected, SecretsTaskResult(), service_settings_adapter.validate_python({"web": None}))

        self.assertEqual(result[0].violations[0].ports[0].published, "0")

    def test_single_published_port(self):
        root = Path(".").resolve()
        compose = DockerComposeConfigMatch(services={"web": {"ports": [
            {"target": 80, "published": "8080"},
        ]}})
        collected = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))

        result = services_task(collected, SecretsTaskResult(), service_settings_adapter.validate_python({"web": None}))

        self.assertEqual(result[0].violations[0].ports[0].published, "8080")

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

            service = result[0].violations[0]
            self.assertEqual([port.published for port in service.ports], ["81"])
            self.assertEqual(service.secrets.access.environment, {"API_TOKEN"})
            self.assertEqual(service.secrets.permissions.mounts, {secret})
            self.assertEqual(service.secrets.access.mounts, set())
            report = report_task(result)
            self.assertIn("порт 81/tcp", report)
            self.assertIn("Порт контейнера: 80", report)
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

        self.assertEqual(result[0].violations[0].secrets.access.mounts, {secret})
        self.assertEqual(result[0].violations[0].secrets.permissions.mounts, set())

    def test_unallowed_writable_secret_reports_both_findings(self):
        root = Path(".").resolve()
        secret = root / "secret.key"
        compose = DockerComposeConfigMatch(services={"web": {"volumes": [{
            "type": "bind", "source": str(secret), "target": "/secret", "read_only": False,
        }]}})
        collected = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))

        result = services_task(collected, SecretsTaskResult(files={secret}), service_settings_adapter.validate_python({"web": None}))

        service = result[0].violations[0]
        self.assertEqual(service.secrets.access.mounts, {secret})
        self.assertEqual(service.secrets.permissions.mounts, {secret})

        report = report_task(result)
        self.assertIn("Не разрешено монтирование файла", report)
        self.assertIn("смонтирован с доступом на запись", report)

    def test_allowed_read_only_secret_has_no_findings(self):
        root = Path(".").resolve()
        secret = root / "secret.key"
        compose = DockerComposeConfigMatch(services={"web": {"volumes": [{
            "type": "bind", "source": str(secret), "target": "/secret", "read_only": True,
        }]}})
        collected = MatchesTaskResult(project=root, docker=DockerMatches(compose={"configs": [compose]}))
        settings = service_settings_adapter.validate_python({"web": {"secrets": {"mounts": ["secret.key"]}}})

        result = services_task(collected, SecretsTaskResult(files={secret}), settings)

        service = result[0].violations[0]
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
        self.assertEqual([item.source[0].path for item in results[0].violations], [Path("first.yml"), Path("second.yml")])
        self.assertEqual([item.ports[0].published for item in results[0].violations], ["8080", "8081"])


if __name__ == "__main__":
    unittest.main()
