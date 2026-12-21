import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from main import _save_report
from workflow.matchers.matchers import Matcher


class ReportSaveTests(unittest.TestCase):
    def test_saves_reports_without_overwriting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            with patch("main.datetime") as clock:
                clock.now.return_value = datetime(2026, 12, 21, 14, 30, 45)
                first = _save_report(root, "первый")
                second = _save_report(root, "второй")

            self.assertEqual(first.name, "report-2026-12-21_14-30-45.md")
            self.assertEqual(second.name, "report-2026-12-21_14-30-45-1.md")
            self.assertEqual(first.read_text(encoding="utf-8"), "первый")
            self.assertEqual(second.read_text(encoding="utf-8"), "второй")

    def test_reports_directory_is_excluded_from_walk(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _save_report(root, "example")
            (root / "source.py").write_text("example", encoding="utf-8")

            files = list(Matcher()._walk_root(root, ["*"], ["/reports/"]))

            self.assertEqual(files, [root / "source.py"])
