import re
import shlex
from pathlib import Path
from typing import ClassVar, List, Optional, Pattern

from debian.debian_support import Version
from dockerfile import Command, GoIOError, GoParseError, parse_file

from ..models import DockerError, DockerImage
from .enums import DockerInstruction
from .models import DockerfilePackage, DockerfileResult, DockerfileStage
from .settings import DockerfileSettings

__all__ = ["DockerfileScanner"]



class DockerfileScanner:
    def __init__(
        self,
        settings: DockerfileSettings,
    ) -> None:
        self._settings = settings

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

            if pattern_matches:
                filepaths.append(filepath)

        return sorted(filepaths)

    def _parse_stage(
        self,
        instruction: Command,
        stage_names: set[str],
    ) -> DockerfileStage:
        tokens = list(instruction.value)
        
        if len(tokens) not in (1, 3):
            raise ValueError("FROM must contain a source and optional AS alias")

        name = None
        if len(tokens) == 3:
            if tokens[1].upper() != "AS":
                raise ValueError("FROM stage alias must follow AS")
            name = tokens[2]

        reference = tokens[0]
        image = None
        if reference not in stage_names and reference != "scratch" and "$" not in reference:
            image = reference

        return DockerfileStage(
            line=instruction.start_line,
            reference=reference,
            image=image,
            name=name,
        )

    def _parse_stages(
        self,
        instructions: List[Command],
    ) -> List[DockerfileStage]:
        stages: List[DockerfileStage] = []
        stage_names: set[str] = set()

        for instruction in instructions:
            if instruction.cmd.upper() != DockerInstruction.FROM:
                continue

            try:
                stage = self._parse_stage(instruction, stage_names)
            except ValueError as error:
                stage = DockerfileStage(
                    line=instruction.start_line,
                    error=DockerError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            stages.append(stage)
            if stage.name is not None:
                stage_names.add(stage.name)

        return stages

    def _parse_package(
        self,
        value: str,
        number: int,
    ) -> Optional[DockerfilePackage]:
        if any(character in value for character in "$`*?[]/"):
            return None

        name, separator, version = value.partition("=")

        if not re.fullmatch(r"[a-z0-9][a-z0-9+.-]*(?::[a-z0-9-]+)?", name):
            raise ValueError(f"Invalid Debian package name: {name}")

        if separator:
            if not re.match(r"^(?:[0-9]+:)?[0-9]", version):
                raise ValueError(f"Invalid Debian version: {version}")

            Version(version)

        return DockerfilePackage(
            line=number,
            name=name,
            version=version if separator else None,
            pinned=bool(separator),
        )

    def _parse_install(
        self,
        tokens: List[str],
        number: int,
    ) -> List[DockerfilePackage]:
        packages: List[DockerfilePackage] = []

        if not tokens or tokens[0] not in ("apt", "apt-get"):
            return packages

        flags = {"-y", "-q", "-qq", "--yes", "--assume-yes",
                 "--no-install-recommends", "--no-install-suggests"}
        arguments = tokens[1:]

        while arguments and arguments[0] in flags:
            arguments = arguments[1:]

        if not arguments or arguments[0] != "install":
            return packages

        arguments = arguments[1:]

        # Unknown options may consume the following token; skip the command.
        if any(token.startswith("-") and token not in flags for token in arguments):
            return packages

        for token in arguments:
            if token in flags:
                continue

            try:
                package = self._parse_package(token, number)

            except ValueError as error:
                package = DockerfilePackage(
                    line=number,
                    error=DockerError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            if package is None:
                continue

            packages.append(package)

        return packages

    def _parse_run(
        self,
        instruction: Command,
    ) -> List[List[str]]:
        if instruction.json:
            return [list(instruction.value)]

        value = " ".join(instruction.value)

        # Do not interpret substitutions, heredocs, pipelines or control flow.
        if any(marker in value for marker in ("$(", "`", "<<")):
            return []

        lexer = shlex.shlex(value, posix=True, punctuation_chars=";&|<>()")
        lexer.whitespace_split = True
        tokens = list(lexer)

        if any(token in ("if", "then", "for", "while", "case", "do") for token in tokens):
            return []

        if any(token and all(char in ";&|<>()" for char in token)
               and token not in ("&&", ";") for token in tokens):
            return []

        commands: List[List[str]] = []
        command: List[str] = []

        for token in [*tokens, ";"]:
            if token in ("&&", ";"):
                if command:
                    commands.append(command)

                command = []
                continue

            command.append(token)

        return commands

    def _parse_packages(self, instruction: Command) -> List[DockerfilePackage]:
        packages: List[DockerfilePackage] = []
        commands = self._parse_run(instruction)

        for command in commands:
            command_packages = self._parse_install(command, instruction.start_line)
            packages.extend(command_packages)

        return packages

    def _parse_file(self, filepath: Path) -> DockerfileResult:
        result = DockerfileResult(file=filepath)
        instructions = parse_file(str(filepath))

        result.stages = self._parse_stages(instructions)
        stage_index = -1

        for instruction in instructions:
            number = instruction.start_line

            if instruction.cmd.upper() == DockerInstruction.FROM:
                stage_index += 1

            if instruction.cmd.upper() != DockerInstruction.RUN:
                continue

            current_stage = stage_index if stage_index >= 0 else None

            try:
                packages = self._parse_packages(instruction)

            except ValueError as error:
                packages = [DockerfilePackage(
                    line=number,
                    stage=current_stage,
                    error=DockerError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )]

            for package in packages:
                package.stage = current_stage

            result.packages.extend(packages)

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
