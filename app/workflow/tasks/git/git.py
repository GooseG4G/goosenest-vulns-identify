from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Generator, Iterator, List, Optional, Set, Tuple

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


@contextmanager
def _clone_git_branch(
    git: Git,
    project_root: Path,
    *,
    branch: Optional[str],
    depth: int,
) -> Generator[Tuple[Path, str], None, None]:
    project_root = project_root.resolve()

    if not (project_root / ".git").exists():
        raise ValueError("Git repository not found in project root")

    args = ["rev-parse", "--show-toplevel"]

    stdout = git.execute(
        *args,
        cwd=project_root,
    )

    repository_root = Path(stdout.strip()).resolve()

    if repository_root != project_root:
        raise ValueError("Project root must be the Git repository root")

    if branch is None:
        args = ["symbolic-ref", "--quiet", "--short", "HEAD"]

        stdout = git.execute(
            *args,
            cwd=project_root,
        )

        branch = stdout.strip()

    args = ["show-ref", "--verify", "--quiet", f"refs/heads/{branch}"]
    git.execute(
        *args,
        cwd=repository_root,
    )

    with TemporaryDirectory() as directory:
        temporary_root = Path(directory)
        clone_root = temporary_root / "repository"

        args = [
            "clone",
            "--single-branch",
            "--no-checkout",
            f"--branch={branch}",
            f"--depth={depth}",
            "--", repository_root.as_uri(), str(clone_root),
        ]

        git.execute(
            *args,
            cwd=temporary_root,
        )

        yield clone_root, branch


def _iter_git_commits(git: Git, project_root: Path) -> Iterator[str]:
    args = ["rev-list", "--reverse", "HEAD"]

    stdout = git.execute(
        *args,
        cwd=project_root,
    )

    for commit in stdout.splitlines():
        args = ["checkout", "--quiet", "--detach", commit]

        git.execute(
            *args,
            cwd=project_root,
        )

        yield commit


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

    with _clone_git_branch(
        git,
        project_root,
        branch=project_settings.branch,
        depth=git_settings.depth,
    ) as clone:
        clone_root, branch = clone

        for commit in _iter_git_commits(git, clone_root):
            snapshot_root = clone_root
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
