from typing import Any, Sequence

class Command:
    cmd: str
    value: tuple[str, ...]
    flags: tuple[str, ...]
    json: bool
    start_line: int
    end_line: int

class GoIOError(OSError): ...
class GoParseError(ValueError): ...

def parse_file(filename: str) -> list[Command]: ...
