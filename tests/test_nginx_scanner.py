import re
import tempfile
import unittest
from pathlib import Path

from app.integrations.scanner.nginx.nginx import get_nginx_scanner


class NginxScannerTests(unittest.TestCase):
    def test_parses_blocks_and_respects_exclude(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "nginx" / "conf.d"
            config.mkdir(parents=True)
            (config / "site.conf").write_text(
                "server {\n listen 80;\n location / { proxy_pass http://app:8000; }\n}",
                encoding="utf-8",
            )
            (config / "ignored.conf").write_text("server {}", encoding="utf-8")

            results = get_nginx_scanner().exec(root, exclude=[re.compile("ignored")])

            self.assertEqual(len(results), 1)
            self.assertIsNone(results[0].error)
            server = results[0].nodes[0]
            self.assertEqual((server.name, server.line), ("server", 1))
            self.assertEqual(server.nodes[0].args, ["80"])
            location = server.nodes[1]
            self.assertEqual(location.nodes[0].args, ["http://app:8000"])

    def test_invalid_file_preserves_error(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "nginx").mkdir()
            (root / "nginx" / "nginx.conf").write_text("server {", encoding="utf-8")

            results = get_nginx_scanner().exec(root)

            self.assertEqual(len(results), 1)
            self.assertIsNotNone(results[0].error)


if __name__ == "__main__":
    unittest.main()
