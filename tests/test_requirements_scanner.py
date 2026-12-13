import json
import os
import re
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from integrations.scanner.requirements.requirements import RequirementsScanner
from integrations.scanner.requirements.requirements import get_requirements_scanner
from integrations.scanner.requirements.settings import RequirementsSettings, get_requirements_settings


class RequirementsScannerTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.scanner = RequirementsScanner(RequirementsSettings(
            _env_file=None, REQUIREMENT_INCLUDE=[r"(^|[\\/])requirements\.txt$"],
        ))

    def write(self, text, name="requirements.txt", encoding="utf-8"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding=encoding)
        return path

    def test_version_operators(self):
        cases = [
            ("==1.2.3", "1.2.3"), ("===custom", "custom"),
            ("===custom*version", "custom*version"),
            ("==1.2.*", None), (">=1", None), ("<=2", None),
            (">1", None), ("<2", None), ("!=1", None),
            ("~=1.2", None), ("", None),
            ("==1.2,>=1,<2", "1.2"), ("==1.2rc1", "1.2rc1"),
        ]
        for constraint, version in cases:
            with self.subTest(constraint=constraint):
                self.write("example" + constraint)
                package = self.scanner.exec(self.root)[0].packages[0]
                self.assertIsNone(package.error)
                self.assertEqual(package.version, version)
                self.assertEqual(package.pinned, version is not None)
                self.assertEqual(package.name, "example")

    def test_reference_preserves_original_line(self):
        self.write("  requests==2.0  # note\n  invalid requirement !  # note\n")
        packages = self.scanner.exec(self.root)[0].packages
        self.assertEqual(packages[0].reference, "  requests==2.0  # note")
        self.assertEqual(packages[1].reference, "  invalid requirement !  # note")
        self.assertIsNone(packages[0].error)
        self.assertIsNotNone(packages[1].error)

    def test_comments_bom_and_line_numbers(self):
        self.write("# heading\n\nrequests==2.32.3 # note\nflask\n", encoding="utf-8-sig")
        packages = self.scanner.exec(self.root)[0].packages
        self.assertEqual([p.line for p in packages], [3, 4])
        self.assertEqual(packages[0].version, "2.32.3")
        self.assertEqual(packages[1].specifier, [])

    def test_recursive_discovery(self):
        self.write("a", "requirements.txt")
        self.write("b", "sub/requirements.txt")
        self.write("ignored", "not-requirements.txt")
        self.write("ignored", "requirements.txt.bak")
        (self.root / "directory" / "requirements.txt").mkdir(parents=True)
        results = self.scanner.exec(self.root)
        self.assertEqual([r.path.relative_to(self.root).as_posix() for r in results],
                         ["requirements.txt", "sub/requirements.txt"])
        self.assertTrue(all(r.path.is_absolute() for r in results))

    def test_bad_lines_do_not_stop_file(self):
        self.write("a==1\n-r other.txt\nb==1,!=1\nc @ https://example.com/c.whl\nd>=2\n")
        result = self.scanner.exec(self.root)[0]
        self.assertIsNone(result.error)
        self.assertEqual(len(result.packages), 5)
        self.assertIsNone(result.packages[0].error)
        for package in result.packages[1:4]:
            self.assertIsNotNone(package.error)
            self.assertIsNone(package.pinned)
        self.assertEqual([p.line for p in result.packages[1:4]], [2, 3, 4])
        self.assertIsNone(result.packages[2].name)
        self.assertEqual(result.packages[2].specifier, [])
        self.assertIsNone(result.packages[4].error)
        self.assertFalse(result.packages[4].pinned)

    def test_decoding_error_does_not_stop_other_files(self):
        self.write("a") .write_bytes(bytes([255]))
        self.write("b==2", "sub/requirements.txt")
        results = self.scanner.exec(self.root)
        self.assertEqual(results[0].error.type, "UnicodeDecodeError")
        self.assertIsNone(results[1].error)
        self.assertEqual(results[1].packages[0].version, "2")

    def test_read_permission_error(self):
        self.write("a")
        with patch.object(Path, "read_text", side_effect=PermissionError("denied")):
            result = self.scanner.exec(self.root)[0]
        self.assertEqual(result.error.type, "PermissionError")

    def test_empty_file_and_directory(self):
        self.assertEqual(self.scanner.exec(self.root), [])
        self.write("")
        result = self.scanner.exec(self.root)[0]
        self.assertEqual(result.packages, [])
        self.assertIsNone(result.error)

    def test_invalid_project_root(self):
        with self.assertRaises(FileNotFoundError):
            self.scanner.exec(self.root / "missing")
        file = self.write("a")
        with self.assertRaises(NotADirectoryError):
            self.scanner.exec(file)

    def test_overrides_and_environment(self):
        self.write("a", "dependencies.txt")
        original = self.scanner.settings
        with patch.dict(os.environ, {"REQUIREMENT_INCLUDE": json.dumps(["wrong"])}):
            scanner = get_requirements_scanner(original, include=[re.compile(r"dependencies\.txt$")])
            self.assertEqual(len(scanner.exec(self.root)), 1)
            self.assertEqual(get_requirements_scanner(original, include=[]).exec(self.root), [])
        self.assertEqual(original.include[0].pattern, r"(^|[\\/])requirements\.txt$")

    def test_settings_cache(self):
        get_requirements_settings.cache_clear()
        self.addCleanup(get_requirements_settings.cache_clear)
        self.assertIs(get_requirements_settings(), get_requirements_settings())

    def test_multiple_projects_same_scanner(self):
        self.write("a==1")
        self.write("b==2", "other/requirements.txt")
        self.scanner.exec(self.root)
        result = self.scanner.exec(self.root / "other")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].packages[0].name, "b")


if __name__ == "__main__":
    unittest.main()

