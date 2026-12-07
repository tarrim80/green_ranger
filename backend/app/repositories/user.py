from typing import Annotated, Any

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.models import User
from app.repositories.base import BaseRepository
from app.schemas import NoFilter, UserCreate, UserUpdate


class UserRepository(BaseRepository[User, UserCreate, UserUpdate, NoFilter]):
    """Репозиторий для работы с моделью пользователей."""

    model = User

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
