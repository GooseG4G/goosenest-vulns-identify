import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from matchers.docker.compose.models import DockerComposeMatch
from matchers.docker.dockerfile.models import DockerfileMatch
from matchers.requirements.models import RequirementsMatch
from tasks.matches.models import MatchesTaskResult, DockerCollect
from tasks.versions import versions_task
from tasks.report.report import report_task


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

        results = versions_task(collected)

        self.assertEqual([item.type for item in results], [
            "requirement", "dockerfile_image", "dockerfile_apt", "compose_image",
        ])
        self.assertEqual(results[0].line, 1)
        self.assertEqual(results[-1].service, "db")


if __name__ == "__main__":
    unittest.main()
