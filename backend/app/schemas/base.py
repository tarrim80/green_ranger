from pydantic import BaseModel


class NoFilter(BaseModel):
    """Схема-заглушка для репозиториев, которым не требуется фильтрация."""

    pass
