from collections import defaultdict
from typing import Iterator, List

from .models import ImageVersionResult
from .types import ComposeServiceItem, DockerfileStageItem, ImageVersionSourcesByName

from ...matches.models import MatchesTaskResult

from workflow.matchers.docker.compose.config.models import DockerComposeConfigMatch
from workflow.matchers.docker.dockerfile.models import DockerfileMatch

__all__ = ["image_versions_task"]


def _iter_dockerfile_stages(
    dockerfile_matches: List[DockerfileMatch],
) -> Iterator[DockerfileStageItem]:
    for dockerfile_match in dockerfile_matches:
        for dockerfile_stage in dockerfile_match.stages:
            yield dockerfile_stage, dockerfile_match


def _collect_dockerfile_image_sources(
    dockerfile_matches: List[DockerfileMatch],
) -> ImageVersionSourcesByName:
    sources: ImageVersionSourcesByName = defaultdict(list)
    items = _iter_dockerfile_stages(dockerfile_matches)

    for dockerfile_stage, dockerfile_match in items:
        docker_image = dockerfile_stage.image

        if docker_image is None:
            continue

        if docker_image.digest is not None:
            continue

        is_image_pinned = (
            docker_image.tag is not None and
            docker_image.tag.lower() != "latest"
        )

        if is_image_pinned:
            continue

        name_parts = (
            docker_image.registry,
            docker_image.namespace,
            docker_image.name,
        )

        name_parts = [
            name_part for name_part in name_parts 
            if name_part
        ]

        image_name = (
            "/".join(name_parts) or 
            docker_image.reference
        )

        source = (dockerfile_match, dockerfile_stage)

        sources[image_name].append(source)

    return sources


def _iter_compose_services(
    compose_matches: List[DockerComposeConfigMatch],
) -> Iterator[ComposeServiceItem]:
    for compose_match in compose_matches:
        is_compose_invalid = (
            compose_match.error is not None
        )

        if is_compose_invalid:
            continue

        items = compose_match.services.items()

        for service_name, compose_service in items:
            yield service_name, compose_service, compose_match


def _collect_compose_sources(
    compose_matches: List[DockerComposeConfigMatch],
) -> ImageVersionSourcesByName:
    sources: ImageVersionSourcesByName = defaultdict(list)
    items = _iter_compose_services(compose_matches)

    for service_name, compose_service, compose_match in items:
        if compose_service.image is None:
            continue

        image = compose_service.image

        if image.digest is not None:
            continue

        is_image_pinned = (
            image.tag is not None
            and image.tag.lower() != "latest"
        )

        if is_image_pinned:
            continue

        name_parts = (
            image.registry,
            image.namespace,
            image.name,
        )

        name_parts = [part for part in name_parts if part]
        image_name = ("/".join(name_parts) or image.reference)

        source = (compose_match, compose_service)

        sources[image_name].append(source)

    return sources


def image_versions_task(
    matches_result: MatchesTaskResult,
) -> List[ImageVersionResult]:
    sources: ImageVersionSourcesByName = defaultdict(list)

    dockerfile_sources = (
        _collect_dockerfile_image_sources
        (matches_result.docker.dockerfiles)
    )

    for name, items in dockerfile_sources.items():
        sources[name].extend(items)

    compose_sources = (
        _collect_compose_sources
        (matches_result.docker.compose.configs)
    )

    for name, items in compose_sources.items():
        sources[name].extend(items)

    results: List[ImageVersionResult] = []

    for name, items in sources.items():
        result = ImageVersionResult(
            name=name,
            sources=items,
        )

        results.append(result)

    return results
