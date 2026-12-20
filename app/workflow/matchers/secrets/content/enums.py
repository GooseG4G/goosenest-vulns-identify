from enum import StrEnum

__all__ = ["SecretContentType"]


class SecretContentType(StrEnum):
    # General patterns
    PRIVATE_KEY = "Private Key"
    SECRET_KEYWORD = "Secret Keyword"

    JSON_WEB_TOKEN = "JSON Web Token"
    BASIC_AUTH_CREDENTIALS = "Basic Auth Credentials"

    PUBLIC_IP = "Public IP (ipv4)"

    # High entropy strings
    HEX_HIGH_ENTROPY_STRING = "Hex High Entropy String"
    BASE64_HIGH_ENTROPY_STRING = "Base64 High Entropy String"

    # Services and platforms
    NPM_TOKENS = "NPM tokens"
    PYPI_TOKEN = "PyPI Token"

    GITHUB_TOKEN = "GitHub Token"
    GITLAB_TOKEN = "GitLab Token"

    OPENAI_TOKEN = "OpenAI Token"
    TELEGRAM_BOT_TOKEN = "Telegram Bot Token"
