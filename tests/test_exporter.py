"""Тесты строк статусов и CSV-экспорта."""

import csv
from pathlib import Path
import tempfile
import unittest

from avito_parser.exporter import make_rows, write_csv
from avito_parser.schemas.listings import ListingResponse

CHECKED_AT = "2026-08-11T12:00:00+03:00"


class ExporterTests(unittest.TestCase):
    """Проверяет обязательные строки пустого и ошибочного результата."""

    def test_empty_and_error_rows_have_explicit_statuses(self) -> None:
        """Пустой ответ и ошибка не теряются."""
        empty = make_rows("A", CHECKED_AT, [], None)
        failed = make_rows("B", CHECKED_AT, [], "HTTP 403")
        self.assertEqual(empty[0].status, "не найдено")
        self.assertEqual(failed[0].status, "ошибка")
        self.assertEqual(failed[0].error, "HTTP 403")

    def test_write_csv_keeps_price_as_digits(self) -> None:
        """CSV содержит числовую цену без символа валюты."""
        listing = ListingResponse(
            article="A",
            query="A",
            title="Товар",
            price=1234,
            location="Москва",
            condition="Новое",
            url="https://www.avito.ru/item/1",
            rank=1,
            checked_at=CHECKED_AT,
        )
        rows = make_rows("A", CHECKED_AT, [listing], None)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.csv"
            write_csv(rows, path)
            with path.open(encoding="utf-8-sig", newline="") as handle:
                saved = list(csv.DictReader(handle))
        self.assertEqual(saved[0]["Цена"], "1234")
        self.assertEqual(saved[0]["Статус"], "найдено")


if __name__ == "__main__":
    unittest.main()
