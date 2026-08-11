"""Формирование строк результата и экспорт CSV."""

import csv
from pathlib import Path

from avito_parser.schemas.listings import ListingResponse, ResultRowResponse

CSV_COLUMNS = (
    "Артикул",
    "Поисковый запрос",
    "Заголовок",
    "Цена",
    "Город или регион",
    "Состояние",
    "Ссылка",
    "Место по цене",
    "Дата и время проверки",
    "Статус",
    "Ошибка",
)


def make_rows(
    article: str,
    checked_at: str,
    listings: list[ListingResponse],
    error: str | None,
) -> list[ResultRowResponse]:
    """Создаёт успешные, пустые или ошибочные строки результата."""
    if error is not None:
        return [_status_row(article, checked_at, "ошибка", error)]
    if not listings:
        return [_status_row(article, checked_at, "не найдено", "")]
    return [
        ResultRowResponse(
            **listing.model_dump(),
            status="найдено",
            error="",
        )
        for listing in listings
    ]


def write_csv(rows: list[ResultRowResponse], output_path: Path) -> None:
    """Записывает CSV с числовыми ценами и Excel-совместимой кодировкой."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(_csv_row(row))


def _status_row(
    article: str,
    checked_at: str,
    status: str,
    error: str,
) -> ResultRowResponse:
    """Создаёт строку без объявления с явным статусом."""
    return ResultRowResponse(
        article=article,
        query=article,
        title="",
        price=None,
        location="",
        condition="",
        url="",
        rank=None,
        checked_at=checked_at,
        status=status,
        error=error,
    )


def _csv_row(row: ResultRowResponse) -> dict[str, str | int]:
    """Сопоставляет внутренние поля русским колонкам CSV."""
    return {
        "Артикул": row.article,
        "Поисковый запрос": row.query,
        "Заголовок": row.title,
        "Цена": "" if row.price is None else row.price,
        "Город или регион": row.location,
        "Состояние": row.condition,
        "Ссылка": row.url,
        "Место по цене": "" if row.rank is None else row.rank,
        "Дата и время проверки": row.checked_at,
        "Статус": row.status,
        "Ошибка": row.error,
    }
