from functools import lru_cache

import yaml

from pydantic import BaseModel, Field

from .git import GitSettings
from .matchers import MatchersSettings
from .project import ProjectSettings
from .tasks import TasksSettings

from environment import get_app_environment
from matchers.docker.settings import DockerSettings

__all__ = ["Settings", "get_app_settings"]


class Settings(BaseModel):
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

    tasks: TasksSettings = Field(
        default_factory=TasksSettings,
        description="Task settings",
    )


@lru_cache(maxsize=1)
def get_app_settings() -> Settings:
    environment = get_app_environment()

    with environment.settings_path.open(encoding="utf-8") as stream:
        data = yaml.safe_load(stream)

    settings = Settings.model_validate(data)

    return settings
