from collections import defaultdict
from typing import Iterator, List

from .models import ImageVersionResult
from .types import ComposeServiceItem, DockerfileStageItem, ImageVersionSourcesByName

from ....sources.images.models import DockerComposeImageSource, DockerfileImageSource
from ...matches.models import MatchesTaskResult

from workflow.matchers.docker.compose.models import DockerComposeMatch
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

        if docker_image.error is not None:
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

        source = DockerfileImageSource(
            reference=docker_image.reference,
            path=dockerfile_match.path,
            line=dockerfile_stage.line,
        )

        sources[image_name].append(source)

    return sources


def _iter_compose_services(
    compose_matches: List[DockerComposeMatch],
) -> Iterator[ComposeServiceItem]:
    for compose_match in compose_matches:
        is_compose_invalid = (
            compose_match.config is None
            or compose_match.error is not None
        )

        if is_compose_invalid:
            continue

        items = compose_match.config.services.items()

        for service_name, compose_service in items:
            yield service_name, compose_service, compose_match


def _collect_compose_sources(
    compose_matches: List[DockerComposeMatch],
) -> ImageVersionSourcesByName:
    sources: ImageVersionSourcesByName = defaultdict(list)
    items = _iter_compose_services(compose_matches)

    for service_name, compose_service, compose_match in items:
        if compose_service.image is None:
            continue

        image = compose_service.image

        if image.error is not None:
            continue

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

        source = DockerComposeImageSource(
            reference=image.reference,
            path=compose_match.path,
            service=service_name,
        )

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
        (matches_result.docker.compose)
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
