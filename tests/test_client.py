"""Тесты формирования запросов и локального источника."""

from pathlib import Path
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit

from avito_parser.client import build_search_url, read_saved_html


class ClientTests(unittest.TestCase):
    """Проверяет функции источников HTML."""

    def test_build_search_url_sets_region_query_and_sort(self) -> None:
        """URL содержит регион, артикул и дешёвую сортировку."""
        url = urlsplit(build_search_url("21830S1400"))
        self.assertEqual(url.path, "/moskva_i_mo")
        self.assertEqual(parse_qs(url.query), {"q": ["21830S1400"], "s": ["104"]})

    def test_missing_saved_html_returns_error(self) -> None:
        """Отсутствующий файл возвращает явную ошибку."""
        with tempfile.TemporaryDirectory() as directory:
            html, error = read_saved_html("missing", Path(directory))
        self.assertIsNone(html)
        self.assertIn("не удалось прочитать", error or "")


if __name__ == "__main__":
    unittest.main()
