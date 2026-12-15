import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.integrations.scanner.scanner import Scanner


class ScannerTests(unittest.TestCase):
    def test_walk_filters_directories_and_files(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ("requirements.txt", "src/requirements.txt", "skip/requirements.txt", "src/ignore.txt"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()

            match = ["*.txt"]
            ignore = ["skip/", "src/ignore.txt"]

            files = list(Scanner()._walk_root(root, match, ignore))

            self.assertEqual(
                set(files),
                {root / "requirements.txt", root / "src/requirements.txt"},
            )


    def test_ignore_order_and_hidden_files(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in (".env", ".git/config", ".venv/secret.txt", "nginx/nginx.conf", "other.conf"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()

            match = ["*", "**/*"]
            ignore = [".git/", ".venv/", "*.conf", "!nginx/nginx.conf"]

            files = list(Scanner()._walk_root(root, match, ignore))

            self.assertEqual(
                {path.relative_to(root).as_posix() for path in files},
                {".env", "nginx/nginx.conf"},
            )

    def test_later_rule_reincludes_directory(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / ".venv" / "requirements.txt"
            path.parent.mkdir()
            path.touch()

            ignore = [".venv/", "!.venv/"]
            files = list(Scanner()._walk_root(root, ["requirements.txt"], ignore))

            self.assertEqual(files, [path])


if __name__ == "__main__":
    unittest.main()
