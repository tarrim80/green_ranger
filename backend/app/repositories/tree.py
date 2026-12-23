from typing import Annotated, Any, Sequence

from fastapi import Depends
from geoalchemy2.functions import ST_Contains, ST_Intersects, ST_MakeEnvelope
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import DEFAULT_LIMIT, SRID_MERCATOR_WGS84
from app.core.db import get_async_session
from app.models import Sector, Survey, SurveyDefect, Tree
from app.repositories.base import BaseRepository
from app.schemas import TreeCreate, TreeFilter, TreeUpdate


class TreeRepository(BaseRepository[Tree, TreeCreate, TreeUpdate, TreeFilter]):
    """Репозиторий для работы с моделью растений (деревьев)."""

    model = Tree

    def __init__(
        self,
        session: Annotated[
            AsyncSession, Depends(dependency=get_async_session)
        ],
    ) -> None:
        super().__init__(session=session)

    def _build_filter_conditions(self, filters: TreeFilter) -> list[Any]:
        conditions = []
        if filters.species:
            conditions.append(self.model.species.ilike(f"%{filters.species}%"))
        if filters.condition:
            conditions.append(self.model.condition == filters.condition)
        if filters.sector_id:
            conditions.append(self.model.sector_id == filters.sector_id)
        if filters.is_emergency is not None:
            conditions.append(self.model.is_emergency == filters.is_emergency)
        if all(
            value is not None
            for value in (
                filters.west, filters.south, filters.east, filters.north
            )
        ):
            envelope = ST_MakeEnvelope(
                filters.west,
                filters.south,
                filters.east,
                filters.north,
                SRID_MERCATOR_WGS84,
            )
            conditions.append(ST_Intersects(self.model.location, envelope))
        return conditions

    async def get_all_by_sector_id(self, sector_id: int) -> Sequence[Tree]:
        """Получает все растения для конкретного учетного участка."""

        result = await self.session.execute(
            statement=select(self.model)
            .options(selectinload(self.model.sector))
            .options(selectinload(self.model.author))
            .options(selectinload(self.model.surveys))
            .options(
                selectinload(self.model.surveys).selectinload(
                    Survey.tree_photos
                )
            )
            .options(
                selectinload(self.model.surveys).selectinload(
                    Survey.survey_defects
                )
            )
            .options(
                selectinload(self.model.surveys)
                .selectinload(Survey.survey_defects)
                .selectinload(SurveyDefect.photos)
            )
            .options(
                selectinload(self.model.surveys)
                .selectinload(Survey.survey_defects)
                .selectinload(SurveyDefect.defect_type)
            )
            .options(
                selectinload(self.model.surveys).selectinload(Survey.author)
            )
            .where(self.model.sector_id == sector_id)
        )
        return result.scalars().all()

    async def get(self, id: int) -> Tree | None:
        """Получает растение по ID с загрузкой обследований."""
        result = await self.session.execute(
            statement=select(self.model)
            .options(selectinload(self.model.sector))
            .options(selectinload(self.model.author))
            .options(selectinload(self.model.surveys))
            .options(
                selectinload(self.model.surveys).selectinload(
                    Survey.tree_photos
                )
            )
            .options(
                selectinload(self.model.surveys).selectinload(
                    Survey.survey_defects
                )
            )
            .options(
                selectinload(self.model.surveys)
                .selectinload(Survey.survey_defects)
                .selectinload(SurveyDefect.photos)
            )
            .options(
                selectinload(self.model.surveys)
                .selectinload(Survey.survey_defects)
                .selectinload(SurveyDefect.defect_type)
            )
            .options(
                selectinload(self.model.surveys).selectinload(Survey.author)
            )
            .where(self.model.id == id)
        )
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        filters: TreeFilter | None = None,
        skip: int = 0,
        limit: int = DEFAULT_LIMIT,
    ) -> Sequence[Tree]:
        """Получает список растений с загрузкой обследований."""
        statement = (
            select(self.model)
            .options(selectinload(self.model.sector))
            .options(selectinload(self.model.author))
            .options(selectinload(self.model.surveys))
            .options(
                selectinload(self.model.surveys).selectinload(
                    Survey.tree_photos
                )
            )
            .options(
                selectinload(self.model.surveys).selectinload(
                    Survey.survey_defects
                )
            )
            .options(
                selectinload(self.model.surveys)
                .selectinload(Survey.survey_defects)
                .selectinload(SurveyDefect.photos)
            )
            .options(
                selectinload(self.model.surveys)
                .selectinload(Survey.survey_defects)
                .selectinload(SurveyDefect.defect_type)
            )
            .options(
                selectinload(self.model.surveys).selectinload(Survey.author)
            )
        )
        if filters:
            conditions = self._build_filter_conditions(filters=filters)
            if conditions:
                statement = statement.where(and_(*conditions))

        statement = statement.order_by(self.model.id).offset(skip).limit(limit)
        result = await self.session.execute(statement=statement)
        return result.scalars().all()

    async def get_map_trees(
        self,
        filters: TreeFilter,
        skip: int = 0,
        limit: int = DEFAULT_LIMIT,
    ) -> Sequence[tuple[Tree, Any]]:
        """Получает растения для карты без загрузки обследований."""
        latest_status = (
            select(Survey.survey_status)
            .where(Survey.tree_id == self.model.id)
            .order_by(Survey.created_at.desc(), Survey.id.desc())
            .limit(1)
            .correlate(self.model)
            .scalar_subquery()
        )
        statement = select(self.model, latest_status)
        conditions = self._build_filter_conditions(filters=filters)
        if conditions:
            statement = statement.where(and_(*conditions))
        statement = statement.order_by(self.model.id).offset(skip).limit(limit)
        result = await self.session.execute(statement)
        return [(tree, survey_status) for tree, survey_status in result.all()]

    async def check_location_in_sector(
        self, wkt_location, sector: Sector
    ) -> bool:
        """
        Проверяет что местоположение растения входит в обозначенный участок.
        """
        stmt = select(ST_Contains(sector.geometry, wkt_location))
        result = await self.session.execute(stmt)
        return bool(result.scalar())
