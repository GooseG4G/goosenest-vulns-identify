import tempfile
import unittest
from pathlib import Path

from app.integrations.scanner.secrets.files.files import get_secret_file_scanner


class SecretFileScannerTests(unittest.TestCase):
    def test_finds_candidates_by_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "public.crt").write_text("-----BEGIN CERTIFICATE-----\n", encoding="utf-8")
            (root / "bundle.pem").write_text("-----BEGIN PRIVATE KEY-----\nsecret\n", encoding="utf-8")
            (root / ".env").write_text("PASSWORD=secret\n", encoding="utf-8")
            (root / "ignored.key").write_text("ignored", encoding="utf-8")
            (root / "credentials.json").write_text("{}", encoding="utf-8")

            results = get_secret_file_scanner().exec(root, ignore=["ignored*"])
            files = {item.path.name: item for item in results}

            self.assertEqual(set(files), {"bundle.pem", "credentials.json"})
            self.assertNotIn("secret", str(files["bundle.pem"].model_dump()))

    def test_custom_patterns(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.conf").write_text("CUSTOM_MARKER\n", encoding="utf-8")
            (root / "token.txt").write_text("ordinary", encoding="utf-8")
            scanner = get_secret_file_scanner(
                match=["sample.conf"],
            )

            results = scanner.exec(root)

            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].path.name, "sample.conf")


if __name__ == "__main__":
    unittest.main()
