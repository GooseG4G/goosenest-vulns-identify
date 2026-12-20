import logging
from pathlib import Path
from typing import List

from .models import MatchesTaskResult, DockerCollect, SecretCollect

from workflow.matchers.docker.settings import DockerSettings
from workflow.matchers.docker.compose import get_docker_compose_matcher
from workflow.matchers.docker.dockerfile import get_dockerfile_matcher
from workflow.matchers.docker.image import get_docker_image_matcher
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
) -> DockerCollect:
    docker_compose_results = (
        get_docker_compose_matcher(
            docker_binary=docker_binary,
            settings=settings.compose,
        )
        .exec(project_root, ignore=ignore)
    )

    dockerfile_results = (
        get_dockerfile_matcher(settings=settings.dockerfile).exec(
            project_root=project_root,
            ignore=ignore,
        )
    )

    docker_compose_images = {
        service.image.reference: service.image
        for result in docker_compose_results
        if result.config is not None
        for service in result.config.services.values()
        if service.image is not None
    }

    dockerfile_images = {
        stage.image.reference: stage.image
        for result in dockerfile_results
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

    docker_image_results = (
        get_docker_image_matcher(docker_binary=docker_binary)
        .exec(docker_images)
    )

    result = DockerCollect(
        compose=docker_compose_results,
        dockerfiles=dockerfile_results,
        images=docker_image_results,
    )

    return result


def _match_secrets(
    project_root: Path,
    settings: SecretsSettings,
    *,
    ignore: List[str],
) -> SecretCollect:
    content_results = (
        get_secret_content_matcher(settings=settings.content).exec(
            project_root=project_root,
            ignore=ignore,
        )
    )

    secret_file_results = (
        get_secret_file_matcher(settings=settings.files).exec(
            project_root=project_root,
            ignore=ignore,
        )
    )

    result = SecretCollect(
        content=content_results,
        files=secret_file_results,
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

    docker_result = _match_docker(
        project_root,
        docker_binary,
        matcher_settings.docker,
        ignore=ignore,
    )

    requirement_results = (
        get_requirements_matcher(settings=matcher_settings.requirements).exec(
            project_root=project_root,
            ignore=ignore,
        )
    )

    nginx_results = (
        get_nginx_matcher(settings=matcher_settings.nginx).exec(
            project_root=project_root,
            ignore=ignore,
        )
    )

    environment_results = (
        get_environment_matcher(settings=matcher_settings.environment).exec(
            project_root=project_root,
            ignore=ignore,
        )
    )

    secret_result = _match_secrets(
        project_root,
        matcher_settings.secrets,
        ignore=ignore,
    )

    result = MatchesTaskResult(
        project=project_root,
        requirements=requirement_results,
        nginx=nginx_results,
        environment=environment_results,
        secrets=secret_result,
        docker=docker_result,
    )

    logger.info(
        "✅ Project %s collected",
        project_root,
    )

    return result
