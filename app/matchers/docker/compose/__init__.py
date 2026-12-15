"""Интеграция для анализа Docker Compose."""

from .compose import get_docker_compose_matcher

__all__ = ["get_docker_compose_matcher"]
