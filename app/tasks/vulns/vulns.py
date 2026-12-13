from typing import List

from httpx import AsyncClient

from integrations.osv import get_osv_client
from integrations.osv.enums import OsvPackageEcosystem
from integrations.osv.query.models import OsvQueryPackage, OsvQueryRequest
from integrations.osv.query.batch.models import OsvBatchQueryRequest, OsvBatchQueryResponse
from integrations.osv.query.models import OsvQueryResponse
from integrations.osv.vulns.models import OsvVulnEntity
from integrations.scanner.docker.dockerfile.models import DockerfileScan
from integrations.scanner.docker.image.models import DockerImageScan
from integrations.scanner.requirements.models import RequirementsScan
from tasks.collect.models import CollectResult, DockerCollect

__all__ = ["vulns_task"]

from .types import PackageKeys


def _collect_requirement_packages(requirements: List[RequirementsScan],) -> PackageKeys:
    package_keys: PackageKeys = set()

    for requirement in requirements:
        for package in requirement.packages:
            if package.name is None:
                continue

            if package.version is None:
                continue

            key = (package.name, package.version, OsvPackageEcosystem.PYPI)
            package_keys.add(key)

    return package_keys


def _collect_dockerfile_packages(dockerfiles: List[DockerfileScan],) -> PackageKeys:
    package_keys: PackageKeys = set()

    for dockerfile in dockerfiles:
        for run in dockerfile.runs:
            package_items = (
                (run.apt.packages, OsvPackageEcosystem.DEBIAN),
                (run.pip.packages, OsvPackageEcosystem.PYPI),
            )

            for items, ecosystem in package_items:
                for package in items:
                    if package.name is None:
                        continue

                    if package.version is None:
                        continue

                    key = (package.name, package.version, ecosystem)
                    package_keys.add(key)

    return package_keys


def _collect_docker_image_packages(images: List[DockerImageScan]) -> PackageKeys:
    package_keys: PackageKeys = set()

    for image in images:
        package_items = (
            (image.apt.packages, OsvPackageEcosystem.DEBIAN),
            (image.pip.packages, OsvPackageEcosystem.PYPI),
        )

        for items, ecosystem in package_items:
            for package in items:
                if package.name is None:
                    continue

                if package.version is None:
                    continue

                key = (package.name, package.version, ecosystem)
                package_keys.add(key)

    return package_keys


def _collect_docker_packages(docker_collect: DockerCollect) -> PackageKeys:
    package_keys: PackageKeys = set()

    dockerfile_packages = (
        _collect_dockerfile_packages
        (docker_collect.dockerfiles)
    )

    image_packages = (
        _collect_docker_image_packages
        (docker_collect.images)
    )

    package_keys.update(dockerfile_packages)
    package_keys.update(image_packages)

    return package_keys


async def _query_osv_batch(
    client: AsyncClient,
    *,
    queries: List[OsvQueryRequest],
) -> OsvBatchQueryResponse:
    batch = OsvBatchQueryRequest(queries=queries)

    response = await client.post(
        "/querybatch",
        json=batch.model_dump(mode="json", exclude_none=True),
    )

    response.raise_for_status()

    result = (
        OsvBatchQueryResponse
        .model_validate(response.json())
    )

    if len(result.results) != len(queries):
        raise ValueError("OSV result count does not match query count")

    return result


async def _get_osv_vulns(queries: List[OsvQueryRequest]) -> List[OsvQueryResponse]:
    if not queries:
        return []

    vulns = [[] for _ in queries]
    tokens = [set() for _ in queries]
    pending = [*enumerate(queries)]

    client = get_osv_client()

    while pending:
        next_pending = []

        for offset in range(0, len(pending), 1000):
            batch_items = pending[offset:offset + 1000]
            batch_queries = [query for _, query in batch_items]
            
            batch_result = await _query_osv_batch(
                client,
                queries=batch_queries,
            )

            for (index, query), page in zip(batch_items, batch_result.results):
                vulns[index].extend(page.vulns)

                if page.next_page_token is None:
                    continue

                token = page.next_page_token

                if token in tokens[index]:
                    raise ValueError("OSV returned a repeated page token")

                tokens[index].add(token)
                next_query = query.model_copy(update={"page_token": token})
                next_pending.append((index, next_query))

        pending = next_pending

    results = [OsvQueryResponse(vulns=items) for items in vulns]

    return results


async def vulns_task(collect_result: CollectResult) -> List[OsvQueryResponse]:
    package_keys: PackageKeys = set()

    requirement_packages = (
        _collect_requirement_packages
        (collect_result.requirements)
    )

    docker_packages = (
        _collect_docker_packages
        (collect_result.docker)
    )

    package_keys.update(requirement_packages)
    package_keys.update(docker_packages)

    queries: List[OsvQueryRequest] = []

    for name, version, ecosystem in sorted(package_keys):
        query = OsvQueryRequest(
            package=OsvQueryPackage(
                name=name,
                ecosystem=ecosystem,
            ),
            version=version,
        )

        queries.append(query)

    result = await _get_osv_vulns(queries)

    return result
