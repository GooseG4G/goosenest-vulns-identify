import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.secrets.content.models import SecretMatchContent, SecretsContentMatch
from workflow.matchers.secrets.files.models import SecretFileMatch
from workflow.tasks.matches.models import MatchesTaskResult, DockerMatches, SecretMatches
from workflow.secrets.environment import get_secret_environment
from workflow.secrets.files import get_secret_files
from workflow.secrets.environment.settings import SecretSettingsEnvironment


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
        settings = SecretSettingsEnvironment(
            match=["*PASSWORD*", "*TOKEN*"],
            ignore=["*TOKEN_FILE*"],
        )

        environment = get_secret_environment(collected.docker.compose, settings)
        files = get_secret_files(collected.secrets.content, collected.secrets.files)

        self.assertEqual(environment, {"DB_PASSWORD", "API_TOKEN"})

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
        settings = SecretSettingsEnvironment(
            match=["*PASSWORD*", "*TOKEN*"],
            ignore=["*PASSWORD_FILE*"],
        )

        environment = get_secret_environment(collected.docker.compose, settings)
        files = get_secret_files(collected.secrets.content, collected.secrets.files)

        self.assertEqual(environment, {"DB_PASSWORD", "API_TOKEN"})
        self.assertEqual(files, {Path("secret.key").resolve()})


if __name__ == "__main__":
    unittest.main()
