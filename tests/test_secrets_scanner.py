import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from workflow.matchers.secrets.content.content import get_secret_content_matcher


class SecretsMatcherTests(unittest.TestCase):
    def test_finds_secrets_and_preserves_source_line(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text(
                "name = 'app'\nDATABASE_PASSWORD = 'example-value-123'\n",
                encoding="utf-8",
            )
            (root / "excluded.py").write_text("PASSWORD='other-value'\n", encoding="utf-8")
            (root / ".env").write_text("PASSWORD=env-value\n", encoding="utf-8")

            results = get_secret_content_matcher().exec(root, ignore=["excluded.py"])

            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].path.name, "app.py")
            self.assertEqual(results[0].matches[0].line, 2)
            self.assertEqual(results[0].matches[0].reference, "DATABASE_PASSWORD = 'example-value-123'")
            self.assertEqual(results[0].matches[0].type, "Secret Keyword")

    def test_file_type_changes_assignment_detection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "config.yaml").write_text("PASSWORD: config.password\n", encoding="utf-8")
            (root / "app.py").write_text("PASSWORD = config.password\n", encoding="utf-8")

            results = get_secret_content_matcher().exec(root)

            self.assertEqual([result.path.name for result in results], ["config.yaml"])
            self.assertEqual(results[0].matches[0].reference, "PASSWORD: config.password")

    def test_unlisted_detector_type_is_none(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "config.txt").write_text("example\n", encoding="utf-8")
            finding = SimpleNamespace(line_number=1, type="AWS Access Key")

            with patch("workflow.matchers.secrets.content.content.SecretsCollection") as collection:
                collection.return_value.__iter__.return_value = iter([("config.txt", finding)])
                results = get_secret_content_matcher().exec(root)

            self.assertIsNone(results[0].matches[0].type)

    def test_duplicate_secret_in_same_file_is_combined(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "app.py").write_text(
                'PASSWORD = "same-value-123"\nDB_PASSWORD = "same-value-123"\n',
                encoding="utf-8",
            )

            results = get_secret_content_matcher().exec(root)

            self.assertEqual(len(results[0].matches), 1)
            self.assertEqual(results[0].matches[0].line, 1)

    def test_read_error_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "config.txt").touch()
            with patch.object(Path, "open", side_effect=PermissionError("denied")):
                results = get_secret_content_matcher().exec(root)
            self.assertEqual(results[0].error.type, "PermissionError")


if __name__ == "__main__":
    unittest.main()
