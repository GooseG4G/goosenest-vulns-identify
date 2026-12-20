from httpx import AsyncClient

from collections import defaultdict
from typing import DefaultDict, Dict, Iterator, List, Set, Tuple

from ...sources.packages.models import (
    DockerfilePackageSource,
    DockerImagePackageSource,
    RequirementsPackageSource,
)

from ...sources.packages.types import PackageSource

from .models import VulnPackage, VulnResult
from .mappings import OSV_PACKAGE_ECOSYSTEM_BY_MANAGER

from .types import (
    VulnPackageByKey, VulnPackageKey,
    RequirementPackageItem, DockerfilePackageItem, DockerImagePackageItem,
)

from ..matches.models import MatchesTaskResult, DockerCollect

from integrations.osv.query.models import (
    OsvQueryPackage,
    OsvQueryRequest,
    OsvQueryResponse,
)

from integrations.osv.query.batch.models import (
    OsvBatchQueryRequest,
    OsvBatchQueryResponse,
)

from integrations.osv import get_osv_client
from integrations.osv.vulns.models import OsvVulnEntity

from workflow.matchers.packages.enums import PackageManager
from workflow.matchers.requirements.models import RequirementsMatch
from workflow.matchers.docker.image.models import DockerImageMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch

__all__ = ["vulns_task"]


def _iter_requirement_packages(
    requirements: List[RequirementsMatch],
) -> Iterator[RequirementPackageItem]:
    for requirement in requirements:
        for package in requirement.packages:
            yield package, requirement


def _collect_requirement_packages(
    requirements: List[RequirementsMatch],
) -> VulnPackageByKey:
    sources: DefaultDict[
        VulnPackageKey,
        List[PackageSource],
    ] = defaultdict(list)

    items = _iter_requirement_packages(requirements)

    for package, requirement in items:
        if package.name is None:
            continue

        if package.version is None:
            continue

        key = (
            package.name,
            package.version,
            PackageManager.PIP,
        )

        source = RequirementsPackageSource(
            reference=package.reference,
            path=requirement.path,
            line=package.line,
        )

        sources[key].append(source)

    packages: VulnPackageByKey = {}

    for key, values in sources.items():
        name, version, _ = key

        package = VulnPackage(
            name=name,
            version=version,
            sources=values,
        )

        packages[key] = package

    return packages


def _iter_dockerfile_packages(
    dockerfiles: List[DockerfileMatch],
) -> Iterator[DockerfilePackageItem]:
    for dockerfile in dockerfiles:
        for run in dockerfile.runs:
            metadata = [
                (run.apt.packages, PackageManager.APT),
                (run.pip.packages, PackageManager.PIP),
            ]

            for packages, manager in metadata:
                for package in packages:
                    yield package, manager, run, dockerfile


def _collect_dockerfile_packages(
    dockerfiles: List[DockerfileMatch],
) -> VulnPackageByKey:
    sources: DefaultDict[
        VulnPackageKey,
        List[PackageSource],
    ] = defaultdict(list)

    items = _iter_dockerfile_packages(dockerfiles)

    for package, manager, run, dockerfile in items:
        if package.name is None:
            continue

        if package.version is None:
            continue

        key = (
            package.name,
            package.version,
            manager,
        )

        source = DockerfilePackageSource(
            reference=package.reference,
            path=dockerfile.path,
            line=run.line,
            manager=manager,
        )

        sources[key].append(source)

    packages: VulnPackageByKey = {}

    for key, values in sources.items():
        name, version, _ = key

        package = VulnPackage(
            name=name,
            version=version,
            sources=values,
        )

        packages[key] = package

    return packages


def _iter_docker_image_packages(
    images: List[DockerImageMatch],
) -> Iterator[DockerImagePackageItem]:
    for image in images:
        metadata = [
            (image.apt.packages, PackageManager.APT),
            (image.pip.packages, PackageManager.PIP),
        ]

        for packages, manager in metadata:
            for package in packages:
                yield package, manager, image


def _collect_docker_image_packages(
    images: List[DockerImageMatch],
) -> VulnPackageByKey:
    sources: DefaultDict[
        VulnPackageKey,
        List[PackageSource],
    ] = defaultdict(list)

    items = _iter_docker_image_packages(images)

    for package, manager, image in items:
        if package.name is None:
            continue

        if package.version is None:
            continue

        key = (
            package.name,
            package.version,
            manager,
        )

        source = DockerImagePackageSource(
            reference=image.image.reference,
            manager=manager,
        )

        sources[key].append(source)

    packages: VulnPackageByKey = {}

    for key, values in sources.items():
        name, version, _ = key

        package = VulnPackage(
            name=name,
            version=version,
            sources=values,
        )

        packages[key] = package

    return packages


