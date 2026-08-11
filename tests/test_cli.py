"""Интеграционные тесты статусов командного интерфейса."""

import argparse
import csv
from pathlib import Path
import tempfile
import unittest

from avito_parser.cli import run


class CliTests(unittest.TestCase):
    """Проверяет различие пустой выдачи и неизвестной разметки."""

    def test_unrecognized_card_markup_produces_error_row(self) -> None:
        """Изменение внутренней разметки карточек не маскируется как пустой поиск."""
        html = '<article data-marker="item"><div data-new-layout="true">Товар</div></article>'
        row = self._run_with_html(html)
        self.assertEqual(row["Статус"], "ошибка")
        self.assertIn("формат не удалось распознать", row["Ошибка"])

    def test_recognizable_but_filtered_card_produces_not_found_row(self) -> None:
        """Корректная карточка другого региона считается отфильтрованной выдачей."""
        html = """
        <article data-marker="item">
          <a data-marker="item-title" href="/tula/item_1">Товар</a>
          <span data-marker="item-price">1000 ₽</span>
          <span data-marker="item-location">Тула, Тульская область</span>
          <span data-marker="item-condition">Новое</span>
        </article>
        """
        row = self._run_with_html(html)
        self.assertEqual(row["Статус"], "не найдено")
        self.assertEqual(row["Ошибка"], "")

    def _run_with_html(self, html: str) -> dict[str, str]:
        """Запускает CLI на одной временной HTML-странице и читает результат."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "TEST.html").write_text(html, encoding="utf-8")
            output = root / "result.csv"
            arguments = argparse.Namespace(
                source="html",
                html_dir=root,
                output=output,
                articles=["TEST"],
                condition="new",
            )
            self.assertEqual(run(arguments), 0)
            with output.open(encoding="utf-8-sig", newline="") as handle:
                return next(csv.DictReader(handle))


if __name__ == "__main__":
    unittest.main()
