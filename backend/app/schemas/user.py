from typing import Annotated

from fastapi_users import schemas
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from app.schemas.enums import RoleEnum

USER_NAME_MAX_LENGTH = 100
UserName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=USER_NAME_MAX_LENGTH
    ),
]

USER_FIELDS_CONFIG = {
    "id": Field(description="Уникальный идентификатор", examples=[1, 2, 3]),
    "telegram_id": Field(
        description="Уникальный идентификатор в телеграмм",
        examples=[1, 2, 3],
    ),
    "firstname": Field(description="Имя пользователя", examples=["Иван"]),
    "lastname": Field(description="Фамилия пользователя", examples=["Иванов"]),
    "fullname": Field(description="Полное имя", examples=["Иван Иванов"]),
    "role": Field(description="Роль пользователя. Регулирует права доступа"),
    "team_id": Field(
        description="Идентификатор команды волонтёров", examples=[1, 2, 3]
    ),
    "is_active": Field(
        description="Признак активности пользователя", examples=[True, False]
    ),
}


class UserRead(schemas.BaseUser[int]):
    """Схема для чтения данных пользователя."""

    telegram_id: Annotated[int | None, USER_FIELDS_CONFIG["telegram_id"]]
    firstname: Annotated[
        str | None,
        USER_FIELDS_CONFIG["firstname"],
        Field(max_length=USER_NAME_MAX_LENGTH),
    ]
    lastname: Annotated[
        str | None,
        USER_FIELDS_CONFIG["lastname"],
        Field(max_length=USER_NAME_MAX_LENGTH),
    ]
    role: Annotated[RoleEnum, USER_FIELDS_CONFIG["role"]]
    team_id: Annotated[int | None, USER_FIELDS_CONFIG["team_id"]]


class UserCreate(schemas.BaseUserCreate):
    """Схема для создания пользователя."""

    telegram_id: Annotated[int | None, USER_FIELDS_CONFIG["telegram_id"]] = (
        None
    )
    firstname: Annotated[UserName, USER_FIELDS_CONFIG["firstname"]]
    lastname: Annotated[UserName, USER_FIELDS_CONFIG["lastname"]]


class UserProfileUpdate(schemas.BaseUserUpdate):
    """Схема для обновления только личных данных пользователя."""

    firstname: Annotated[UserName | None, USER_FIELDS_CONFIG["firstname"]] = (
        None
    )
    lastname: Annotated[UserName | None, USER_FIELDS_CONFIG["lastname"]] = None

    @field_validator("firstname", "lastname", mode="before")
    @classmethod
    def validate_name_not_null(cls, value):
        if value is None:
            raise ValueError("Имя и фамилия не могут быть пустыми")
        return value


class UserUpdate(UserProfileUpdate):
    """Схема для обновления всех данных пользователя."""

    role: Annotated[RoleEnum | None, USER_FIELDS_CONFIG["role"]] = None
    team_id: Annotated[int | None, USER_FIELDS_CONFIG["team_id"]] = None


class UserShortRead(BaseModel):
    """Схема для краткого представления пользователя."""

    id: Annotated[int, USER_FIELDS_CONFIG["id"]]
    fullname: Annotated[str, USER_FIELDS_CONFIG["fullname"]]
    role: Annotated[RoleEnum, USER_FIELDS_CONFIG["role"]]
    is_active: Annotated[bool, USER_FIELDS_CONFIG["is_active"]]
    team_id: Annotated[int | None, USER_FIELDS_CONFIG["team_id"]]

    model_config = ConfigDict(from_attributes=True)