def _collect_docker_packages(docker_collect: DockerCollect) -> VulnPackageByKey:
    sources: DefaultDict[
        VulnPackageKey,
        List[PackageSource],
    ] = defaultdict(list)

    image_packages = (
        _collect_docker_image_packages
        (docker_collect.images)
    )

    for key, package in image_packages.items():
        sources[key].extend(package.sources)

    dockerfile_packages = (
        _collect_dockerfile_packages
        (docker_collect.dockerfiles)
    )

    for key, package in dockerfile_packages.items():
        sources[key].extend(package.sources)

    packages: VulnPackageByKey = {}

    for key, values in sources.items():
        name, version, _ = key

        package = VulnPackage(
            name=name,
            version=version,
            sources=values,
        )

        packages[key] = package

    return packages


async def _fetch_osv_batch(
    client: AsyncClient,
    *,
    queries: List[OsvQueryRequest],
) -> OsvBatchQueryResponse:
    batch_request = (
        OsvBatchQueryRequest
        (queries=queries)
    )

    response = await client.post(
        "/v1/querybatch",
        json=batch_request.model_dump(
            mode="json",
            exclude_none=True,
            by_alias=True,
        ),
    )

    response.raise_for_status()
    data = response.json()

    batch_response = (
        OsvBatchQueryResponse
        .model_validate(data)
    )

    if len(batch_response.results) != len(queries):
        raise ValueError("OSV result count does not match query count")

    return batch_response


async def _fetch_osv_queries(
    client: AsyncClient,
    *,
    queries: List[OsvQueryRequest]
) -> List[OsvQueryResponse]:
    pages: DefaultDict[int, Set[str]] = defaultdict(set)
    vulns: DefaultDict[int, List[OsvVulnEntity]] = defaultdict(list)

    queue: List[Tuple[int, OsvQueryRequest]] = [*enumerate(queries)]

    while queue:
        next: List[Tuple[int, OsvQueryRequest]] = []

        for queue_offset in range(0, len(queue), 1000):
            queue_items = queue[queue_offset:queue_offset + 1000]
            query_requests = [query for *_, query in queue_items]

            batch_response = await _fetch_osv_batch(
                client,
                queries=query_requests,
            )

            query_items = zip(queue_items, batch_response.results)

            for (index, query_request), query_response in query_items:
                vulns[index].extend(query_response.vulns)

                if query_response.next is None:
                    continue

                if query_response.next in pages[index]:
                    raise ValueError("OSV returned a repeated page")

                pages[index].add(query_response.next)

                query_request = (
                    query_request.model_copy
                    (update={"page": query_response.next})
                )

                next.append((index, query_request))

        queue = next

    query_responses = [
        OsvQueryResponse(vulns=vulns[index])
        for index in range(len(queries))
    ]

    return query_responses


async def _fetch_osv_vulns(packages: VulnPackageByKey) -> List[VulnResult]:
    keys = sorted(packages)
    indexes: List[int] = []

    query_requests: List[OsvQueryRequest] = []

    for index, (name, version, manager) in enumerate(keys):
        ecosystem = (
            OSV_PACKAGE_ECOSYSTEM_BY_MANAGER
            .get(manager, None)
        )

        if ecosystem is None:
            continue

        package = OsvQueryPackage(
            name=name,
            ecosystem=ecosystem,
        )

        query_request = OsvQueryRequest(
            package=package,
            version=version,
        )

        query_requests.append(query_request)
        indexes.append(index)

    client = get_osv_client()

    query_responses = await _fetch_osv_queries(
        client, 
        queries=query_requests
    )

    results: Dict[str, VulnResult] = {}
    query_items = zip(indexes, query_responses, strict=True)

    for index, query_response in query_items:
        package = packages[keys[index]]

        for vuln in query_response.vulns:
            if vuln.id in results:
                result = results[vuln.id]
                result.packages.append(package)
                
                continue
            
            response = await client.get(f"/v1/vulns/{vuln.id}")
            response.raise_for_status()

            data = response.json()

            vuln = (
                OsvVulnEntity
                .model_validate(data)
            )

            result = VulnResult(
                id=vuln.id,
                summary=vuln.summary,
                details=vuln.details,
                packages=[package],
            )

            results[vuln.id] = result

    return [*results.values()]


async def vulns_task(matches_result: MatchesTaskResult) -> List[VulnResult]:
    sources: DefaultDict[
        VulnPackageKey,
        List[PackageSource],
    ] = defaultdict(list)

    docker_packages = (
        _collect_docker_packages
        (matches_result.docker)
    )

    for key, package in docker_packages.items():
        sources[key].extend(package.sources)

    requirement_packages = (
        _collect_requirement_packages
        (matches_result.requirements)
    )

    for key, package in requirement_packages.items():
        sources[key].extend(package.sources)

    packages: VulnPackageByKey = {}

    for key, values in sources.items():
        name, version, _ = key

        package = VulnPackage(
            name=name,
            version=version,
            sources=values,
        )

        packages[key] = package

    vulns = await _fetch_osv_vulns(packages)
    return vulns
