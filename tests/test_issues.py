import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch
from workflow.matchers.requirements.models import RequirementsMatch
from workflow.tasks.matches.models import MatchesTaskResult, DockerMatches
from workflow.tasks.packages.versions import package_versions_task
from workflow.tasks.images.versions import image_versions_task
from workflow.reports.reports import report_task


class IssueTests(unittest.TestCase):
    def test_versions_in_each_source(self):
        requirements = RequirementsMatch(path="requirements.txt", packages=[
            {"name": "requests", "reference": "requests>=2", "pinned": False, "line": 1},
            {"name": "flask", "pinned": True},
            {"reference": "invalid", "pinned": None},
        ])
        dockerfile = DockerfileMatch(path="Dockerfile", stages=[
            {"line": 1, "image": "python:latest"},
            {"line": 2, "image": "python:3.12"},
            {"line": 3, "image": "python@sha256:abc"},
        ], runs=[
            {"line": 4, "apt": {"packages": [{"name": "curl", "pinned": False}]}}
        ])
        compose = DockerComposeConfigMatch(path="docker-compose.yml", services={"db": {"image": "postgres"}, "web": {"image": "nginx:1.27"}})
        collected = MatchesTaskResult(
            project=Path("."),
            requirements=[requirements],
            docker=DockerMatches(dockerfiles=[dockerfile], compose={"configs": [compose]}),
        )

        packages = package_versions_task(collected)
        images = image_versions_task(collected)

        self.assertEqual([item.name for item in packages], ["requests", "curl"])
        self.assertEqual([item.name for item in images], ["python", "postgres"])
        self.assertEqual(packages[0].sources[0][-1].line, 1)
        self.assertEqual(images[-1].sources[0][1].name, "db")

    def test_versions_group_sources_and_distinguish_managers(self):
        requirements = RequirementsMatch(path="requirements.txt", packages=[
            {"name": "curl", "reference": "curl>=1", "pinned": False, "line": 2},
        ])
        dockerfile = DockerfileMatch(path="Dockerfile", stages=[
            {"line": 1, "image": "python:latest"},
        ], runs=[{"line": 3,
            "pip": {"packages": [{"name": "curl", "reference": "curl", "pinned": False}]},
            "apt": {"packages": [{"name": "curl", "reference": "curl", "pinned": False}]},
        }])
        compose = DockerComposeConfigMatch(path="compose.yml", services={
            "web": {"image": "python"},
        })
        collected = MatchesTaskResult(project=Path("."), requirements=[requirements],
            docker=DockerMatches(dockerfiles=[dockerfile], compose={"configs": [compose]}))

        packages = package_versions_task(collected)
        images = image_versions_task(collected)
        pip = next(item for item in packages if item.name == "curl" and item.manager == "pip")
        apt = next(item for item in packages if item.name == "curl" and item.manager == "apt")
        image = next(item for item in images if item.name == "python")

        self.assertEqual([type(source[0]).__name__ for source in pip.sources], ["RequirementsMatch", "DockerfileMatch"])
        self.assertEqual(len(apt.sources), 1)
        self.assertEqual([type(source[0]).__name__ for source in image.sources], ["DockerfileMatch", "DockerComposeConfigMatch"])
        self.assertEqual(image.sources[1][1].name, "web")
        self.assertIs(image.sources[1][0], compose)
        report = report_task([*packages, *images])
        self.assertIn("requirements.txt:2", report)
        self.assertIn("- Dockerfile:1 – python:latest", report)
        self.assertIn("- compose.yml, сервис web – образ python", report)

    def test_image_report_rejects_invalid_source(self):
        from workflow.tasks.images.versions.models import ImageVersionResult

        image = ImageVersionResult(name="python", sources=[(DockerfileMatch(),)])

        with self.assertRaises(ValueError):
            report_task([image])


if __name__ == "__main__":
    unittest.main()
