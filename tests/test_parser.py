"""Тесты разбора и отбора объявлений."""

from pathlib import Path
import unittest

from avito_parser.parser import (
    has_listing_cards,
    has_recognizable_listing_data,
    is_explicit_empty_page,
    is_new_condition,
    is_target_region,
    parse_and_select,
    parse_price,
)

FIXTURES = Path(__file__).parents[1] / "fixtures" / "avito"
CHECKED_AT = "2026-08-11T12:00:00+03:00"


class ParserTests(unittest.TestCase):
    """Проверяет нормализацию, фильтры и выбор top-5."""

    def test_parse_price_returns_number_or_none(self) -> None:
        """Цена становится int, а текст без числа исключается."""
        self.assertEqual(parse_price("12\u00a0345 ₽"), 12345)
        self.assertIsNone(parse_price("Цена не указана"))
        self.assertIsNone(parse_price(None))

    def test_region_is_strict(self) -> None:
        """Разрешены Москва и область, но не соседние регионы."""
        self.assertTrue(is_target_region("Москва, ЦАО"))
        self.assertTrue(is_target_region("Московская область, Химки"))
        self.assertTrue(is_target_region("МО, Балашиха"))
        self.assertFalse(is_target_region("Тульская область, Тула"))
        self.assertFalse(is_target_region("деревня Москва, Тверская область"))
        self.assertFalse(is_target_region("Москва, Тульская область"))
        self.assertFalse(is_target_region(""))

    def test_condition_is_strict(self) -> None:
        """Неоднозначные и бывшие в употреблении товары исключаются."""
        self.assertTrue(is_new_condition("Состояние: Новое"))
        self.assertTrue(is_new_condition("Новый"))
        self.assertFalse(is_new_condition("Как новое"))
        self.assertFalse(is_new_condition("Б/у"))
        self.assertFalse(is_new_condition(""))

    def test_selects_five_cheapest_unique_matching_listings(self) -> None:
        """Результат фильтруется, дедуплицируется, сортируется и ограничивается."""
        html = (FIXTURES / "21830S1400.html").read_text(encoding="utf-8")
        rows = parse_and_select(html, "21830S1400", CHECKED_AT)
        self.assertEqual([row.price for row in rows], [2800, 3100, 3700, 4050, 4900])
        self.assertEqual([row.rank for row in rows], [1, 2, 3, 4, 5])
        self.assertEqual(len({row.url for row in rows}), 5)
        self.assertTrue(all(row.checked_at == CHECKED_AT for row in rows))

    def test_empty_page_returns_empty_list(self) -> None:
        """Пустая выдача разбирается без исключения."""
        html = (FIXTURES / "244203A000.html").read_text(encoding="utf-8")
        self.assertEqual(parse_and_select(html, "244203A000", CHECKED_AT), [])
        self.assertFalse(has_listing_cards(html))
        self.assertTrue(is_explicit_empty_page(html))

    def test_unknown_page_is_not_treated_as_explicit_empty(self) -> None:
        """Неожиданная разметка не маскируется статусом пустой выдачи."""
        html = "<html><body><h1>Техническая страница</h1></body></html>"
        self.assertFalse(has_listing_cards(html))
        self.assertFalse(is_explicit_empty_page(html))

    def test_schema_org_condition_attribute_is_supported(self) -> None:
        """Состояние NewCondition читается из href элемента Schema.org."""
        html = """
        <article data-marker="item">
          <a itemprop="url" href="/moskva/zapchasti/detail_1">
            <span itemprop="name">Деталь 21830S1400</span>
          </a>
          <meta itemprop="price" content="3500">
          <span data-marker="item-location">Москва</span>
          <link itemprop="itemCondition" href="https://schema.org/NewCondition">
        </article>
        """
        rows = parse_and_select(html, "21830S1400", CHECKED_AT)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].condition, "Новое")

    def test_unknown_card_markup_is_not_recognizable(self) -> None:
        """Внешняя карточка без известных полей считается изменением формата."""
        html = '<article data-marker="item"><div data-new-layout="true">Товар</div></article>'
        self.assertTrue(has_listing_cards(html))
        self.assertFalse(has_recognizable_listing_data(html))


if __name__ == "__main__":
    unittest.main()
