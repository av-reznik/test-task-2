"""Pydantic-схемы объявлений и строк результата."""

from pydantic import BaseModel, ConfigDict


class ListingResponse(BaseModel):
    """Нормализованное объявление после фильтрации."""

    article: str
    query: str
    title: str
    price: int
    location: str
    condition: str
    url: str
    rank: int
    checked_at: str

    model_config = ConfigDict(from_attributes=True)


class ResultRowResponse(BaseModel):
    """Строка итоговой таблицы с техническим статусом."""

    article: str
    query: str
    title: str
    price: int | None
    location: str
    condition: str
    url: str
    rank: int | None
    checked_at: str
    status: str
    error: str

    model_config = ConfigDict(from_attributes=True)
