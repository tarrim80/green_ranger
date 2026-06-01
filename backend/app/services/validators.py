from operator import attrgetter
from typing import TYPE_CHECKING

from app.api.constants import ValidationMessages
from app.core.exceptions import ExceptionDetails, NotAllowedError
from app.schemas.enums import SurveyStatusEnum, TreeConditionEnum

if TYPE_CHECKING:
    from app.models import Survey, Tree, User

TRANSIENT_STATUSES = (
    SurveyStatusEnum.ON_REVIEW,
    SurveyStatusEnum.NEEDS_CORRECTION,
)


def validate_leader_is_member(leader_id: int, member_ids: list[int]) -> None:
    """Проверяет, что назначаемый лидер команды является ее участником."""
    if leader_id not in member_ids:
        raise ValueError(ValidationMessages.LEADER_NOT_A_MEMBER)


def validate_user_is_free_for_team(user: "User") -> None:
    """Проверяет, что пользователь не состоит ни в какой команде."""
    if user.team_id is not None:
        raise ValueError(ValidationMessages.NOT_ALLOWED_ADD_OTHER_TEAM)


def validate_photo_links(data: dict) -> None:
    """Проверяет, что фотография связана хотя бы с одной сущностью."""
    if not any(
        (
            data.get("defect_type_id"),
            data.get("survey_id"),
            data.get("survey_defect_id"),
        )
    ):
        raise ValueError(ValidationMessages.PHOTO_HAS_NO_LINKS)


async def validate_survey_not_completed(survey_db: "Survey") -> None:
    """Проверяет обследование на завершённость."""
    if survey_db.survey_status not in TRANSIENT_STATUSES:
        raise NotAllowedError(ExceptionDetails.CANNOT_UPDATE_COMPLETED_SURVEYS)


async def validate_status_transition(
    survey_db: "Survey", new_status: SurveyStatusEnum | None
) -> None:
    """Проверяет возможность изменения статуса обследования."""
    if not new_status:
        return

    if survey_db not in survey_db.tree.surveys:
        survey_db.tree.surveys.append(survey_db)

    all_surveys = sorted(survey_db.tree.surveys, key=attrgetter("created_at"))
    current_index = all_surveys.index(survey_db)
    if new_status == SurveyStatusEnum.APPROVED:
        previous_surveys = all_surveys[:current_index]
        if any(
            s.survey_status in TRANSIENT_STATUSES for s in previous_surveys
        ):
            raise NotAllowedError(
                ExceptionDetails.PREVIOUS_SURVEYS_NOT_COMPLETED
            )
    if new_status in TRANSIENT_STATUSES:
        is_last = current_index == len(all_surveys) - 1
        if not is_last:
            raise NotAllowedError(
                ExceptionDetails.CANNOT_RESET_STATUS_FOR_OLD_SURVEY
            )


async def validate_tree_not_removed(tree_db: "Tree") -> None:
    """Проверяет, что растение не было удалено."""
    if tree_db.condition == TreeConditionEnum.REMOVED:
        raise NotAllowedError(
            ExceptionDetails.CANNOT_CREATE_SURVEY_FOR_REMOVED_TREE
        )
