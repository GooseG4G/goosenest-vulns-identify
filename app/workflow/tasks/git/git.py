from pathlib import Path
from typing import List, Set

from .models import GitTaskCommit, GitTaskResult, GitTaskSecrets

from ..matches.models import MatchesTaskResult, SecretMatches

from integrations.git import Git, get_git
from workflow.matchers.secrets.content import get_secret_content_matcher
from workflow.matchers.secrets.content.models import SecretsContentMatch
from workflow.matchers.secrets.files import get_secret_file_matcher
from workflow.matchers.secrets.files.models import SecretFileMatch
from workflow.settings.git import GitSettings
from workflow.settings.matchers.secrets import SecretsSettings
from workflow.settings.project import ProjectSettings
from workflow.secrets.files import get_secret_files

__all__ = ["git_task"]


def _tracked_git_paths(git: Git, project_root: Path) -> Set[Path]:
    args = [
        "ls-files", "--cached",
        "-z", "--", ".",
    ]

    stdout = git.execute(
        *args,
        cwd=project_root,
    )

    return {Path(path) for path in stdout.split("\0") if path}


def _get_git_secrets(
    project_root: Path,
    *,
    secret_matches: SecretMatches,
    tracked_paths: Set[Path],
) -> GitTaskSecrets:
    files: List[SecretFileMatch] = []

    secret_filepaths = get_secret_files(
        secret_matches.content,
        secret_matches.files,
    )

    for file_match in secret_matches.files:
        if file_match.path is None:
            continue

        if file_match.path.resolve() not in secret_filepaths:
            continue

        if not file_match.path.is_relative_to(project_root):
            continue

        path = file_match.path.relative_to(project_root)

        if path not in tracked_paths:
            continue

        update = {"path": path}
        result = file_match.model_copy(update=update)

        files.append(result)

    content: List[SecretsContentMatch] = []

    for file_match in secret_matches.content:
        if file_match.path is None:
            continue

        if not file_match.path.is_relative_to(project_root):
            continue

        path = file_match.path.relative_to(project_root)

        if path not in tracked_paths:
            continue

        result = (
            file_match.model_copy
            (update={"path": path})
        )

        content.append(result)

    result = GitTaskSecrets(
        files=files,
        content=content,
    )

    return result


def git_task(
    matches_result: MatchesTaskResult,
    project_settings: ProjectSettings,
    git_settings: GitSettings,
    matcher_settings: SecretsSettings,
) -> GitTaskResult:
    project_root = project_settings.root.resolve()
    git = get_git(binary=git_settings.binary)

    tracked_paths = _tracked_git_paths(git, project_root)
    secrets = _get_git_secrets(
        project_root,
        secret_matches=matches_result.secrets,
        tracked_paths=tracked_paths,
    )

    history = []

    with git.clone(
        project_root,
        branch=project_settings.branch,
        depth=git_settings.depth,
    ) as clone:
        branch = clone.branch

        for commit in clone:
            clone.checkout(commit)
            snapshot_root = clone.root
            commit_secrets = GitTaskSecrets()

            if snapshot_root.is_dir():
                content = get_secret_content_matcher(matcher_settings.content)(
                    snapshot_root,
                    ignore=project_settings.ignore,
                )
                files = get_secret_file_matcher(matcher_settings.files)(
                    snapshot_root,
                    ignore=project_settings.ignore,
                )
                matches = SecretMatches(content=content, files=files)
                tracked_paths = _tracked_git_paths(git, snapshot_root)
                commit_secrets = _get_git_secrets(
                    snapshot_root,
                    secret_matches=matches,
                    tracked_paths=tracked_paths,
                )

            result = GitTaskCommit(id=commit, secrets=commit_secrets)
            history.append(result)

    result = GitTaskResult(branch=branch, secrets=secrets, history=history)
    return result
