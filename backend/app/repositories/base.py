from abc import ABC, abstractmethod
from typing import Any, Generic, Sequence, Type, TypeVar

from pydantic import BaseModel
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import DEFAULT_LIMIT
from app.models.base import VerboseModel

TModel = TypeVar("TModel", bound=VerboseModel)
TCreate = TypeVar("TCreate", bound=BaseModel)
TUpdate = TypeVar("TUpdate", bound=BaseModel)
TFilter = TypeVar("TFilter", bound=BaseModel)


class BaseRepository(ABC, Generic[TModel, TCreate, TUpdate, TFilter]):
    """Базовый репозиторий для CRUD-операций."""

    model: Type[TModel]

    def __init__(self, session: AsyncSession) -> None:
        """Инициализирует репозиторий с сессией базы данных."""
        self.session = session

    @abstractmethod
    def _build_filter_conditions(self, filters: TFilter) -> list[Any]:
        """
        Метод для построения списка условий SQLAlchemy на основе
        Pydantic-схемы фильтров.
        Должен быть реализован в дочерних репозиториях.
        """
        pass

    async def get(self, id: int) -> TModel | None:
        """Получает один объект по его идентификатору."""
        result = await self.session.execute(
            statement=select(self.model).where(self.model.id == id)  # type: ignore
        )
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        filters: TFilter | None = None,
        skip: int = 0,
        limit: int = DEFAULT_LIMIT,
    ) -> Sequence[TModel]:
        """Получает список объектов с пагинацией и опциональной фильтрацией."""

        statement = select(self.model)
        if filters:
            conditions = self._build_filter_conditions(filters=filters)
            if conditions:
                statement = statement.where(and_(*conditions))
        statement = statement.offset(offset=skip).limit(limit=limit)
        result = await self.session.execute(statement)
        return result.scalars().all()

    async def get_by_ids(self, ids: list[int]) -> list[TModel]:
        """Получает объекты по списку их ID."""
        if not ids:
            return []
        result = await self.session.execute(
            statement=select(self.model).where(self.model.id.in_(ids))  # type: ignore
        )
        return list(result.scalars().all())

    async def create(self, obj_in: TCreate) -> TModel:
        """Создает новый объект в сессии."""
        obj = self.model(**obj_in.model_dump())
        self.session.add(instance=obj)
        return obj

    async def create_many(self, objs_in: list[TCreate]) -> list[TModel]:
        """Создает несколько новых объектов в сессии."""
        db_objs = [self.model(**obj_in.model_dump()) for obj_in in objs_in]

        self.session.add_all(instances=db_objs)
        return db_objs

    async def update(self, db_obj: TModel, obj_in: TUpdate) -> TModel:
        """Обновляет существующий объект в сессии."""
        obj_data = obj_in.model_dump(exclude_unset=True)
        for field, value in obj_data.items():
            setattr(db_obj, field, value)
        self.session.add(instance=db_obj)
        return db_obj

    async def remove(self, id: int) -> TModel | None:
        """Удаляет объект из сессии по его идентификатору."""
        obj = await self.get(id=id)
        if not obj:
            return None
        await self.session.delete(instance=obj)
        return obj
