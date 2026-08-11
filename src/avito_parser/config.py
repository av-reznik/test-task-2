"""Конфигурация поиска по умолчанию."""

from typing import Final

DEFAULT_ARTICLES: Final[tuple[str, ...]] = ("21830S1400", "244203A000")
BASE_URL: Final[str] = "https://www.avito.ru"
REGION_SLUG: Final[str] = "moskva_i_mo"
SORT_CHEAPEST: Final[str] = "104"
MAX_RESULTS: Final[int] = 5
REQUEST_TIMEOUT_SECONDS: Final[float] = 15.0
REQUEST_RETRIES: Final[int] = 2
USER_AGENT: Final[str] = (
    "Mozilla/5.0 (compatible; AvitoMiniParser/1.0; test-assignment)"
)
