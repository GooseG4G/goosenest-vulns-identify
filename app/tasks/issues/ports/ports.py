from typing import List, Optional

from .models import PortIssue
from .settings import PortsSettings

from ...collect.models import DockerCollect

__all__ = ["ports_task"]


def ports_task(
    docker_collect: DockerCollect,
    settings: Optional[PortsSettings] = None,
) -> List[PortIssue]:
    settings = (
        settings if settings is not None
        else PortsSettings()
    )

    results: List[PortIssue] = []

    for compose in docker_collect.compose:
        if compose.config is None or compose.error is not None:
            continue

        for name, service in compose.config.services.items():
            service_settings = settings.services.get(name)

            allowed = []

            if service_settings is not None:
                allowed = service_settings.publish

            for port in service.ports:
                if port.published is None:
                    continue

                value = port.published
                start, separator, end = value.partition("-")

                if not start.isdecimal() or (separator and not end.isdecimal()):
                    raise ValueError(f"Invalid published port: {value}")

                first = int(start)
                last = int(end) if separator else first

                if first < 1 or last > 65535 or first > last:
                    raise ValueError(f"Invalid published port: {value}")

                for published in range(first, last + 1):
                    if published in allowed:
                        continue

                    protocol = port.protocol.value if port.protocol else "tcp"

                    result = PortIssue(
                        type="published_port",
                        description="Published port is not allowed for the service",
                        published=published,
                        target=port.target,
                        protocol=protocol,
                        service=name,
                        path=compose.path,
                    )
                    results.append(result)

    return results
