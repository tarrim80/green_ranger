from typing import Annotated, Any, Sequence

from fastapi import Depends
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import DEFAULT_LIMIT
from app.core.db import get_async_session
from app.models import Team
from app.repositories.base import BaseRepository
from app.schemas import NoFilter, TeamCreate, TeamUpdate


class TeamRepository(BaseRepository[Team, TeamCreate, TeamUpdate, NoFilter]):
    """Репозиторий для работы с моделью команд."""

    model = Team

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

    async def get(self, id: int) -> Team | None:
        """Получает команду по ID с загрузкой участников."""
        result = await self.session.execute(
            statement=select(self.model)
            .options(selectinload(self.model.members))
            .options(selectinload(self.model.leader))
            .options(selectinload(self.model.sectors))
            .where(self.model.id == id)
        )
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        filters: NoFilter | None = None,
        skip: int = 0,
        limit: int = DEFAULT_LIMIT,
    ) -> Sequence[Team]:
        """Получает список команд с загрузкой участников."""
        statement = (
            select(self.model)
            .options(selectinload(self.model.members))
            .options(selectinload(self.model.leader))
            .options(selectinload(self.model.sectors))
        )
        if filters:
            conditions = self._build_filter_conditions(filters=filters)
            if conditions:
                statement = statement.where(and_(*conditions))

        statement = statement.order_by(self.model.id).offset(skip).limit(limit)
        result = await self.session.execute(statement=statement)
        return result.scalars().all()
