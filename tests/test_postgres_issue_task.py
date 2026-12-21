import unittest
from pathlib import Path

from workflow.tasks.issues.postgres import postgres_issue_task
from workflow.tasks.matches.models import MatchesTaskResult
from workflow.tasks.reports import report_task


class PostgresIssueTaskTests(unittest.TestCase):
    def test_checks_compose_and_matching_containers(self):
        path = Path("docker-compose.yml").resolve()
        container = {
            "ID": "one",
            "Name": "db-1",
            "Project": "project",
            "Service": "db",
            "State": "running",
        }

        matches = MatchesTaskResult(
            project=path.parent,
            docker={"compose": {
                "configs": [{
                    "path": path,
                    "services": {
                        "db": {
                            "image": "postgres:16",
                            "environment": {"POSTGRES_HOST_AUTH_METHOD": "trust"},
                        },
                        "other": {
                            "image": "redis:7",
                            "environment": {"POSTGRES_HOST_AUTH_METHOD": "trust"},
                        },
                    },
                }],
                "containers": [{
                    "path": path,
                    "containers": [{
                        "container": container,
                        "environment": {"POSTGRES_HOST_AUTH_METHOD": "trust"},
                    }],
                }],
            }},
        )

        results = postgres_issue_task(matches)

        self.assertEqual(
            [(item.service, item.container) for item in results],
            [("db", None), ("db", "db-1")],
        )
        report = report_task([], postgres_issues=results)
        self.assertIn("POSTGRES_HOST_AUTH_METHOD=trust", report)
        self.assertIn("container: db-1", report)

    def test_skips_other_compose_and_failed_matches(self):
        path = Path("docker-compose.yml").resolve()
        container = {
            "ID": "one",
            "Name": "db-1",
            "Project": "project",
            "Service": "db",
            "State": "running",
        }

        matches = MatchesTaskResult(
            project=path.parent,
            docker={"compose": {
                "configs": [{
                    "path": path,
                    "services": {"db": {"image": "postgres:16"}},
                }],
                "containers": [
                    {
                        "path": path.parent / "other.yml",
                        "containers": [{
                            "container": container,
                            "environment": {"POSTGRES_HOST_AUTH_METHOD": "trust"},
                        }],
                    },
                    {
                        "path": path,
                        "containers": [{
                            "container": container,
                            "error": {"type": "Error", "message": "failed"},
                            "environment": {"POSTGRES_HOST_AUTH_METHOD": "trust"},
                        }],
                    },
                ],
            }},
        )

        self.assertEqual(postgres_issue_task(matches), [])
