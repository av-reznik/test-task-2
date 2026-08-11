"""Командный интерфейс мини-парсера."""

import argparse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from avito_parser.client import fetch_live_html, read_saved_html
from avito_parser.config import DEFAULT_ARTICLES
from avito_parser.exporter import make_rows, write_csv
from avito_parser.parser import (
    has_listing_cards,
    has_recognizable_listing_data,
    is_explicit_empty_page,
    parse_and_select,
)
from avito_parser.schemas.listings import ResultRowResponse


def build_argument_parser() -> argparse.ArgumentParser:
    """Создаёт и настраивает parser аргументов CLI."""
    parser = argparse.ArgumentParser(description="Мини-парсер объявлений Avito")
    parser.add_argument("--source", choices=("live", "html"), default="live")
    parser.add_argument("--html-dir", type=Path, default=Path("fixtures/avito"))
    parser.add_argument("--output", type=Path, default=Path("result.csv"))
    parser.add_argument("--article", action="append", dest="articles")
    parser.add_argument("--condition", choices=("new",), default="new")
    return parser


def run(arguments: argparse.Namespace) -> int:
    """Обрабатывает артикулы и сохраняет единый CSV."""
    articles = tuple(arguments.articles or DEFAULT_ARTICLES)
    rows: list[ResultRowResponse] = []
    for article in articles:
        checked_at = datetime.now(ZoneInfo("Europe/Moscow")).isoformat(timespec="seconds")
        html, error = _load_html(article, arguments.source, arguments.html_dir)
        listings = (
            parse_and_select(html, article, checked_at, arguments.condition)
            if html is not None
            else []
        )
        if html is not None and not is_explicit_empty_page(html):
            if not has_listing_cards(html):
                error = "страница получена, но карточки объявлений не найдены"
            elif not has_recognizable_listing_data(html):
                error = "карточки найдены, но их формат не удалось распознать"
        rows.extend(make_rows(article, checked_at, listings, error))
    write_csv(rows, arguments.output)
    print(f"Сохранено строк: {len(rows)}; файл: {arguments.output}")
    return 0


def _load_html(article: str, source: str, html_dir: Path) -> tuple[str | None, str | None]:
    """Выбирает live-запрос или локальный HTML."""
    if source == "html":
        return read_saved_html(article, html_dir)
    return fetch_live_html(article)
