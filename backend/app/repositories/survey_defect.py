from typing import Annotated, Any, Sequence

from fastapi import Depends
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import DEFAULT_LIMIT
from app.core.db import get_async_session
from app.models import Survey, SurveyDefect, Tree
from app.repositories.base import BaseRepository
from app.schemas import NoFilter, SurveyDefectCreate, SurveyDefectUpdate


class SurveyDefectRepository(
    BaseRepository[
        SurveyDefect, SurveyDefectCreate, SurveyDefectUpdate, NoFilter
    ]
):
    """
    Репозиторий для работы с моделью обнаруженных дефектов
    при обследовании.
    """

    model = SurveyDefect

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

    async def get_all_by_survey_id(
        self, survey_id: int
    ) -> Sequence[SurveyDefect]:
        """Получает все дефекты для конкретного обследования."""
        statement = (
            select(self.model)
            .options(
                selectinload(self.model.survey)
                .selectinload(Survey.tree)
                .selectinload(Tree.sector)
            )
            .options(
                selectinload(self.model.survey).selectinload(Survey.author)
            )
            .options(selectinload(self.model.defect_type))
            .options(selectinload(self.model.photos))
            .where(self.model.survey_id == survey_id)
        )
        defects_db = await self.session.execute(statement=statement)
        return defects_db.scalars().all()

    async def get(self, id: int) -> SurveyDefect | None:
        """Получает дефект по ID с загрузкой связанных сущностей."""
        statement = (
            select(self.model)
            .options(
                selectinload(self.model.survey)
                .selectinload(Survey.tree)
                .selectinload(Tree.sector)
            )
            .options(
                selectinload(self.model.survey).selectinload(Survey.author)
            )
            .options(selectinload(self.model.defect_type))
            .options(selectinload(self.model.photos))
            .where(self.model.id == id)
        )
        result = await self.session.execute(statement=statement)
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        filters: NoFilter | None = None,
        skip: int = 0,
        limit: int = DEFAULT_LIMIT,
    ) -> Sequence[SurveyDefect]:
        """Получает список дефектов с загрузкой связанных сущностей."""
        statement = (
            select(self.model)
            .options(
                selectinload(self.model.survey)
                .selectinload(Survey.tree)
                .selectinload(Tree.sector)
            )
            .options(
                selectinload(self.model.survey).selectinload(Survey.author)
            )
            .options(selectinload(self.model.defect_type))
            .options(selectinload(self.model.photos))
        )
        if filters:
            conditions = self._build_filter_conditions(filters=filters)
            if conditions:
                statement = statement.where(and_(*conditions))

        statement = statement.offset(offset=skip).limit(limit=limit)
        result = await self.session.execute(statement=statement)
        return result.scalars().all()
