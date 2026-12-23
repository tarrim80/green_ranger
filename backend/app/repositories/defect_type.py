from typing import Annotated, Any, Sequence

from fastapi import Depends
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import DEFAULT_LIMIT
from app.core.db import get_async_session
from app.models import DefectType
from app.repositories.base import BaseRepository
from app.schemas import DefectTypeCreate, DefectTypeUpdate, NoFilter


class DefectTypeRepository(
    BaseRepository[DefectType, DefectTypeCreate, DefectTypeUpdate, NoFilter]
):
    """Репозиторий для работы с моделью вида дефектов."""

    model = DefectType

    def __init__(
        self,
        session: Annotated[
            AsyncSession, Depends(dependency=get_async_session)
        ],
    ) -> None:
        super().__init__(session=session)

    def _build_filter_conditions(self, filters: NoFilter) -> list[Any]:
        """Метод для построения списка условий SQLAlchemy для NoFilter."""
        return []

    async def get(self, id: int) -> DefectType | None:
        """Получает вид дефекта по ID с загрузкой связанных изображений."""
        statement = (
            select(self.model)
            .options(selectinload(self.model.images))
            .where(self.model.id == id)
        )
        result = await self.session.execute(statement=statement)
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        filters: NoFilter | None = None,
        skip: int = 0,
        limit: int = DEFAULT_LIMIT,
    ) -> Sequence[DefectType]:
        """Получает список видов дефектов с загрузкой изображений."""
        statement = select(self.model).options(selectinload(self.model.images))
        if filters:
            conditions = self._build_filter_conditions(filters=filters)
            if conditions:
                statement = statement.where(and_(*conditions))

        statement = statement.order_by(self.model.id).offset(skip).limit(limit)
        result = await self.session.execute(statement=statement)
        return result.scalars().all()
