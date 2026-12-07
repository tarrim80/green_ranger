from app.schemas.base import NoFilter
from app.schemas.defect_type import (
    DefectTypeCreate,
    DefectTypeRead,
    DefectTypeShortRead,
    DefectTypeUpdate,
)
from app.schemas.enums import (
    DefectStatusEnum,
    RoleEnum,
    SurveyStatusEnum,
    TreeConditionEnum,
)
from app.schemas.photo import (
    PhotoCreate,
    PhotoRead,
    PhotoUpdate,
)
from app.schemas.sector import (
    SectorCreate,
    SectorRead,
    SectorShortRead,
    SectorUpdate,
)
from app.schemas.survey import (
    SurveyCreate,
    SurveyFilter,
    SurveyRead,
    SurveyShortRead,
    SurveyUpdate,
)
from app.schemas.survey_defect import (
    SurveyDefectCreate,
    SurveyDefectFilter,
    SurveyDefectRead,
    SurveyDefectUpdate,
)
from app.schemas.team import (
    TeamCreate,
    TeamRead,
    TeamShortRead,
    TeamUpdate,
)
from app.schemas.tree import (
    TreeCreate,
    TreeCreateWithAuthor,
    TreeFilter,
    TreeRead,
    TreeShortRead,
    TreeUpdate,
)
from app.schemas.user import (
    UserCreate,
    UserRead,
    UserShortRead,
    UserUpdate,
)

all_schemas = [
    DefectTypeRead,
    PhotoRead,
    SectorRead,
    SectorShortRead,
    SurveyRead,
    SurveyFilter,
    SurveyShortRead,
    SurveyDefectRead,
    SurveyDefectFilter,
    TeamRead,
    TeamShortRead,
    TreeRead,
    TreeShortRead,
    UserRead,
    UserShortRead,
    TreeCreate,
    TreeCreateWithAuthor,
    TreeUpdate,
    TreeUpdate,
    TreeFilter,
]


for schema in all_schemas:
    if hasattr(schema, "model_rebuild"):
        schema.model_rebuild()
