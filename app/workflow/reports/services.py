from html import escape
from typing import List

from workflow.matchers.docker.compose.containers.models import DockerComposeContainerMatch
from workflow.matchers.models import FileMatch

from ..tasks.services.models import ServiceTaskResult
from ..tasks.types import TaskResult


def _format_service_violations(service: ServiceTaskResult) -> str:
    lines: List[str] = []

    for check in service.violations:
        location = None
        container = None

        for node in check.source:
            if isinstance(node, FileMatch) and node.path is not None:
                location = escape(node.path.as_posix())

            if isinstance(node, DockerComposeContainerMatch) and node.container is not None:
                container = node.container.name

        ports: List[str] = []
        for port in check.ports:
            protocol = (
                port.protocol.value
                if port.protocol else "tcp"
            )

            published = (
                escape(port.published)
                if port.published is not None else "не указан"
            )

            if port.published == "0":
                ports.append(
                    f"- Для порта контейнера {port.target}/{escape(protocol)} "
                    f"порт хоста назначается автоматически; такая публикация "
                    f"не включена в перечень разрешённых."
                )
                continue

            binding = f"{published}/{escape(protocol)}"

            if port.host_ip:
                binding = f"{escape(port.host_ip)}:{binding}"

            ports.append(
                f"- Опубликованный порт {binding} не включён в перечень разрешённых. "
                f"Порт контейнера: {port.target}."
            )

        access: List[str] = []
        for variable in sorted(check.secrets.access.environment):
            access.append(f"- Не разрешён доступ к переменной: {escape(variable)}.")

        for path in sorted(check.secrets.access.mounts):
            access.append(f"- Не разрешено монтирование файла: {escape(path.as_posix())}.")

        permissions: List[str] = []
        for path in sorted(check.secrets.permissions.mounts):
            permission = (
                f"- Файл секрета смонтирован с доступом на запись: "
                f"{escape(path.as_posix())}."
            )

            permissions.append(permission)

        if not ports and not access and not permissions:
            continue

        if lines:
            lines.append("")

        if container is None:
            source = (
                location if location is not None
                else "путь не указан"
            )
            lines.append(f"### Конфигурация: {source}")
        else:
            lines.append(f"### Контейнер: {escape(container)}")

            if location is not None:
                lines.extend(["", f"Композиция: {location}"])

        if ports:
            lines.extend(["", "**Опубликованные порты**", "", *ports])

        if access:
            lines.extend(["", "**Доступ к секретам**", "", *access])

        if permissions:
            lines.extend(["", "**Права монтирования**", "", *permissions])

    if not lines:
        return ""

    return "\n".join([
        f"## Сервис {escape(service.name)}",
        "",
        *lines,
    ])


def format_service_results(results: List[TaskResult]) -> str:
    formatted: List[str] = []

    for result in results:
        if not isinstance(result, ServiceTaskResult):
            error_message = (
                f"Unsupported service result: "
                f"{type(result).__name__}"
            )

            raise TypeError(error_message)

        item = _format_service_violations(result)

        if not item:
            continue

        formatted.append(item)

    return "\n\n".join(formatted)
