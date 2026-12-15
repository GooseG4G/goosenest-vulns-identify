import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from integrations.scanner.docker.compose.models import DockerComposeScan
from integrations.scanner.docker.dockerfile.models import DockerfileScan
from integrations.scanner.requirements.models import RequirementsScan
from tasks.collect.models import CollectResult, DockerCollect
from tasks.issues.ports import ports_task
from tasks.issues.ports.settings import PortsSettings
from tasks.issues.versions import versions_task
from tasks.report.report import report_task


class IssueTests(unittest.TestCase):
    def test_versions_in_each_source(self):
        requirements = RequirementsScan(path="requirements.txt", packages=[
            {"name": "requests", "reference": "requests>=2", "pinned": False, "line": 1},
            {"name": "flask", "pinned": True},
            {"reference": "invalid", "pinned": None},
        ])
        dockerfile = DockerfileScan(path="Dockerfile", stages=[
            {"line": 1, "image": "python:latest"},
            {"line": 2, "image": "python:3.12"},
            {"line": 3, "image": "python@sha256:abc"},
        ], runs=[
            {"line": 4, "apt": {"packages": [{"name": "curl", "pinned": False}]}}
        ])
        compose = DockerComposeScan(path="docker-compose.yml", config={
            "services": {"db": {"image": "postgres"}, "web": {"image": "nginx:1.27"}}
        })
        collected = CollectResult(
            project=Path("."),
            requirements=[requirements],
            docker=DockerCollect(dockerfiles=[dockerfile], compose=[compose]),
        )

        results = versions_task(collected)

        self.assertEqual([item.type for item in results], [
            "requirement", "dockerfile_image", "dockerfile_apt", "compose_image",
        ])
        self.assertEqual(results[0].line, 1)
        self.assertEqual(results[-1].service, "db")

    def test_ports_are_checked_per_service_and_reported(self):
        compose = DockerComposeScan(path="docker-compose.yml", config={
            "services": {
                "web": {"ports": [
                    {"target": 80, "published": "8080", "protocol": "tcp"},
                    {"target": 81, "published": "9000-9001"},
                    {"target": 82},
                ]},
                "db": {"ports": [{"target": 5432, "published": "5432"}]},
            }
        })
        settings = PortsSettings.model_validate({"web": [8080, 9000], "db": [5432]})

        results = ports_task(DockerCollect(compose=[compose]), settings)

        self.assertEqual(len(results), 1)
        self.assertEqual((results[0].published, results[0].target, results[0].protocol), (9001, 81, "tcp"))
        self.assertEqual(results[0].service, "web")
        self.assertIn("Недостатки конфигурации", report_task([], issues=results))

    def test_empty_allowlist_rejects_published_port(self):
        compose = DockerComposeScan(config={"services": {
            "web": {"ports": [{"target": 80, "published": "8080"}]}
        }})
        results = ports_task(DockerCollect(compose=[compose]), PortsSettings.model_validate({"web": []}))
        self.assertEqual(len(results), 1)

    def test_service_without_allowlist_rejects_published_ports(self):
        compose = DockerComposeScan(config={"services": {
            "web": {"ports": [
                {"target": 80, "published": "80"},
                {"target": 443, "published": "443"},
                {"target": 8080, "published": "8080"},
            ]}
        }})
        results = ports_task(DockerCollect(compose=[compose]), PortsSettings())
        self.assertEqual([item.published for item in results], [80, 443, 8080])


if __name__ == "__main__":
    unittest.main()
