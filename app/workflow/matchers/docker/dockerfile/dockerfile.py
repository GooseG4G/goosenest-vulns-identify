import re

from pathlib import Path
from typing import ClassVar, List, Optional, Pattern, Set, Tuple, Union

from packaging.requirements import Requirement
from dockerfile import Command, GoIOError, GoParseError, parse_file

import tree_sitter_bash
from tree_sitter import Language, Parser, Query, QueryCursor

from .models import (
    DockerfileMatch,
    DockerfileRunMatch,
    DockerfileStageMatch,
)

from .enums import DockerInstruction
from .settings import DockerfileMatcherSettings

from ...models import MatchError

from ... import Matcher
from ...packages.declarations.models import PackageDeclarationMatch, PackageDeclarationsMatch

__all__ = ["DockerfileMatcher", "get_dockerfile_matcher"]


class DockerfileMatcher(Matcher):
    _shell_language: ClassVar[Language] = Language(
        tree_sitter_bash
        .language()
    )

    _shell_query: ClassVar[Query] = Query(
        _shell_language,
        "(command) @command",
    )

    _apt_commands: ClassVar[List[Tuple[str, ...]]] = [
        ("apt",),
        ("apt-get",),
    ]

    _apt_install_flags: ClassVar[frozenset[str]] = frozenset({
        "-y", "-q", "-qq", "--yes", "--assume-yes",
        "--no-install-recommends", "--no-install-suggests",
    })

    _pip_commands: ClassVar[List[Tuple[str, ...]]] = [
        ("pip",),
        ("pip3",),
        ("python", "-m", "pip"),
        ("python3", "-m", "pip"),
    ]

    _pip_install_flags: ClassVar[frozenset[str]] = frozenset({
        "--isolated", "--no-input", "--disable-pip-version-check",
        "--no-cache-dir", "--no-deps",
        "--upgrade", "-U", "--pre",
    })

    _stage_pattern: ClassVar[Pattern[str]] = re.compile(
        r"^(?P<source>\S+)"
        r"(?:\s+AS\s+(?P<alias>\S+))?$",
        re.IGNORECASE,
    )

    _package_pattern: ClassVar[Pattern[str]] = re.compile(
        r"^(?P<name>[^=$`*?\[\]/]+)"
        r"(?:=(?P<version>[^$`*?\[\]/]*))?$",
    )

    def __init__(
        self,
        settings: DockerfileMatcherSettings,
    ) -> None:
        self._settings = settings
        self._shell_parser = Parser(self._shell_language)

    @property
    def settings(self) -> DockerfileMatcherSettings:
        return self._settings

    def _parse_docker_stage(
        self,
        instruction: Command,
        aliases: Set[str],
    ) -> DockerfileStageMatch:
        arguments = instruction.value

        if not arguments:
            raise ValueError("Unexpected stage format")

        value = " ".join(arguments)

        matches = (
            self._stage_pattern
            .fullmatch(value)
        )

        if matches is None:
            raise ValueError("Unexpected stage format")

        data = matches.groupdict()

        source = data.get("source", None)
        alias = data.get("alias", None)

        image = (
            source
            if source is not None
            and source not in aliases
            and source != "scratch"
            and "$" not in source
            else None
        )

        stage = DockerfileStageMatch(
            line=instruction.start_line,
            reference=instruction.original,
            image=image,
            alias=alias,
        )

        return stage

    def _parse_docker_stages(
        self,
        instructions: List[Command],
    ) -> List[DockerfileStageMatch]:
        stages: List[DockerfileStageMatch] = []
        aliases: Set[str] = set()

        for instruction in instructions:
            is_from_instruction = (
                instruction.cmd.upper()
                == DockerInstruction.FROM
            )

            if not is_from_instruction:
                continue

            try:
                stage = self._parse_docker_stage(
                    instruction,
                    aliases
                )

            except ValueError as error:
                stage = DockerfileStageMatch(
                    line=instruction.start_line,
                    reference=instruction.original,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            stages.append(stage)

            if stage.alias is None:
                continue

            aliases.add(stage.alias)

        return stages

    def _parse_apt_install(
        self,
        value: str,
    ) -> PackageDeclarationMatch:
        matches = (
            self._package_pattern
            .fullmatch(value)
        )

        if matches is None:
            raise ValueError("Unexpected apt package declaration")

        package = matches.groupdict()
        version = package.get("version", None)

        install = PackageDeclarationMatch(
            reference=value,
            name=package["name"],
            version=version,
            pinned=(version is not None),
        )

        return install

    def _parse_apt_installs(
        self,
        command: Tuple[str, ...],
    ) -> List[PackageDeclarationMatch]:
        arguments: List[str] = []

        for argument in command:
            if argument in self._apt_install_flags:
                continue

            if argument.startswith("-"):
                raise ValueError(f"Unexpected apt option: {argument}")

            arguments.append(argument)

        installs: List[PackageDeclarationMatch] = []

        if not arguments:
            return installs

        action, *values = arguments

        if action != "install":
            return installs

        for value in values:
            try:
                install = self._parse_apt_install(value)

            except ValueError as error:
                install = PackageDeclarationMatch(
                    reference=value,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            installs.append(install)

        return installs

    def _parse_apt_packages(
        self,
        commands: List[Tuple[str, ...]],
    ) -> List[PackageDeclarationMatch]:
        packages: List[PackageDeclarationMatch] = []

        for command in commands:
            if not command:
                continue

            prefix = next((
                prefix for prefix in self._apt_commands
                if command[:len(prefix)] == prefix
            ), None,)

            if prefix is None:
                continue

            command = command[len(prefix):]

            installs = self._parse_apt_installs(command)
            packages.extend(installs)

        return packages

    def _parse_run_apt(
        self,
        commands: List[Tuple[str, ...]],
    ) -> PackageDeclarationsMatch:
        try:
            packages = self._parse_apt_packages(commands)
            result = PackageDeclarationsMatch(packages=packages,)

        except ValueError as error:
            result = PackageDeclarationsMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                ),
            )

        return result

    def _parse_pip_version(
        self,
        requirement: Requirement,
    ) -> Optional[str]:
        for item in requirement.specifier:
            exact_match = (
                item.operator == "===" or (
                    item.operator == "=="
                    and "*" not in item.version
                )
            )

            if not exact_match:
                continue

            matches = requirement.specifier.contains(
                item.version,
                prereleases=True,
            )

            if not matches:
                raise ValueError("Invalid package version specifier")

            return item.version

        return None

    def _parse_pip_install(
        self,
        value: str,
    ) -> PackageDeclarationMatch:
        requirement = Requirement(value)

        if requirement.url is not None:
            raise ValueError("Unexpected package declaration")

        version = self._parse_pip_version(requirement)

        install = PackageDeclarationMatch(
            reference=value,
            name=requirement.name,
            version=version,
            specifier=sorted(str(item) for item in requirement.specifier),
            pinned=(version is not None),
        )

        return install

    def _parse_pip_installs(
        self,
        command: Tuple[str, ...],
    ) -> List[PackageDeclarationMatch]:
        arguments: List[str] = []

        for argument in command:
            if argument in self._pip_install_flags:
                continue

            if argument.startswith("-"):
                raise ValueError(f"Unexpected pip option: {argument}")

            arguments.append(argument)

        installs: List[PackageDeclarationMatch] = []

        if not arguments:
            return installs

        action, *values = arguments

        if action != "install":
            return installs

        for value in values:
            try:
                install = self._parse_pip_install(value)

            except ValueError as error:
                install = PackageDeclarationMatch(
                    reference=value,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            installs.append(install)

        return installs

    def _parse_pip_packages(
        self,
        commands: List[Tuple[str, ...]],
    ) -> List[PackageDeclarationMatch]:
        packages: List[PackageDeclarationMatch] = []

        for command in commands:
            if not command:
                continue

            prefix = next((
                prefix for prefix in self._pip_commands
                if command[:len(prefix)] == prefix
            ), None,)

            if prefix is None:
                continue

            command = command[len(prefix):]

            installs = self._parse_pip_installs(command)
            packages.extend(installs)

        return packages

    def _parse_run_pip(
        self,
        commands: List[Tuple[str, ...]],
    ) -> PackageDeclarationsMatch:
        try:
            packages = self._parse_pip_packages(commands)
            result = PackageDeclarationsMatch(packages=packages,)

        except ValueError as error:
            result = PackageDeclarationsMatch(
                error=MatchError(
                    type=type(error).__name__,
                    message=str(error),
                ),
            )

        return result

    def _parse_shell(self, command: Union[str, bytes]) -> List[Tuple[str, ...]]:
        command = (
            command if isinstance(command, bytes)
            else command.encode("utf-8")
        )

        tree = self._shell_parser.parse(command)

        if tree.root_node.has_error:
            raise ValueError("Invalid shell syntax")

        captures = (
            QueryCursor(self._shell_query)
            .captures(tree.root_node)
        )

        commands: List[Tuple[str, ...]] = []

        for node in captures.get("command", []):
            words: List[str] = []

            for child in node.named_children:
                is_shell_argument = (
                    child.type in {
                        "command_name", "word",
                        "raw_string", "string",
                    }
                )

                if not is_shell_argument:
                    continue

                word = (
                    command[child.start_byte:child.end_byte]
                    .decode("utf-8")
                )

                is_quoted_argument = (
                    child.type in {
                        "raw_string",
                        "string",
                    }
                )

                if is_quoted_argument:
                    word = word[1:-1]

                words.append(word)

            if not words:
                continue

            commands.append(tuple(words))

        return commands

    def _parse_docker_run(self, instruction: Command) -> DockerfileRunMatch:
        run = DockerfileRunMatch(
            line=instruction.start_line,
            reference=instruction.original,
        )

        try:
            commands = (
                [instruction.value] if instruction.json
                else self._parse_shell(" ".join(instruction.value))
            )

            run.apt = self._parse_run_apt(commands)
            run.pip = self._parse_run_pip(commands)

        except ValueError as error:
            run.error = MatchError(
                type=type(error).__name__,
                message=str(error),
            )

        return run

    def _parse_docker_runs(
        self,
        instructions: List[Command],
    ) -> List[DockerfileRunMatch]:
        runs: List[DockerfileRunMatch] = []

        for instruction in instructions:
            is_run_instruction = (
                instruction.cmd.upper()
                == DockerInstruction.RUN
            )

            if not is_run_instruction:
                continue

            run = self._parse_docker_run(instruction)
            runs.append(run)

        return runs

    def _parse_file(self, filepath: Path) -> DockerfileMatch:
        instructions = parse_file(str(filepath))

        stages = self._parse_docker_stages(instructions)
        runs = self._parse_docker_runs(instructions)

        result = DockerfileMatch(
            path=filepath,
            stages=stages,
            runs=runs,
        )

        return result

    def __call__(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[DockerfileMatch]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        results: List[DockerfileMatch] = []
        ignore = [*(ignore or []), *self._settings.ignore]

        for filepath in sorted(self._walk_root(project_root, self._settings.match, ignore)):
            try:
                result = self._parse_file(filepath)

            except (OSError, ValueError, GoIOError, GoParseError) as error:
                result = DockerfileMatch(
                    path=filepath,
                    error=MatchError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results


def get_dockerfile_matcher(
    settings: Optional[DockerfileMatcherSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> DockerfileMatcher:
    settings = (
        settings if settings is not None
        else DockerfileMatcherSettings()
    )

    overrides = {
        "match": match,
        "ignore": ignore,
    }

    overrides = {
        key: value for key, value in overrides.items()
        if value is not None
    }

    if overrides:
        settings = DockerfileMatcherSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    scanner = DockerfileMatcher(settings=settings)
    return scanner
