import re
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

            include = [re.compile(r"\.txt$")]
            exclude = [re.compile(r"^skip$"), re.compile(r"^src/ignore\.txt$")]

            files = list(Scanner()._walk_root(root, include, exclude))

            self.assertEqual(
                set(files),
                {root / "requirements.txt", root / "src/requirements.txt"},
            )


if __name__ == "__main__":
    unittest.main()
