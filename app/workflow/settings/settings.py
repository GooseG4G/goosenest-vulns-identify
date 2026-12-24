from functools import lru_cache

import yaml

from pydantic import BaseModel, Field

from .matchers import MatchersSettings
from .project import ProjectSettings
from .secrets import SecretsSettings
from .tasks import TasksSettings

from environment import get_app_environment
from integrations.docker.settings import DockerSettings
from integrations.git.settings import GitSettings

__all__ = ["WorkflowSettings", "get_workflow_settings"]


class WorkflowSettings(BaseModel):
    docker: DockerSettings = Field(
        default_factory=DockerSettings,
        description="Docker executable settings",
    )

    git: GitSettings = Field(
        default_factory=GitSettings,
        description="Git executable settings",
    )

    project: ProjectSettings = Field(
        ...,
        description="Project analysis settings",
    )

    matchers: MatchersSettings = Field(
        default_factory=MatchersSettings,
        description="File matching settings",
    )

    secrets: SecretsSettings = Field(
        default_factory=SecretsSettings,
        description="Secret detection settings",
    )

    tasks: TasksSettings = Field(
        default_factory=TasksSettings,
        description="Task settings",
    )


@lru_cache(maxsize=1)
def get_workflow_settings() -> WorkflowSettings:
    environment = get_app_environment()

    with environment.settings_path.open(encoding="utf-8") as stream:
        data = yaml.safe_load(stream)

    settings = WorkflowSettings.model_validate(data)

    return settings
