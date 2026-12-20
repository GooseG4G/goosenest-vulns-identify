import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.compose.models import DockerComposeMatch
from workflow.matchers.nginx import get_nginx_matcher
from workflow.tasks.matches.models import MatchesTaskResult, DockerCollect
from workflow.tasks.nginx import nginx_task
from workflow.tasks.reports import report_task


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
            compose = DockerComposeMatch(path=root / "docker-compose.yml", config={
                "services": {
                    "web": {"image": "nginx:1.27", "volumes": [{
                        "type": "bind", "source": "./nginx/conf.d",
                        "target": "/etc/nginx/conf.d",
                    }]},
                    "other": {"image": "redis:7", "volumes": [{
                        "type": "bind", "source": "./nginx/conf.d",
                        "target": "/etc/nginx/conf.d",
                    }]},
                },
            })
            collected = MatchesTaskResult(
                project=root,
                nginx=get_nginx_matcher().exec(root),
                docker=DockerCollect(compose=[compose]),
            )

            results = nginx_task(collected)

            self.assertEqual(len(results), 1)
            self.assertEqual((results[0].service, results[0].line), ("web", 1))
            self.assertIn("site.conf:1 (web)", report_task([], issues=results))

    def test_unmounted_config_is_not_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "nginx" / "nginx.conf"
            config.parent.mkdir()
            config.write_text("server { listen 80; }", encoding="utf-8")
            compose = DockerComposeMatch(config={"services": {
                "web": {"image": "nginx:1.27"},
            }})
            collected = MatchesTaskResult(
                project=root,
                nginx=get_nginx_matcher().exec(root),
                docker=DockerCollect(compose=[compose]),
            )

            self.assertEqual(nginx_task(collected), [])


if __name__ == "__main__":
    unittest.main()
