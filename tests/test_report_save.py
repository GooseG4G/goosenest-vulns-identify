import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from main import _save_report
from workflow.matchers.matchers import Matcher


class ReportSaveTests(unittest.TestCase):
    def test_saves_three_formats_with_common_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report = "# Отчёт\n\n<iframe>\n\n![image](file:///example)"
            path = _save_report(root, report)

            self.assertEqual(path.read_text(encoding="utf-8"), report)
            html = path.with_suffix(".html").read_text(encoding="utf-8")
            self.assertIn("<h1>Отчёт</h1>", html)
            self.assertNotIn("<iframe>", html)
            self.assertNotIn("<img", html)
            self.assertTrue(path.with_suffix(".pdf").read_bytes().startswith(b"%PDF-"))

    def test_same_second_replaces_all_formats(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            with patch("main.datetime") as clock, patch("main.render_pdf") as pdf:
                clock.now.return_value = datetime(2026, 12, 21, 14, 30, 45)
                pdf.side_effect = [b"first", b"second"]
                first = _save_report(root, "первый")
                second = _save_report(root, "второй")

            self.assertEqual(first, second)
            self.assertEqual(second.name, "report-2026-12-21_14-30-45.md")
            html = second.with_suffix(".html")
            pdf_path = second.with_suffix(".pdf")
            self.assertEqual(set((root / "reports").iterdir()), {second, html, pdf_path})
            self.assertEqual(second.read_text(encoding="utf-8"), "второй")
            self.assertIn("второй", html.read_text(encoding="utf-8"))
            self.assertEqual(pdf_path.read_bytes(), b"second")

    def test_different_seconds_keep_both_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            with patch("main.datetime") as clock:
                clock.now.side_effect = [
                    datetime(2026, 12, 21, 14, 30, 45),
                    datetime(2026, 12, 21, 14, 30, 46),
                ]
                first = _save_report(root, "первый")
                second = _save_report(root, "второй")

            self.assertNotEqual(first, second)
            for path in (first, second):
                for extension in (".md", ".html", ".pdf"):
                    self.assertTrue(path.with_suffix(extension).is_file())

    def test_reports_directory_is_excluded_from_walk(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _save_report(root, "example")
            (root / "source.py").write_text("example", encoding="utf-8")

            files = list(Matcher()._walk_root(root, ["*"], ["/reports/"]))

            self.assertEqual(files, [root / "source.py"])
