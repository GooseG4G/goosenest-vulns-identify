import json

from typing import List

from .models import PackageMatch
from ..matchers import Matcher

__all__ = ["PackageMatcher"]


class PackageMatcher(Matcher):
    def _parse_apt_packages(self, output: str) -> List[PackageMatch]:
        packages: List[PackageMatch] = []

        for line in output.splitlines():
            fields = line.split("\t")

            if len(fields) != 2:
                error_message = (
                    "Invalid dpkg-query output line: "
                    f"{line}"
                )

                raise ValueError(error_message)

            name, version = fields

            package = PackageMatch(
                name=name,
                version=version,
            )

            packages.append(package)

        return packages

    def _parse_pip_packages(self, output: str) -> List[PackageMatch]:
        packages: List[PackageMatch] = []

        for item in json.loads(output):
            package = PackageMatch(
                name=item["name"],
                version=item["version"],
            )

            packages.append(package)

        return packages

    def _parse_apk_packages(self, output: str) -> List[PackageMatch]:
        packages: List[PackageMatch] = []

        for line in output.splitlines():
            name, separator, version = line.rpartition("-")

            if not separator or not name or not version:
                continue

            package = PackageMatch(name=name, version=version)
            packages.append(package)

        return packages
