"""Разбор карточек и строгий отбор объявлений."""

import re
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup, Tag

from avito_parser.config import BASE_URL, MAX_RESULTS
from avito_parser.schemas.listings import ListingResponse

CARD_SELECTORS = ('[data-marker="item"]', '[itemtype$="Product"]')
TITLE_SELECTORS = ('[data-marker="item-title"]', '[itemprop="name"]', 'h3')
PRICE_SELECTORS = ('meta[itemprop="price"]', '[data-marker="item-price"]', '[itemprop="price"]')
LOCATION_SELECTORS = ('[data-marker="item-location"]', '[class*="geo"]', '[class*="location"]')
CONDITION_SELECTORS = ('[data-marker="item-condition"]', '[itemprop="itemCondition"]')
LINK_SELECTORS = ('a[data-marker="item-title"]', 'a[itemprop="url"]', 'a[href]')
TARGET_REGION_NAMES = (
    "московская область",
    "московской области",
    "московская обл.",
    "московской обл.",
)
FOREIGN_REGION_PATTERN = re.compile(
    r"\b(?:область|обл\.?|край|республика|автоном(?:ная|ный|ное)\s+\w+)\b"
)
SCHEMA_CONDITIONS = {
    "newcondition": "Новое",
    "usedcondition": "Б/у",
    "refurbishedcondition": "Восстановленное",
    "damagedcondition": "Повреждённое",
}


def parse_and_select(
    html: str,
    article: str,
    checked_at: str,
    required_condition: str = "new",
) -> list[ListingResponse]:
    """Разбирает HTML, фильтрует, дедуплицирует и выбирает пять дешёвых."""
    soup = BeautifulSoup(html, "html.parser")
    cards = _select_cards(soup)
    unique: dict[str, ListingResponse] = {}
    for card in cards:
        listing = _parse_card(card, article, checked_at, required_condition)
        if listing is None:
            continue
        current = unique.get(listing.url)
        if current is None or listing.price < current.price:
            unique[listing.url] = listing
    selected = sorted(unique.values(), key=lambda item: (item.price, item.url))
    return [
        listing.model_copy(update={"rank": rank})
        for rank, listing in enumerate(selected[:MAX_RESULTS], start=1)
    ]


def has_listing_cards(html: str) -> bool:
    """Проверяет наличие распознаваемых карточек на странице."""
    soup = BeautifulSoup(html, "html.parser")
    return bool(_select_cards(soup))


def has_recognizable_listing_data(html: str) -> bool:
    """Проверяет, что внутренняя разметка хотя бы одной карточки распознаётся."""
    soup = BeautifulSoup(html, "html.parser")
    return any(_card_has_recognizable_data(card) for card in _select_cards(soup))


def is_explicit_empty_page(html: str) -> bool:
    """Проверяет явное сообщение Avito об отсутствии результатов."""
    text = " ".join(BeautifulSoup(html, "html.parser").get_text(" ").casefold().split())
    markers = (
        "ничего не найдено",
        "объявлений не найдено",
        "нет подходящих объявлений",
    )
    return any(marker in text for marker in markers)


def parse_price(raw_price: str | None) -> int | None:
    """Преобразует рублёвую цену в целое число."""
    if not raw_price:
        return None
    compact = raw_price.replace("\xa0", " ")
    match = re.search(r"\d[\d\s]*", compact)
    if match is None:
        return None
    digits = re.sub(r"\D", "", match.group(0))
    return int(digits) if digits else None


def is_target_region(location: str) -> bool:
    """Проверяет принадлежность Москве или Московской области."""
    normalized = " ".join(location.casefold().replace("ё", "е").split())
    if not normalized:
        return False
    without_target_region = normalized
    for region_name in TARGET_REGION_NAMES:
        without_target_region = without_target_region.replace(region_name, "")
    if FOREIGN_REGION_PATTERN.search(without_target_region):
        return False
    if any(region_name in normalized for region_name in TARGET_REGION_NAMES):
        return True
    first_part = re.split(r"[,•]", normalized, maxsplit=1)[0].strip()
    first_part = re.sub(r"^(?:г\.?|город)\s+", "", first_part).strip()
    return first_part in {"москва", "мо"}


