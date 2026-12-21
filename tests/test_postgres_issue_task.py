import unittest
from pathlib import Path

from workflow.tasks.issues.postgres import postgres_issue_task
from workflow.tasks.matches.models import MatchesTaskResult
from workflow.tasks.reports import report_task


class PostgresIssueTaskTests(unittest.TestCase):
    def test_config_and_container_are_checked_independently(self):
        root = Path(".").resolve()
        matches = MatchesTaskResult(
            project=root,
            docker={"compose": {
                "configs": [{
                    "path": "deploy/compose.yml",
                    "services": {"db": {
                        "image": "postgres:16",
                        "environment": {"POSTGRES_HOST_AUTH_METHOD": "scram-sha-256"},
                    }},
                }],
                "containers": [{
                    "path": root / "deploy" / "compose.yml",
                    "containers": [{
                        "container": {
                            "ID": "one", "Name": "db-1", "Project": "project",
                            "Service": "db", "State": "running",
                        },
                        "environment": {"POSTGRES_HOST_AUTH_METHOD": "trust"},
                    }],
                }],
            }},
        )

        results = postgres_issue_task(matches)

        self.assertEqual(len(results.issues), 1)
        self.assertEqual(len(results.issues[0].sources), 1)
        self.assertEqual(results.issues[0].sources[0][1].container.name, "db-1")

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

        self.assertEqual(len(results.issues), 1)
        self.assertEqual(len(results.issues[0].sources), 2)
        self.assertEqual(results.issues[0].sources[0][1].name, "db")
        self.assertEqual(results.issues[0].sources[1][1].container.name, "db-1")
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

        self.assertEqual(postgres_issue_task(matches).issues, [])
