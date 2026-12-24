import os
import sys

from pathlib import Path
from markdown_it import MarkdownIt

__all__ = [
    "render_html", 
    "render_pdf",
]


def render_html(report: str) -> str:
    css = """
        @page {
            size: A4;
            margin: 18mm;

            @bottom-center {
                content: counter(page);
            }
        }

        body {
            font: 11pt/1.5 "Segoe UI", sans-serif;
            color: #182738;
            overflow-wrap: anywhere;
        }

        @media screen {

            body {
                max-width: 900px;
                margin: 2rem auto;
                padding: 0 1rem;
            }
        }

        h1, h2, h3, h4 {
            break-after: avoid;
            line-height: 1.25;
            color: #164969;
        }

        h1 {
            font-size: 19pt;
            border-bottom: 2px solid #368783;
            padding-bottom: .3em;
        }

        h2 {
            font-size: 15pt;
        }

        pre, code {
            font-family: Consolas, monospace;
            background: #edf2f6;
            white-space: pre-wrap;
        }

        pre {
            padding: .7em;
        }

        table {
            border-collapse: collapse;
            width: 100%;
        }

        th, td {
            border: 1px solid #b7c5cf;
            padding: .4em;
            text-align: left;
        }

        th {
            background: #edf2f6;
        }

        tr {
            break-inside: avoid;
        }
    """

    parser = MarkdownIt(
        "commonmark",
        {"html": False},
    )

    parser.enable("table")
    parser.disable("image")

    content = parser.render(report)

    body = f"""
    <!doctype html>
    <html lang="ru">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Отчёт об анализе веб-приложения</title>
            <style>{css}</style>
        </head>
        <body>
            {content}
        </body>
    </html>
    """

    return body.strip()


def _configure_weasyprint() -> None:
    if sys.platform != "win32":
        return None

    libraries = (
        Path(sys.prefix) /
        "weasyprint-libs"
    )

    if not libraries.is_dir():
        return None

    fonts = (
        libraries /
        "etc" / "fonts"
    )

    os.environ.setdefault(
        "WEASYPRINT_DLL_DIRECTORIES",
        str(libraries)
    )

    os.environ.setdefault(
        "FONTCONFIG_PATH",
        str(fonts)
    )


def render_pdf(html: str) -> bytes:
    # WeasyPrint загружает системные библиотеки при импорте.
    _configure_weasyprint()

    from weasyprint import HTML
    document = HTML(string=html)

    return document.write_pdf()