def is_new_condition(condition: str) -> bool:
    """Принимает только явно новое состояние товара."""
    normalized = condition.casefold().replace("ё", "е")
    normalized = re.sub(r"^\s*состояние\s*:\s*", "", normalized).strip()
    return normalized in {"новое", "новый", "новая"}


def _select_cards(soup: BeautifulSoup) -> list[Tag]:
    """Находит карточки по устойчивым семантическим признакам."""
    for selector in CARD_SELECTORS:
        cards = [card for card in soup.select(selector) if isinstance(card, Tag)]
        if cards:
            return cards
    return []


def _parse_card(
    card: Tag,
    article: str,
    checked_at: str,
    required_condition: str,
) -> ListingResponse | None:
    """Извлекает и валидирует одну карточку объявления."""
    title = _text_from(card, TITLE_SELECTORS)
    price = parse_price(_price_from(card))
    location = _text_from(card, LOCATION_SELECTORS)
    condition = _condition_from(card)
    url = _link_from(card)
    if not title or price is None or not url:
        return None
    if not is_target_region(location) or not _matches_condition(condition, required_condition):
        return None
    return ListingResponse(
        article=article,
        query=article,
        title=title,
        price=price,
        location=location,
        condition=condition,
        url=url,
        rank=0,
        checked_at=checked_at,
    )


def _card_has_recognizable_data(card: Tag) -> bool:
    """Отличает частично заполненную карточку от неизвестной разметки."""
    title = _text_from(card, TITLE_SELECTORS)
    url = _link_from(card)
    details = (
        _price_from(card),
        _text_from(card, LOCATION_SELECTORS),
        _condition_from(card),
    )
    return bool(title and url and any(details))


def _matches_condition(condition: str, required_condition: str) -> bool:
    """Применяет поддерживаемый фильтр состояния."""
    return required_condition == "new" and is_new_condition(condition)


def _text_from(card: Tag, selectors: tuple[str, ...]) -> str:
    """Возвращает текст первого найденного элемента."""
    for selector in selectors:
        node = card.select_one(selector)
        if node is not None:
            text = node.get_text(" ", strip=True)
            if text:
                return text
    return ""


def _price_from(card: Tag) -> str:
    """Возвращает атрибут или текст цены."""
    for selector in PRICE_SELECTORS:
        node = card.select_one(selector)
        if node is None:
            continue
        content = node.get("content")
        return str(content) if content else node.get_text(" ", strip=True)
    return ""


def _condition_from(card: Tag) -> str:
    """Возвращает состояние из поля или текста карточки."""
    for selector in CONDITION_SELECTORS:
        node = card.select_one(selector)
        if node is None:
            continue
        text = node.get_text(" ", strip=True)
        if text:
            return text
        for attribute in ("content", "href"):
            raw_value = node.get(attribute)
            if raw_value:
                return _normalize_condition_attribute(str(raw_value))
    match = re.search(
        r"Состояние\s*:\s*(Новое|Новый|Новая|Б/у)",
        card.get_text(" "),
        flags=re.IGNORECASE,
    )
    return match.group(1) if match else ""


def _normalize_condition_attribute(raw_value: str) -> str:
    """Преобразует Schema.org itemCondition в читаемое состояние."""
    token = raw_value.rstrip("/").rsplit("/", maxsplit=1)[-1].casefold()
    return SCHEMA_CONDITIONS.get(token, raw_value)


def _link_from(card: Tag) -> str:
    """Возвращает абсолютную каноническую ссылку без query и fragment."""
    for selector in LINK_SELECTORS:
        node = card.select_one(selector)
        href = node.get("href") if node is not None else None
        if not href:
            continue
        absolute = urljoin(BASE_URL, str(href))
        parts = urlsplit(absolute)
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    return ""
