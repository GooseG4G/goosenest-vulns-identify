import re
from pathlib import Path
from typing import ClassVar, List, Pattern, Set, Tuple, Union

import tree_sitter_bash
from dockerfile import Command, GoIOError, GoParseError, parse_file
from tree_sitter import Language, Parser, Query, QueryCursor

from ..models import DockerError, DockerImage
from .enums import DockerInstruction
from .models import (
    DockerfileAptPackage,
    DockerfileResult,
    DockerfileRun,
    DockerfileStage,
)
from .settings import DockerfileSettings

__all__ = ["DockerfileScanner"]


class DockerfileScanner:
    _shell_language: ClassVar[Language] = Language(
        tree_sitter_bash
        .language()
    )

    _shell_query: ClassVar[Query] = Query(
        _shell_language,
        "(command) @command",
    )

    _install_flags: ClassVar[frozenset[str]] = frozenset({
        "-y", "-q", "-qq", "--yes", "--assume-yes",
        "--no-install-recommends", "--no-install-suggests",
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
        settings: DockerfileSettings,
    ) -> None:
        self._settings = settings
        self._shell_parser = Parser(self._shell_language)

    @property
    def settings(self) -> DockerfileSettings:
        return self._settings

    def _find_files(self, project_root: Path) -> List[Path]:
        filepaths: List[Path] = []

        for filepath in project_root.rglob("*"):
            if not filepath.is_file():
                continue

            relative_path = (
                filepath.relative_to(project_root)
                .as_posix()
            )

            pattern_matches = any(
                pattern.search(relative_path)
                for pattern in self._settings.path_patterns
            )

            if not pattern_matches:
                continue

            filepaths.append(filepath)

        return sorted(filepaths)

    def _parse_stage(
        self,
        instruction: Command,
        aliases: Set[str],
    ) -> DockerfileStage:
        arguments = instruction.value

        if not arguments:
            raise ValueError("Invalid 'FROM' instruction format")

        value = " ".join(arguments)

        matches = (
            self._stage_pattern
            .fullmatch(value)
        )

        if matches is None:
            raise ValueError("Invalid 'FROM' instruction format")

        data = matches.groupdict()

        source = data["source"]
        alias = data["alias"]

        image = (
            source
            if source not in aliases
            and source != "scratch"
            and "$" not in source
            else None
        )

        stage = DockerfileStage(
            line=instruction.start_line,
            reference=instruction.original,
            image=image,
            alias=alias,
        )

        return stage

    def _parse_stages(
        self,
        instructions: List[Command],
    ) -> List[DockerfileStage]:
        stages: List[DockerfileStage] = []
        aliases: Set[str] = set()

        for instruction in instructions:
            is_from_instruction = (
                instruction.cmd.upper()
                == DockerInstruction.FROM
            )

            if not is_from_instruction:
                continue

            try:
                stage = self._parse_stage(
                    instruction,
                    aliases
                )

            except ValueError as error:
                stage = DockerfileStage(
                    line=instruction.start_line,
                    error=DockerError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            stages.append(stage)

            if stage.alias is None:
                continue

            aliases.add(stage.alias)

        return stages

    def _parse_installs(
        self,
        command: Tuple[str, ...],
    ) -> List[DockerfileAptPackage]:
        arguments: List[str] = []

        for argument in command[1:]:
            if argument in self._install_flags:
                continue

            if argument.startswith("-"):
                return []

            arguments.append(argument)

        if not arguments:
            return []

        if arguments[0] != "install":
            return []

        installs: List[DockerfileAptPackage] = []

        for value in arguments[1:]:
            matches = (
                self._package_pattern
                .fullmatch(value)
            )

            if matches is None:
                continue

            package = matches.groupdict()
            version = package.get("version", None)

            install = DockerfileAptPackage(
                name=package["name"],
                version=version,
                pinned=(version is not None),
            )

            installs.append(install)

        return installs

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

    def _parse_packages(
        self,
        commands: List[Tuple[str, ...]],
    ) -> List[DockerfileAptPackage]:
        packages: List[DockerfileAptPackage] = []

        for command in commands:
            if not command:
                continue

            is_apt_command = (
                command[0] in {
                    "apt",
                    "apt-get",
                }
            )

            if not is_apt_command:
                continue

            installs = self._parse_installs(command)
            packages.extend(installs)

        return packages

    def _parse_run(self, instruction: Command) -> DockerfileRun:
        run = DockerfileRun(
            line=instruction.start_line,
            reference=instruction.original,
        )

        try:
            commands = (
                [instruction.value] if instruction.json
                else self._parse_shell(" ".join(instruction.value))
            )

            packages = self._parse_packages(commands)
            run.packages = packages

        except ValueError as error:
            run.error = DockerError(
                type=type(error).__name__,
                message=str(error),
            )

        return run

    def _parse_runs(
        self,
        instructions: List[Command],
    ) -> List[DockerfileRun]:
        runs: List[DockerfileRun] = []

        for instruction in instructions:
            is_run_instruction = (
                instruction.cmd.upper()
                == DockerInstruction.RUN
            )

            if not is_run_instruction:
                continue

            run = self._parse_run(instruction)
            runs.append(run)

        return runs

    def _parse_file(self, filepath: Path) -> DockerfileResult:
        instructions = parse_file(str(filepath))

        stages = self._parse_stages(instructions)
        runs = self._parse_runs(instructions)

        result = DockerfileResult(
            file=filepath,
            stages=stages,
            runs=runs,
        )

        return result

    def exec(self, project_root: Path) -> List[DockerfileResult]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        results: List[DockerfileResult] = []

        for filepath in self._find_files(project_root):
            try:
                result = self._parse_file(filepath)

            except (OSError, ValueError, GoIOError, GoParseError) as error:
                result = DockerfileResult(
                    file=filepath,
                    error=DockerError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results
