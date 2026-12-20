import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.secrets.content.models import SecretMatchContent, SecretsContentMatch
from workflow.matchers.secrets.files.models import SecretFileMatch
from workflow.tasks.matches.models import MatchesTaskResult, DockerMatches, SecretMatches
from workflow.tasks.secrets import secrets_task
from workflow.tasks.secrets.settings import SecretsTaskSettingsEnvironment


class SecretsTaskTests(unittest.TestCase):
    def test_collects_container_variables_and_skips_errors(self):
        error = {"type": "ValueError", "message": "failed"}
        container = {
            "ID": "one", "Name": "web-1", "Project": "demo",
            "Service": "web", "State": "running",
        }
        collected = MatchesTaskResult(
            project=Path("."),
            docker=DockerMatches(compose={
                "configs": [{"services": {"web": {"environment": {"DB_PASSWORD": "value"}}}}],
                "containers": [
                    {"containers": [
                        {"container": container, "environment": {
                            "DB_PASSWORD": "other", "API_TOKEN": "value",
                            "TOKEN_FILE": "ignored", "NORMAL": "value",
                        }},
                        {"container": container, "error": error, "environment": {"FAILED_TOKEN": "value"}},
                        {"environment": {"MISSING_TOKEN": "value"}},
                    ]},
                    {"error": error, "containers": [
                        {"container": container, "environment": {"COMPOSE_TOKEN": "value"}},
                    ]},
                ],
            }),
        )
        settings = SecretsTaskSettingsEnvironment(
            match=["*PASSWORD*", "*TOKEN*"],
            ignore=["*TOKEN_FILE*"],
        )

        result = secrets_task(collected, settings)

        self.assertEqual(result.environment, {"DB_PASSWORD", "API_TOKEN"})

    def test_collects_names_and_files_with_matching_content(self):
        compose = DockerComposeConfigMatch(services={
            "web": {"environment": {"DB_PASSWORD": "value", "PASSWORD_FILE": "file"}},
            "worker": {"environment": {"DB_PASSWORD": "value", "API_TOKEN": "value"}},
        })
        collected = MatchesTaskResult(
            project=Path("."),
            docker=DockerMatches(compose={"configs": [compose]}),
            secrets=SecretMatches(
                files=[SecretFileMatch(path="secret.key"), SecretFileMatch(path="empty.key")],
                content=[SecretsContentMatch(path="secret.key", matches=[SecretMatchContent(line=1)])],
            ),
        )
        settings = SecretsTaskSettingsEnvironment(
            match=["*PASSWORD*", "*TOKEN*"],
            ignore=["*PASSWORD_FILE*"],
        )

        result = secrets_task(collected, settings)

        self.assertEqual(result.environment, {"DB_PASSWORD", "API_TOKEN"})
        self.assertEqual(result.files, {Path("secret.key").resolve()})


if __name__ == "__main__":
    unittest.main()
