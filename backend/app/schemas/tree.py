from datetime import datetime
from typing import TYPE_CHECKING, Annotated

from geoalchemy2.elements import WKBElement, WKTElement
from geojson_pydantic import Point
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.defaults import TreeDefaults
from app.schemas.enums import SurveyStatusEnum, TreeConditionEnum
from app.utils.geometry_converter import geometry_to_dict

if TYPE_CHECKING:
    from app.schemas import (
        SectorShortRead,
        SurveyRead,
        UserShortRead,
    )

TREE_FIELDS_CONFIG = {
    "id": Field(description="Уникальный идентификатор", examples=[1, 2, 3]),
    "planting": Field(
        description="Вид насаждений",
        examples=["Одиночное", "Групповое"],
        max_length=50,
    ),
    "species": Field(
        description="Порода растения",
        examples=["Береза повислая", "Дуб черешчатый"],
        max_length=50,
    ),
    "description": Field(
        description="Описание растения",
        examples=["Дерево с раскидистой кроной у северного входа."],
    ),
    "location": Field(description="Местоположение растения (Point geometry)"),
    "azimuth": Field(
        description="Азимут от точки привязки до растения в градусах",
        examples=[180.5],
        ge=0,
        lt=360,
    ),
    "distance": Field(
        description="Расстояние от точки привязки до растения в метрах",
        examples=[15.2],
        gt=0,
    ),
    "sector_id": Field(
        description="ID учетного участка, к которому привязано растение",
        examples=[1],
    ),
    "sector": Field(
        description="Учетный участок, к которому привязано растение"
    ),
    "condition": Field(description="КСО - Коэффициент состояния объекта"),
    "is_emergency": Field(
        description="Признак аварийности/срочности", examples=[False, True]
    ),
    "author_id": Field(
        description="ID автора, зарегистрировавшего растение", examples=[5]
    ),
    "author": Field(description="Автор, зарегистрировавший растение"),
    "created_at": Field(description="Дата и время создания записи"),
    "updated_at": Field(
        description="Дата и время последнего обновления записи"
    ),
    "surveys": Field(description="Обследования"),
}


class TreeBase(BaseModel):
    """Базовая схема для растения (дерева)."""

    planting: Annotated[str, TREE_FIELDS_CONFIG["planting"]]
    species: Annotated[str, TREE_FIELDS_CONFIG["species"]]
    description: Annotated[str, TREE_FIELDS_CONFIG["description"]]
    location: Annotated[Point, TREE_FIELDS_CONFIG["location"]]
    azimuth: Annotated[float | None, TREE_FIELDS_CONFIG["azimuth"]] = None
    distance: Annotated[float | None, TREE_FIELDS_CONFIG["distance"]] = None
    condition: Annotated[
        "TreeConditionEnum", TREE_FIELDS_CONFIG["condition"]
    ] = TreeDefaults.CONDITION
    is_emergency: Annotated[bool, TREE_FIELDS_CONFIG["is_emergency"]] = (
        TreeDefaults.IS_EMERGENCY
    )


class TreeCreate(TreeBase):
    """Схема для создания растения."""

    sector_id: Annotated[int, TREE_FIELDS_CONFIG["sector_id"]]


class TreeCreateWithAuthor(TreeCreate):
    """Схема для создания растения с указанием автора."""

    author_id: Annotated[int, TREE_FIELDS_CONFIG["author_id"]]


class TreeUpdate(BaseModel):
    """Схема для обновления растения."""

    planting: Annotated[str | None, TREE_FIELDS_CONFIG["planting"]] = None
    species: Annotated[str | None, TREE_FIELDS_CONFIG["species"]] = None
    description: Annotated[str | None, TREE_FIELDS_CONFIG["description"]] = (
        None
    )
    location: Annotated[Point | None, TREE_FIELDS_CONFIG["location"]] = None
    azimuth: Annotated[float | None, TREE_FIELDS_CONFIG["azimuth"]] = None
    distance: Annotated[float | None, TREE_FIELDS_CONFIG["distance"]] = None
    sector_id: Annotated[int | None, TREE_FIELDS_CONFIG["sector_id"]] = None
    condition: Annotated[
        "TreeConditionEnum | None", TREE_FIELDS_CONFIG["condition"]
    ] = None
    is_emergency: Annotated[
        bool | None, TREE_FIELDS_CONFIG["is_emergency"]
    ] = None


