from html import escape
from typing import List

from workflow.matchers.secrets.content.models import SecretsContentMatch
from workflow.matchers.secrets.content.enums import SecretContentType

from ..tasks.git.models import GitTaskResult
from ..tasks.types import TaskResult


def _format_git_secrets(secrets: List[SecretsContentMatch]) -> List[str]:
    lines: List[str] = []
    types = {
        SecretContentType.PRIVATE_KEY: "закрытый ключ",
        SecretContentType.SECRET_KEYWORD: "ключевое слово секрета",
        SecretContentType.JSON_WEB_TOKEN: "JSON Web Token",
        SecretContentType.BASIC_AUTH_CREDENTIALS: "учётные данные Basic Auth",
        SecretContentType.PUBLIC_IP: "публичный IPv4-адрес",
        SecretContentType.HEX_HIGH_ENTROPY_STRING: "шестнадцатеричная строка с высокой энтропией",
        SecretContentType.BASE64_HIGH_ENTROPY_STRING: "строка Base64 с высокой энтропией",
    }

    for match in secrets:
        if match.path is None:
            continue

        path = escape(match.path.as_posix())
        findings: List[str] = []

        for secret in match.matches:
            location = "строка не указана"

            if secret.line is not None:
                location = f"строка {secret.line}"

            kind = (
                types.get(secret.type, str(secret.type))
                if secret.type is not None else "потенциальный секрет"
            )

            reference = (
                f" – {escape(secret.reference)}"
                if secret.reference is not None else ""
            )

            findings.append(f"- {location}: {escape(kind)}{reference}")

        if not findings:
            continue

        if lines:
            lines.append("")

        content = [f"### {path}", "", *findings]
        lines.extend(content)

    return lines


def _format_git_result(git: GitTaskResult) -> str:
    lines = [f"Ветвь: {escape(git.branch)}"]
    current = _format_git_secrets(git.secrets)

    if current:
        content = ["", "## Текущие отслеживаемые файлы", "", *current]
        lines.extend(content)

    for commit in git.history:
        history = _format_git_secrets(commit.secrets)

        if not history:
            continue

        content = ["", f"## Коммит {escape(commit.id)}", "", *history]
        lines.extend(content)

    return "\n".join(lines)


def format_git_results(results: List[TaskResult]) -> str:
    formatted: List[str] = []

    for result in results:
        if not isinstance(result, GitTaskResult):
            error_message = (
                f"Unsupported Git result: "
                f"{type(result).__name__}"
            )

            raise TypeError(error_message)

        formatted.append(_format_git_result(result))

    return "\n\n".join(formatted)
