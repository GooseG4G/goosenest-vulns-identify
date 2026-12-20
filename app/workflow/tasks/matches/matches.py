import logging
from pathlib import Path
from typing import List

from .models import MatchesTaskResult, DockerComposeMatches, DockerMatches, SecretMatches

from workflow.matchers.docker.settings import DockerSettings
from workflow.matchers.docker.compose.config import get_docker_compose_config_matcher
from workflow.matchers.docker.compose.containers import get_docker_compose_containers_matcher
from workflow.matchers.docker.dockerfile import get_dockerfile_matcher
from workflow.matchers.docker.images import get_docker_images_matcher
from workflow.matchers.environment.environment import get_environment_matcher
from workflow.matchers.nginx import get_nginx_matcher
from workflow.matchers.requirements import get_requirements_matcher
from workflow.matchers.secrets.content import get_secret_content_matcher
from workflow.matchers.secrets.files import get_secret_file_matcher
from workflow.settings.matchers import MatchersSettings
from workflow.settings.matchers.docker import DockerMatchersSettings
from workflow.settings.matchers.secrets import SecretsSettings
from workflow.settings.project import ProjectSettings

__all__ = ["matches_task"]

logger = logging.getLogger(__name__)


def _match_docker(
    project_root: Path,
    docker_binary: str,
    settings: DockerMatchersSettings,
    *,
    ignore: List[str],
) -> DockerMatches:
    dockerfile_matches = (
        get_dockerfile_matcher(settings.dockerfile)
        (project_root, ignore=ignore)
    )

    compose_config_matches = (
        get_docker_compose_config_matcher(docker_binary, settings.compose)
        (project_root, ignore=ignore)
    )

    compose_container_matches = (
        get_docker_compose_containers_matcher(docker_binary)
        (compose_config_matches)
    )

    docker_compose_images = {
        service.image.reference: service.image
        for result in compose_config_matches
        if result.error is None
        for service in result.services.values()
        if service.image is not None
    }

    dockerfile_images = {
        stage.image.reference: stage.image
        for result in dockerfile_matches
        for stage in result.stages
        if stage.image is not None
    }

    docker_images_by_reference = {
        **docker_compose_images,
        **dockerfile_images,
    }

    docker_images = [
        docker_images_by_reference[reference]
        for reference in sorted(docker_images_by_reference)
    ]

    docker_image_matches = (
        get_docker_images_matcher(docker_binary)
        (docker_images)
    )

    docker_compose_matches = DockerComposeMatches(
        configs=compose_config_matches,
        containers=compose_container_matches,
    )

    result = DockerMatches(
        compose=docker_compose_matches,
        dockerfiles=dockerfile_matches,
        images=docker_image_matches,
    )

    return result


def _match_secrets(
    project_root: Path,
    settings: SecretsSettings,
    *,
    ignore: List[str],
) -> SecretMatches:
    content_matches = (
        get_secret_content_matcher(settings.content)
        (project_root, ignore=ignore,)
    )

    file_matches = (
        get_secret_file_matcher(settings.files)
        (project_root, ignore=ignore)
    )

    result = SecretMatches(
        content=content_matches,
        files=file_matches,
    )

    return result


def matches_task(
    project_settings: ProjectSettings,
    matcher_settings: MatchersSettings,
    docker_settings: DockerSettings,
) -> MatchesTaskResult:
    project_root = (
        project_settings.root
        .resolve()
    )

    ignore = project_settings.ignore
    docker_binary = docker_settings.binary

    logger.info(
        "🔄 Collecting project %s",
        project_root,
    )

    docker_matches = _match_docker(
        project_root,
        docker_binary,
        matcher_settings.docker,
        ignore=ignore,
    )

    requirement_matches = (
        get_requirements_matcher(matcher_settings.requirements)
        (project_root, ignore=ignore)
    )

    nginx_matches = (
        get_nginx_matcher(matcher_settings.nginx)
        (project_root, ignore=ignore)
    )

    environment_matches = (
        get_environment_matcher
        (matcher_settings.environment)
        (project_root, ignore=ignore)
    )

    secret_matches = _match_secrets(
        project_root,
        matcher_settings.secrets,
        ignore=ignore,
    )

    result = MatchesTaskResult(
        project=project_root,
        requirements=requirement_matches,
        nginx=nginx_matches,
        environment=environment_matches,
        secrets=secret_matches,
        docker=docker_matches,
    )

    logger.info(
        "✅ Project %s collected",
        project_root,
    )

    return result
