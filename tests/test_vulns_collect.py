import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from integrations.osv.query.models import OsvQueryResponse
from workflow.matchers.packages.enums import PackageManager
from workflow.matchers.packages.models import PackageMatch
from workflow.matchers.docker.dockerfile.models import DockerfileRunMatch, DockerfileMatch
from workflow.matchers.docker.images.models import DockerImageMatch
from workflow.matchers.docker.compose.containers.models import DockerComposeContainerMatch, DockerComposeContainersMatch
from workflow.matchers.docker.models import DockerMatchImage
from workflow.matchers.packages.declarations.models import PackageDeclarationMatch
from workflow.matchers.requirements.models import RequirementsMatch
from workflow.tasks.matches.models import MatchesTaskResult, DockerMatches, DockerComposeMatches
from workflow.reports.packages.vulns import _format_package_source
from workflow.tasks.packages.vulns.models import VulnTaskPackage
from workflow.tasks.packages.vulns.vulns import _collect_docker_packages, _collect_requirement_packages, _fetch_osv_vulns, vulns_task


class VulnsCollectTests(unittest.TestCase):
    def test_formats_package_sources(self):
        package = PackageDeclarationMatch(reference="requests==2.0", line=4)
        run = DockerfileRunMatch(line=7)
        image = DockerImageMatch(image=DockerMatchImage.model_validate("python:3"))

        self.assertEqual(_format_package_source((RequirementsMatch(path="requirements.txt"), package)), "- requirements.txt:4 – requests==2.0")
        self.assertEqual(_format_package_source((DockerfileMatch(path="Dockerfile"), run, package)), "- Dockerfile:7 – requests==2.0")
        self.assertEqual(_format_package_source((image, PackageMatch())), "- образ: python:3")
        self.assertIsNone(_format_package_source((DockerImageMatch(), PackageMatch())))
        self.assertIsNone(_format_package_source((RequirementsMatch(), PackageDeclarationMatch())))
        with self.assertRaises(ValueError):
            _format_package_source((image,))

    def test_source_iterators_skip_errors_before_collecting_packages(self):
        error = {"type": "ValueError", "message": "failed"}
        invalid = {"name": "invalid", "version": "1", "error": error}
        valid = {"name": "valid", "version": "1"}
        requirements = [RequirementsMatch(packages=[
            PackageDeclarationMatch(**invalid), PackageDeclarationMatch(**valid),
        ])]
        run = DockerfileRunMatch(
            apt={"error": error, "packages": [valid]},
            pip={"packages": [invalid, valid]},
        )
        image = DockerImageMatch(
            image=DockerMatchImage.model_validate("python:3"),
            apt={"error": error, "packages": [valid]},
            pip={"packages": [invalid, valid]},
        )
        docker = DockerMatches(dockerfiles=[DockerfileMatch(runs=[run])], images=[image])

        requirement_packages = _collect_requirement_packages(requirements)
        docker_packages = _collect_docker_packages(docker)
        key = ("valid", "1", PackageManager.PIP)

        self.assertEqual(list(requirement_packages), [key])
        self.assertEqual(list(docker_packages), [key])
        self.assertEqual(len(docker_packages[key].sources), 2)

    def test_container_packages_preserve_sources_and_skip_errors(self):
        error = {"type": "ValueError", "message": "failed"}
        container = {
            "ID": "one", "Name": "web-1", "Project": "demo",
            "Service": "web", "State": "running",
        }
        first = DockerComposeContainerMatch(
            container=container,
            apt={"error": error, "packages": [{"name": "ignored", "version": "1"}]},
            pip={"packages": [
                {"name": "requests", "version": "2.0"},
                {"name": "invalid", "version": "1", "error": error},
                {"name": "missing"},
            ]},
            apk={"packages": [{"name": "apk-only", "version": "1"}]},
        )
        second = DockerComposeContainerMatch(
            container={**container, "ID": "two", "Name": "web-2"},
            pip={"packages": [{"name": "requests", "version": "2.0"}]},
        )
        failed = DockerComposeContainerMatch(
            container=container, error=error,
            pip={"packages": [{"name": "failed", "version": "1"}]},
        )
        missing = DockerComposeContainerMatch(pip={"packages": [{"name": "missing-container", "version": "1"}]})
        compose = DockerComposeContainersMatch(path="compose.yml", containers=[first, second, failed, missing])
        failed_compose = DockerComposeContainersMatch(path="failed.yml", error=error, containers=[first])
        docker = DockerMatches(compose=DockerComposeMatches(containers=[compose, failed_compose]))
        requirements = [RequirementsMatch(packages=[PackageDeclarationMatch(name="requests", version="2.0")])]
        matches = MatchesTaskResult(project=Path("."), docker=docker, requirements=requirements)

        with patch("workflow.tasks.packages.vulns.vulns._fetch_osv_vulns", new_callable=AsyncMock, return_value=[]) as fetch:
            asyncio.run(vulns_task(matches))

        packages = fetch.await_args.args[0]
        self.assertEqual(list(packages), [("requests", "2.0", PackageManager.PIP)])
        sources = packages[("requests", "2.0", PackageManager.PIP)].sources
        self.assertEqual(len(sources), 3)
        self.assertEqual(sources[0][1].container.name, "web-1")
        self.assertEqual(sources[1][1].container.name, "web-2")
        self.assertEqual(_format_package_source(sources[0]), "- compose.yml, сервис web – контейнер web-1")
        self.assertIsInstance(sources[2][0], RequirementsMatch)

    def test_fetch_groups_packages_by_vulnerability(self):
        packages = {
            ("first", "1", PackageManager.PIP): VulnTaskPackage(name="first", version="1"),
            ("second", "2", PackageManager.PIP): VulnTaskPackage(name="second", version="2"),
        }
        responses = [OsvQueryResponse(vulns=[{"id": "OSV-1"}]) for _ in packages]
        detail = Mock()
        detail.json.return_value = {"id": "OSV-1", "summary": "Summary", "details": "Details"}
        client = Mock()
        client.get = AsyncMock(return_value=detail)

        with patch('workflow.tasks.packages.vulns.vulns._fetch_osv_queries', new_callable=AsyncMock, return_value=responses):
            with patch('workflow.tasks.packages.vulns.vulns.get_osv_client', return_value=client):
                results = asyncio.run(_fetch_osv_vulns(packages))

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].summary, "Summary")
        self.assertEqual([package.name for package in results[0].packages], ["first", "second"])
        client.get.assert_awaited_once_with('/v1/vulns/OSV-1')

    def test_same_package_preserves_sources_and_distinguishes_ecosystem(self):
        package = PackageDeclarationMatch(name="requests", version="2.0", reference="requests==2.0", line=4)
        requirements = [RequirementsMatch(path="requirements.txt", packages=[package, PackageDeclarationMatch(name="missing")])]
        run = DockerfileRunMatch(line=7, pip={"packages": [package]}, apt={"packages": [package]})
        image = DockerImageMatch(image=DockerMatchImage.model_validate("python:3"), pip={"packages": [{"name": "requests", "version": "2.0"}]})
        docker = DockerMatches(dockerfiles=[DockerfileMatch(path="Dockerfile", runs=[run])], images=[image])
        key = ("requests", "2.0", PackageManager.PIP)
        requirement_packages = _collect_requirement_packages(requirements)
        docker_packages = _collect_docker_packages(docker)
        self.assertEqual(list(requirement_packages), [key])
        self.assertIsInstance(requirement_packages[key].sources[0][0], RequirementsMatch)
        self.assertEqual([type(source[0]) for source in docker_packages[key].sources], [DockerImageMatch, DockerfileMatch])
        self.assertEqual(docker_packages[key].sources[1][1].line, 7)
        self.assertIn(("requests", "2.0", PackageManager.APT), docker_packages)

        collected = MatchesTaskResult(project=Path('.'), requirements=requirements, docker=docker)
        with patch('workflow.tasks.packages.vulns.vulns._fetch_osv_vulns', new_callable=AsyncMock, return_value={}) as get_vulns:
            asyncio.run(vulns_task(collected))
        queries = get_vulns.await_args.args[0]
        self.assertEqual(len(queries), 2)


if __name__ == "__main__":
    unittest.main()
