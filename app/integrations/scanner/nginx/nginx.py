from pathlib import Path
from typing import List, Optional

import crossplane

from .crossplane.enums import CrossplaneStatus
from .crossplane.models import CrossplaneResult
from .models import NginxScan
from .settings import NginxSettings, get_nginx_settings

from ..models import ScanError
from ..scanner import Scanner

__all__ = ["NginxScanner", "get_nginx_scanner"]


class NginxScanner(Scanner):
    def __init__(self, settings: NginxSettings) -> None:
        self._settings = settings

    @property
    def settings(self) -> NginxSettings:
        return self._settings

    def _parse_file(self, filepath: Path) -> NginxScan:
        data = crossplane.parse(
            str(filepath),
            single=True,
            check_ctx=False,
            check_args=False,
        )

        crossplane_result = CrossplaneResult.model_validate(data)

        if crossplane_result.status != CrossplaneStatus.OK:
            errors = crossplane_result.errors 

            error_message = next(
                (error.message for error in errors),
                "Invalid Nginx syntax",
            )

            raise ValueError(error_message)

        if not crossplane_result.config:
            raise ValueError("Missing Nginx configuration")

        config, *_ = crossplane_result.config

        nginx_result = NginxScan(
            path=filepath,
            nodes=config.parsed,
        )

        return nginx_result

    def exec(
        self,
        project_root: Path,
        *,
        ignore: Optional[List[str]] = None,
    ) -> List[NginxScan]:
        project_root = project_root.resolve()

        if not project_root.exists():
            raise FileNotFoundError(project_root)

        if not project_root.is_dir():
            raise NotADirectoryError(project_root)

        ignore = [*(ignore or []), *self._settings.ignore]
        results: List[NginxScan] = []

        filepaths = self._walk_root(
            project_root,
            self._settings.match,
            ignore,
        )

        for filepath in sorted(filepaths):
            try:
                result = self._parse_file(filepath)

            except (OSError, UnicodeError, ValueError) as error:
                result = NginxScan(
                    path=filepath,
                    error=ScanError(
                        type=type(error).__name__,
                        message=str(error),
                    ),
                )

            results.append(result)

        return results


def get_nginx_scanner(
    settings: Optional[NginxSettings] = None,
    *,
    match: Optional[List[str]] = None,
    ignore: Optional[List[str]] = None,
) -> NginxScanner:
    settings = (
        settings if settings is not None
        else get_nginx_settings()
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
        settings = NginxSettings.model_validate({
            **settings.model_dump(),
            **overrides,
        })

    return NginxScanner(settings=settings)
