from pathlib import Path
from typing import List, Optional, Set

from .models import GitTaskCommit, GitTaskResult

from ..matches.models import MatchesTaskResult

from integrations.git import get_git
from integrations.git.clone import GitClone
from integrations.git.settings import GitSettings
from workflow.matchers.secrets.content import get_secret_content_matcher
from workflow.matchers.secrets.content.models import SecretsContentMatch
from workflow.matchers.secrets.content.settings import SecretContentMatcherSettings
from workflow.settings.project import ProjectSettings

__all__ = ["git_task"]


def _get_git_secret(
    project_root: Path,
    *,
    content_match: SecretsContentMatch,
    tracked_paths: Set[Path],
) -> Optional[SecretsContentMatch]:
    if content_match.error is not None:
        return None

    if content_match.path is None:
        return None

    if not content_match.matches:
        return None

    is_valid_path = (
        content_match.path
        .is_relative_to(project_root)
    )

    if not is_valid_path:
        return None

    path = (
        content_match.path
        .relative_to(project_root)
    )

    if path not in tracked_paths:
        return None

    result = (
        content_match.model_copy
        (update={"path": path})
    )

    return result


def _get_git_secrets(
    project_root: Path,
    *,
    content_matches: List[SecretsContentMatch],
    tracked_paths: Set[Path],
) -> List[SecretsContentMatch]:
    results: List[SecretsContentMatch] = []

    for content_match in content_matches:
        result = _get_git_secret(
            project_root,
            content_match=content_match,
            tracked_paths=tracked_paths,
        )

        if result is None:
            continue

        results.append(result)

    return results


def _get_git_commit(
    clone: GitClone,
    commit: str,
    *,
    matcher_settings: SecretContentMatcherSettings,
    ignore: List[str],
) -> Optional[GitTaskCommit]:
    clone.checkout(commit)

    if not clone.root.is_dir():
        return None

    content = get_secret_content_matcher(matcher_settings)(
        clone.root,
        ignore=ignore,
    )

    tracked_paths = clone.tracked()

    secrets = _get_git_secrets(
        clone.root,
        content_matches=content,
        tracked_paths=tracked_paths,
    )

    if not secrets:
        return None

    result = GitTaskCommit(
        id=commit,
        secrets=secrets,
    )

    return result


def _get_git_commits(
    clone: GitClone,
    *,
    matcher_settings: SecretContentMatcherSettings,
    ignore: List[str],
) -> List[GitTaskCommit]:
    results: List[GitTaskCommit] = []

    for commit in clone.commits():
        result = _get_git_commit(
            clone,
            commit,
            matcher_settings=matcher_settings,
            ignore=ignore,
        )

        if result is None:
            continue

        results.append(result)

    return results


def git_task(
    matches_result: MatchesTaskResult,
    project_settings: ProjectSettings,
    git_settings: GitSettings,
    matcher_settings: SecretContentMatcherSettings,
) -> GitTaskResult:
    project_root = project_settings.root.resolve()
    git = get_git(binary=git_settings.binary)

    tracked_paths = git.tracked(project_root)

    secrets = _get_git_secrets(
        project_root,
        content_matches=matches_result.secrets.content,
        tracked_paths=tracked_paths,
    )

    manager = git.clone(
        project_root,
        branch=project_settings.branch,
        depth=git_settings.depth,
    )

    with manager as clone:
        history = _get_git_commits(
            clone,
            matcher_settings=matcher_settings,
            ignore=project_settings.ignore,
        )

        branch = clone.branch

    result = GitTaskResult(
        branch=branch,
        secrets=secrets,
        history=history,
    )

    return result
