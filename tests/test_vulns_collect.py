import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from integrations.osv.query.models import OsvQueryResponse
from integrations.scanner.packages.enums import PackageManager
from integrations.scanner.docker.dockerfile.models import DockerfileRun, DockerfileScan
from integrations.scanner.docker.image.models import DockerImageScan
from integrations.scanner.docker.models import DockerImage
from integrations.scanner.packages.declarations.models import PackageDeclarationScan
from integrations.scanner.requirements.models import RequirementsScan
from tasks.collect.models import CollectResult, DockerCollect
from tasks.vulns.models import VulnPackage
from tasks.vulns.sources.models import DockerfileSource, DockerImageSource, RequirementsSource
from tasks.vulns.vulns import _collect_docker_packages, _collect_requirement_packages, _fetch_osv_vulns, vulns_task


class VulnsCollectTests(unittest.TestCase):
    def test_fetch_groups_packages_by_vulnerability(self):
        packages = {
            ("first", "1", PackageManager.PIP): VulnPackage(name="first", version="1"),
            ("second", "2", PackageManager.PIP): VulnPackage(name="second", version="2"),
        }
        responses = [OsvQueryResponse(vulns=[{"id": "OSV-1"}]) for _ in packages]
        detail = Mock()
        detail.json.return_value = {"id": "OSV-1", "summary": "Summary", "details": "Details"}
        client = Mock()
        client.get = AsyncMock(return_value=detail)

        with patch('tasks.vulns.vulns._fetch_osv_queries', new_callable=AsyncMock, return_value=responses):
            with patch('tasks.vulns.vulns.get_osv_client', return_value=client):
                results = asyncio.run(_fetch_osv_vulns(packages))

        self.assertEqual(len(results), 1)
        self.assertEqual(results["OSV-1"].summary, "Summary")
        self.assertEqual([package.name for package in results["OSV-1"].packages], ["first", "second"])
        client.get.assert_awaited_once_with('/vulns/OSV-1')

    def test_same_package_preserves_sources_and_distinguishes_ecosystem(self):
        package = PackageDeclarationScan(name="requests", version="2.0", reference="requests==2.0", line=4)
        requirements = [RequirementsScan(path="requirements.txt", packages=[package, PackageDeclarationScan(name="missing")])]
        run = DockerfileRun(line=7, pip={"packages": [package]}, apt={"packages": [package]})
        image = DockerImageScan(image=DockerImage.model_validate("python:3"), pip={"packages": [{"name": "requests", "version": "2.0"}]})
        docker = DockerCollect(dockerfiles=[DockerfileScan(path="Dockerfile", runs=[run])], images=[image])
        key = ("requests", "2.0", PackageManager.PIP)
        requirement_packages = _collect_requirement_packages(requirements)
        docker_packages = _collect_docker_packages(docker)
        self.assertEqual(list(requirement_packages), [key])
        self.assertIsInstance(requirement_packages[key].sources[0], RequirementsSource)
        self.assertEqual([type(source) for source in docker_packages[key].sources], [DockerImageSource, DockerfileSource])
        self.assertEqual(docker_packages[key].sources[1].line, 7)
        self.assertIn(("requests", "2.0", PackageManager.APT), docker_packages)

        collected = CollectResult(project=Path('.'), requirements=requirements, docker=docker)
        with patch('tasks.vulns.vulns._fetch_osv_vulns', new_callable=AsyncMock, return_value={}) as get_vulns:
            asyncio.run(vulns_task(collected))
        queries = get_vulns.await_args.args[0]
        self.assertEqual(len(queries), 2)


if __name__ == "__main__":
    unittest.main()
