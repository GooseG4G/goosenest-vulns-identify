import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.nginx import get_nginx_matcher
from workflow.tasks.matches.models import MatchesTaskResult, DockerMatches
from workflow.tasks.issues.nginx import nginx_issue_task
from workflow.reports import report_task
from workflow.reports.issues.nginx import _format_nginx_source
from workflow.matchers.docker.compose.config.models import DockerComposeServiceMatch
from workflow.matchers.nginx.models import NginxMatch


class NginxTaskTests(unittest.TestCase):
    def test_mounted_configs_and_redirects(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            conf_d = root / "nginx" / "conf.d"
            conf_d.mkdir(parents=True)
            (conf_d / "site.conf").write_text(
                "server { listen 80; location / { proxy_pass http://app; } }\n"
                "server { listen 80; return 301 https://$host$request_uri; }\n"
                "server { listen 80; include redirects.conf; }\n"
                "server { listen 443 ssl; }\n",
                encoding="utf-8",
            )
            compose = DockerComposeConfigMatch(path=root / "docker-compose.yml", services={
                    "web": {"image": "nginx:1.27", "volumes": [{
                        "type": "bind", "source": "./nginx/conf.d",
                        "target": "/etc/nginx/conf.d",
                    }]},
                    "other": {"image": "redis:7", "volumes": [{
                        "type": "bind", "source": "./nginx/conf.d",
                        "target": "/etc/nginx/conf.d",
                    }]},
                })
            collected = MatchesTaskResult(
                project=root,
                nginx=get_nginx_matcher()(root),
                docker=DockerMatches(compose={"configs": [compose]}),
            )

            results = nginx_issue_task(collected)

            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].path, (conf_d / "site.conf").resolve())
            self.assertEqual(len(results[0].issues), 1)
            self.assertEqual(results[0].issues[0].line, 1)
            self.assertEqual(results[0].issues[0].sources[0][1].name, "web")
            report = report_task(results)
            self.assertIn("site.conf", report)
            self.assertIn("Строка 1", report)
            self.assertIn("HTTP без обнаруженного перенаправления на HTTPS", report)
            self.assertIn("Используется:", report)
            self.assertIn("docker-compose.yml, сервис web", report)

    def test_format_source_with_missing_fields(self):
        nginx = NginxMatch()
        compose = DockerComposeConfigMatch()
        service = DockerComposeServiceMatch(name="web")

        self.assertEqual(_format_nginx_source((compose, service, nginx)), "- сервис web")
        self.assertEqual(_format_nginx_source((DockerComposeConfigMatch(path="compose.yml"), DockerComposeServiceMatch(), nginx)), "- compose.yml")
        self.assertIsNone(_format_nginx_source((compose, DockerComposeServiceMatch(), nginx)))

        with self.assertRaises(ValueError):
            _format_nginx_source((compose, service))

    def test_unmounted_config_is_not_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "nginx" / "nginx.conf"
            config.parent.mkdir()
            config.write_text("server { listen 80; }", encoding="utf-8")
            compose = DockerComposeConfigMatch(services={
                "web": {"image": "nginx:1.27"},
            })
            collected = MatchesTaskResult(
                project=root,
                nginx=get_nginx_matcher()(root),
                docker=DockerMatches(compose={"configs": [compose]}),
            )

            self.assertEqual(nginx_issue_task(collected), [])

    def test_groups_issues_by_file_and_combines_sources(self):
        root = Path(tempfile.gettempdir()).resolve()
        config_path = root / "nginx" / "site.conf"
        mount = {"type": "bind", "source": str(config_path.parent), "target": "/etc/nginx/conf.d"}
        compose = DockerComposeConfigMatch(path=root / "compose.yml", services={
            "web": {"image": "nginx", "volumes": [mount, mount]},
            "proxy": {"image": "nginx", "volumes": [mount]},
        })
        collected = MatchesTaskResult(
            project=root,
            nginx=[{
                "path": config_path,
                "nodes": [
                    {"directive": "server", "block": [{"directive": "listen", "args": ["80"]}]},
                    {"directive": "server", "block": [{"directive": "listen", "args": ["80"]}]},
                ],
            }],
            docker=DockerMatches(compose={"configs": [compose]}),
        )

        results = nginx_issue_task(collected)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].path, config_path)
        self.assertEqual(len(results[0].issues), 2)

        for issue in results[0].issues:
            self.assertIsNone(issue.line)
            self.assertEqual([source[1].name for source in issue.sources], ["web", "proxy"])

    def test_root_redirect_allows_health_endpoint(self):
        root = Path(tempfile.gettempdir()).resolve()
        config_path = root / "nginx" / "site.conf"
        compose = DockerComposeConfigMatch(path=root / "compose.yml", services={
            "web": {"image": "nginx", "volumes": [{
                "type": "bind", "source": str(config_path.parent), "target": "/etc/nginx/conf.d",
            }]},
        })
        collected = MatchesTaskResult(
            project=root,
            nginx=[{"path": config_path, "nodes": [{
                "directive": "server",
                "block": [
                    {"directive": "listen", "args": ["80"]},
                    {"directive": "location", "args": ["/"], "block": [
                        {"directive": "return", "args": ["301", "https://$host$request_uri"]},
                    ]},
                    {"directive": "location", "args": ["/health"], "block": [
                        {"directive": "return", "args": ["200", "ok"]},
                    ]},
                ],
            }]}],
            docker=DockerMatches(compose={"configs": [compose]}),
        )

        self.assertEqual(nginx_issue_task(collected), [])


if __name__ == "__main__":
    unittest.main()
