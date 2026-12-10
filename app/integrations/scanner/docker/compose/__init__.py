"""Интеграция для анализа Docker Compose."""

from .compose import get_docker_compose_scanner

__all__ = ["get_docker_compose_scanner"]
