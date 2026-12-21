from httpx import AsyncClient

from collections import defaultdict
from typing import DefaultDict, Dict, Iterator, List, Set, Tuple

from .models import VulnTaskPackage, PackageVulnResult
from .mappings import OSV_PACKAGE_ECOSYSTEM_BY_MANAGER

from .types import (
    VulnPackageByKey, VulnSourcesByPackageKey,
    RequirementPackageItem, DockerfilePackageItem, DockerImagePackageItem,
    DockerContainerPackageItem,
)

from ...matches.models import MatchesTaskResult, DockerMatches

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
from workflow.matchers.docker.images.models import DockerImageMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch
from workflow.matchers.docker.compose.containers.models import DockerComposeContainersMatch

__all__ = ["vulns_task"]


def _iter_requirement_packages(
    requirements: List[RequirementsMatch],
) -> Iterator[RequirementPackageItem]:
    for requirement_match in requirements:
        if requirement_match.error is not None:
            continue

        for package_match in requirement_match.packages:
            if package_match.error is not None:
                continue

            item = (
                package_match, PackageManager.PIP,
                requirement_match,
            )

            yield item


def _collect_requirement_packages(
    requirements: List[RequirementsMatch],
) -> VulnPackageByKey:
    sources: VulnSourcesByPackageKey = defaultdict(list)
    items = _iter_requirement_packages(requirements)

    for package, manager, requirement in items:
        if package.name is None:
            continue

        if package.version is None:
            continue

        key = (package.name, package.version, manager)
        value = (requirement, package)

        sources[key].append(value)

    packages: VulnPackageByKey = {}

    for key, values in sources.items():
        name, version, _ = key

        package = VulnTaskPackage(
            name=name,
            version=version,
            sources=values,
        )

        packages[key] = package

    return packages


def _iter_dockerfile_packages(
    dockerfile_matches: List[DockerfileMatch],
) -> Iterator[DockerfilePackageItem]:
    for dockerfile_match in dockerfile_matches:
        if dockerfile_match.error is not None:
            continue

        for run_match in dockerfile_match.runs:
            if run_match.error is not None:
                continue

            metadata = [
                (run_match.apt, PackageManager.APT),
                (run_match.pip, PackageManager.PIP),
            ]

            for packages_match, package_manager in metadata:
                if packages_match.error is not None:
                    continue

                for package_match in packages_match.packages:
                    if package_match.error is not None:
                        continue

                    item = (
                        package_match, package_manager,
                        run_match, dockerfile_match,
                    )

                    yield item


def _collect_dockerfile_packages(
    dockerfile_matches: List[DockerfileMatch],
) -> VulnPackageByKey:
    sources: VulnSourcesByPackageKey = defaultdict(list)
    items = _iter_dockerfile_packages(dockerfile_matches)

    for package, manager, run, dockerfile in items:
        if package.name is None:
            continue

        if package.version is None:
            continue

        key = (package.name, package.version, manager)
        value = (dockerfile, run, package)

        sources[key].append(value)

    packages: VulnPackageByKey = {}

    for key, values in sources.items():
        name, version, _ = key

        package = VulnTaskPackage(
            name=name,
            version=version,
            sources=values,
        )

        packages[key] = package

    return packages


def _iter_docker_image_packages(
    image_matches: List[DockerImageMatch],
) -> Iterator[DockerImagePackageItem]:
    for image_match in image_matches:
        if image_match.error is not None or image_match.image is None:
            continue

        metadata = [
            (image_match.apt, PackageManager.APT),
            (image_match.pip, PackageManager.PIP),
        ]

        for packages_match, package_manager in metadata:
            if packages_match.error is not None:
                continue

            for package_match in packages_match.packages:
                if package_match.error is not None:
                    continue

                item = (
                    package_match, package_manager,
                    image_match,
                )

                yield item


def _collect_docker_image_packages(
    image_matches: List[DockerImageMatch],
) -> VulnPackageByKey:
    sources: VulnSourcesByPackageKey = defaultdict(list)
    items = _iter_docker_image_packages(image_matches)

    for package, manager, image in items:
        if package.name is None:
            continue

        if package.version is None:
            continue

        key = (package.name, package.version, manager)
        value = (image, package)

        sources[key].append(value)

    packages: VulnPackageByKey = {}

    for key, values in sources.items():
        name, version, _ = key

        package = VulnTaskPackage(
            name=name,
            version=version,
            sources=values,
        )

        packages[key] = package

    return packages


def _iter_docker_container_packages(
    compose_container_matches: List[DockerComposeContainersMatch],
) -> Iterator[DockerContainerPackageItem]:
    for compose_match in compose_container_matches:
        if compose_match.error is not None:
            continue

        for container_match in compose_match.containers:
            if container_match.error is not None:
                continue

            if container_match.container is None:
                continue

            metadata = [
                (container_match.apt, PackageManager.APT),
                (container_match.pip, PackageManager.PIP),
            ]

            for packages_match, package_manager in metadata:
                if packages_match.error is not None:
                    continue

                for package_match in packages_match.packages:
                    if package_match.error is not None:
                        continue

                    item = (
                        package_match, package_manager,
                        container_match, compose_match,
                    )

                    yield item


def _collect_docker_container_packages(
    compose_container_matches: List[DockerComposeContainersMatch],
) -> VulnPackageByKey:
    sources: VulnSourcesByPackageKey = defaultdict(list)
    items = _iter_docker_container_packages(compose_container_matches)

    for package, manager, container_match, compose_match in items:
        if package.name is None:
            continue

        if package.version is None:
            continue

        key = (package.name, package.version, manager)
        value = (compose_match, container_match, package)

        sources[key].append(value)

    packages: VulnPackageByKey = {}

    for key, values in sources.items():
        name, version, _ = key

        package = VulnTaskPackage(
            name=name,
            version=version,
            sources=values,
        )

        packages[key] = package

    return packages


def _collect_docker_packages(docker_matches: DockerMatches) -> VulnPackageByKey:
    sources: VulnSourcesByPackageKey = defaultdict(list)

    image_packages = (
        _collect_docker_image_packages
        (docker_matches.images)
    )

    for key, package in image_packages.items():
        sources[key].extend(package.sources)

    dockerfile_packages = (
        _collect_dockerfile_packages
        (docker_matches.dockerfiles)
    )

    for key, package in dockerfile_packages.items():
        sources[key].extend(package.sources)

    container_packages = (
        _collect_docker_container_packages
        (docker_matches.compose.containers)
    )

    for key, package in container_packages.items():
        sources[key].extend(package.sources)

    packages: VulnPackageByKey = {}

    for key, values in sources.items():
        name, version, _ = key

        package = VulnTaskPackage(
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


async def _fetch_osv_vulns(packages: VulnPackageByKey) -> List[PackageVulnResult]:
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

    results: Dict[str, PackageVulnResult] = {}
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

            result = PackageVulnResult(
                id=vuln.id,
                summary=vuln.summary,
                details=vuln.details,
                packages=[package],
            )

            results[vuln.id] = result

    return [*results.values()]


async def vulns_task(matches_result: MatchesTaskResult) -> List[PackageVulnResult]:
    sources: VulnSourcesByPackageKey = defaultdict(list)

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

        package = VulnTaskPackage(
            name=name,
            version=version,
            sources=values,
        )

        packages[key] = package

    vulns = await _fetch_osv_vulns(packages)
    return vulns
