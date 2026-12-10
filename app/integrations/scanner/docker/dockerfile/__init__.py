"""Интеграция для анализа Dockerfile."""

from .dockerfile import get_dockerfile_scanner

__all__ = ["get_dockerfile_scanner"]
