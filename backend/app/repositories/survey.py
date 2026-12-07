from typing import Annotated, Any, Sequence

from fastapi import Depends
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import DEFAULT_LIMIT
from app.core.db import get_async_session
from app.models import Survey, SurveyDefect, Tree
from app.repositories.base import BaseRepository
from app.schemas import SurveyCreate, SurveyUpdate
from app.schemas.survey import SurveyFilter


class SurveyRepository(
    BaseRepository[Survey, SurveyCreate, SurveyUpdate, SurveyFilter]
):
    """Репозиторий для работы с моделью обследований."""

    model = Survey

    def __init__(
        self,
        session: Annotated[
            AsyncSession, Depends(dependency=get_async_session)
        ],
    ) -> None:
        super().__init__(session=session)

    def _build_filter_conditions(self, filters: SurveyFilter) -> list[Any]:
        """Метод для построения списка условий SQLAlchemy для SurveyFilter."""
        conditions: list[Any] = []
        if filters.status is not None:
            conditions.append(self.model.survey_status == filters.status)
        if filters.tree_id is not None:
            conditions.append(self.model.tree_id == filters.tree_id)
        if filters.author_id is not None:
            conditions.append(self.model.author_id == filters.author_id)

        return conditions

    async def get(self, id: int) -> Survey | None:
        """Получает обследование по ID с загрузкой связанных сущностей."""
        statement = (
            select(self.model)
            .options(selectinload(self.model.tree).selectinload(Tree.sector))
            .options(selectinload(self.model.tree).selectinload(Tree.surveys))
            .options(selectinload(self.model.tree_photos))
            .options(selectinload(self.model.author))
            .options(selectinload(self.model.survey_defects))
            .options(
                selectinload(self.model.survey_defects).selectinload(
                    SurveyDefect.photos
                )
            )
            .options(
                selectinload(self.model.survey_defects).selectinload(
                    SurveyDefect.defect_type
                )
            )
            .where(self.model.id == id)
        )
        result = await self.session.execute(statement=statement)
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        filters: SurveyFilter | None = None,
        skip: int = 0,
        limit: int = DEFAULT_LIMIT,
    ) -> Sequence[Survey]:
        """Получает список обследований с загрузкой связанных сущностей."""
        statement = (
            select(self.model)
            .options(selectinload(self.model.tree).selectinload(Tree.sector))
            .options(selectinload(self.model.tree).selectinload(Tree.surveys))
            .options(selectinload(self.model.tree_photos))
            .options(selectinload(self.model.author))
            .options(selectinload(self.model.survey_defects))
            .options(
                selectinload(self.model.survey_defects).selectinload(
                    SurveyDefect.photos
                )
            )
            .options(
                selectinload(self.model.survey_defects).selectinload(
                    SurveyDefect.defect_type
                )
            )
        )
        if filters:
            conditions = self._build_filter_conditions(filters=filters)
            if conditions:
                statement = statement.where(and_(*conditions))

        statement = statement.offset(offset=skip).limit(limit=limit)
        result = await self.session.execute(statement=statement)
        return result.scalars().all()

    async def get_all_by_tree_id(self, tree_id: int) -> Sequence[Survey]:
        """Получает все обследования для конкретного растения."""
        statement = (
            select(self.model)
            .options(selectinload(self.model.tree).selectinload(Tree.sector))
            .options(selectinload(self.model.tree).selectinload(Tree.surveys))
            .options(selectinload(self.model.tree_photos))
            .options(selectinload(self.model.author))
            .options(selectinload(self.model.survey_defects))
            .options(
                selectinload(self.model.survey_defects).selectinload(
                    SurveyDefect.photos
                )
            )
            .options(
                selectinload(self.model.survey_defects).selectinload(
                    SurveyDefect.defect_type
                )
            )
            .where(self.model.tree_id == tree_id)
        )
        surveys_db = await self.session.execute(statement=statement)
        return surveys_db.scalars().all()
