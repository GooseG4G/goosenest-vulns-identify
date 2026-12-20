import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.compose.models import DockerComposeMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch
from workflow.matchers.requirements.models import RequirementsMatch
from workflow.tasks.matches.models import MatchesTaskResult, DockerCollect
from workflow.tasks.versions.packages import package_versions_task
from workflow.tasks.versions.images import image_versions_task
from workflow.tasks.reports.reports import report_task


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
        compose = DockerComposeMatch(path="docker-compose.yml", config={
            "services": {"db": {"image": "postgres"}, "web": {"image": "nginx:1.27"}}
        })
        collected = MatchesTaskResult(
            project=Path("."),
            requirements=[requirements],
            docker=DockerCollect(dockerfiles=[dockerfile], compose=[compose]),
        )

        packages = package_versions_task(collected)
        images = image_versions_task(collected)

        self.assertEqual([item.name for item in packages], ["requests", "curl"])
        self.assertEqual([item.name for item in images], ["python", "postgres"])
        self.assertEqual(packages[0].sources[0].line, 1)
        self.assertEqual(images[-1].sources[0].service, "db")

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
        compose = DockerComposeMatch(path="compose.yml", config={"services": {
            "web": {"image": "python"},
        }})
        collected = MatchesTaskResult(project=Path("."), requirements=[requirements],
            docker=DockerCollect(dockerfiles=[dockerfile], compose=[compose]))

        packages = package_versions_task(collected)
        images = image_versions_task(collected)
        pip = next(item for item in packages if item.name == "curl" and item.manager == "pip")
        apt = next(item for item in packages if item.name == "curl" and item.manager == "apt")
        image = next(item for item in images if item.name == "python")

        self.assertEqual([source.type for source in pip.sources], ["requirements", "dockerfile"])
        self.assertEqual(len(apt.sources), 1)
        self.assertEqual([source.type for source in image.sources], ["dockerfile", "compose"])
        for result in [*packages, *images]:
            restored = type(result).model_validate(result.model_dump(mode="json"))
            self.assertEqual([type(source) for source in restored.sources], [type(source) for source in result.sources])
        self.assertIn("requirements.txt:2", report_task([], package_versions=packages, image_versions=images))


if __name__ == "__main__":
    unittest.main()