class TreeRead(TreeBase):
    """Схема для чтения растения со связанными сущностями."""

    id: Annotated[int, TREE_FIELDS_CONFIG["id"]]
    sector: Annotated["SectorShortRead", TREE_FIELDS_CONFIG["sector"]]
    author: Annotated["UserShortRead", TREE_FIELDS_CONFIG["author"]]
    created_at: Annotated[datetime, TREE_FIELDS_CONFIG["created_at"]]
    updated_at: Annotated[datetime, TREE_FIELDS_CONFIG["updated_at"]]
    surveys: Annotated[list["SurveyRead"], TREE_FIELDS_CONFIG["surveys"]]

    model_config = ConfigDict(from_attributes=True)

    @field_validator("location", mode="before")
    @classmethod
    def parse_geometry(cls, element: WKTElement | WKBElement | dict) -> dict:
        return geometry_to_dict(element)


class TreeShortRead(BaseModel):
    """Схема для краткого представления растения."""

    id: Annotated[int, TREE_FIELDS_CONFIG["id"]]
    sector: Annotated["SectorShortRead", TREE_FIELDS_CONFIG["sector"]]
    condition: Annotated["TreeConditionEnum", TREE_FIELDS_CONFIG["condition"]]
    is_emergency: Annotated[bool, TREE_FIELDS_CONFIG["is_emergency"]]

    model_config = ConfigDict(from_attributes=True)


class TreeMapRead(BaseModel):
    """Краткие данные растения для отображения на карте."""

    id: Annotated[int, TREE_FIELDS_CONFIG["id"]]
    species: Annotated[str, TREE_FIELDS_CONFIG["species"]]
    location: Annotated[Point, TREE_FIELDS_CONFIG["location"]]
    sector_id: Annotated[int, TREE_FIELDS_CONFIG["sector_id"]]
    condition: Annotated[TreeConditionEnum, TREE_FIELDS_CONFIG["condition"]]
    is_emergency: Annotated[bool, TREE_FIELDS_CONFIG["is_emergency"]]
    latest_survey_status: SurveyStatusEnum | None = None

    model_config = ConfigDict(from_attributes=True)

    @field_validator("location", mode="before")
    @classmethod
    def parse_geometry(cls, element: WKTElement | WKBElement | dict) -> dict:
        return geometry_to_dict(element)


class TreeFilter(BaseModel):
    """Схема для фильтрации деревьев."""

    species: Annotated[str | None, TREE_FIELDS_CONFIG["species"]] = None
    condition: Annotated[
        "TreeConditionEnum|None", TREE_FIELDS_CONFIG["condition"]
    ] = None
    sector_id: Annotated[int | None, TREE_FIELDS_CONFIG["sector_id"]] = None
    is_emergency: Annotated[
        bool | None, TREE_FIELDS_CONFIG["is_emergency"]
    ] = None
    west: float | None = Field(
        default=None, ge=-180, le=180, allow_inf_nan=False,
        description="Западная долгота видимой области в WGS84",
    )
    south: float | None = Field(
        default=None, ge=-90, le=90, allow_inf_nan=False,
        description="Южная широта видимой области в WGS84",
    )
    east: float | None = Field(
        default=None, ge=-180, le=180, allow_inf_nan=False,
        description="Восточная долгота видимой области в WGS84",
    )
    north: float | None = Field(
        default=None, ge=-90, le=90, allow_inf_nan=False,
        description="Северная широта видимой области в WGS84",
    )
