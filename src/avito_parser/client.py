"""Получение live-страниц и локальных HTML-файлов."""

from pathlib import Path
import time
from urllib.parse import urlencode

import requests

from avito_parser.config import (
    BASE_URL,
    REGION_SLUG,
    REQUEST_RETRIES,
    REQUEST_TIMEOUT_SECONDS,
    SORT_CHEAPEST,
    USER_AGENT,
)


def build_search_url(article: str) -> str:
    """Формирует URL поиска по артикулу для Москвы и области."""
    query = urlencode({"q": article, "s": SORT_CHEAPEST})
    return f"{BASE_URL}/{REGION_SLUG}?{query}"


def fetch_live_html(article: str) -> tuple[str | None, str | None]:
    """Получает HTML без обхода блокировок и возвращает текст ошибки."""
    url = build_search_url(article)
    headers = {"User-Agent": USER_AGENT, "Accept-Language": "ru-RU,ru;q=0.9"}
    last_error = "неизвестная ошибка запроса"
    for attempt in range(REQUEST_RETRIES + 1):
        try:
            response = requests.get(
                url,
                headers=headers,
                timeout=REQUEST_TIMEOUT_SECONDS,
                allow_redirects=True,
            )
            if response.status_code in {403, 429}:
                return None, f"Avito ограничил доступ: HTTP {response.status_code}"
            response.raise_for_status()
            if _looks_blocked(response.text):
                return None, "получена CAPTCHA или страница ограничения доступа"
            return response.text, None
        except requests.RequestException as exc:
            last_error = f"ошибка HTTP: {exc}"
            if attempt < REQUEST_RETRIES:
                time.sleep(0.5 * (attempt + 1))
    return None, last_error


def read_saved_html(article: str, html_dir: Path) -> tuple[str | None, str | None]:
    """Читает сохранённую страницу по имени артикула."""
    path = html_dir / f"{article}.html"
    try:
        return path.read_text(encoding="utf-8"), None
    except (OSError, UnicodeError) as exc:
        return None, f"не удалось прочитать {path}: {exc}"


def _looks_blocked(html: str) -> bool:
    """Определяет явную CAPTCHA или страницу блокировки."""
    text = html.casefold()
    markers = ("captcha", "доступ временно ограничен", "подтвердите, что вы не робот")
    return any(marker in text for marker in markers)
