from fastapi import APIRouter, Depends, Query, status

from app.api.v1.dependencies import (
    check_tree_creation_access,
    check_tree_modification_access,
    get_sector_from_body,
    get_tree_db,
)
from app.core.permissions import (
    IsCurator,
    IsVolunteer,
    permission_dependency,
)
from app.core.constants import DEFAULT_LIMIT
from app.core.user import current_user
from app.models import Sector, Tree, User
from app.schemas import (
    TreeCreate,
    TreeCreateWithAuthor,
    TreeFilter,
    TreeRead,
    TreeUpdate,
)
from app.schemas.tree import TreeMapRead
from app.services.tree_service import TreeService

router = APIRouter()


@router.get(
    path="/trees",
    response_model=list[TreeRead],
    summary="Получение списка растений",
    description=(
        "Возвращает страницу растений. Если страница заполнена, "
        "запросите следующую с увеличенным skip. Для области карты "
        "передайте все четыре границы: west, south, east и north."
    ),
)
async def get_all_trees(
    service: TreeService = Depends(),
    filters: TreeFilter = Depends(),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=DEFAULT_LIMIT),
) -> list[TreeRead]:
    trees_db = await service.get_all_trees(
        filters=filters, skip=skip, limit=limit
    )
    return [TreeRead.model_validate(obj=tree_db) for tree_db in trees_db]


@router.get(
    path="/trees/map",
    response_model=list[TreeMapRead],
    summary="Получение растений для карты",
    description=(
        "Возвращает краткие данные растений в указанной области. "
        "Для фильтра области передайте все четыре границы: west, south, "
        "east и north. Если страница заполнена, запросите следующую "
        "с увеличенным skip."
    ),
)
async def get_trees_for_map(
    service: TreeService = Depends(),
    filters: TreeFilter = Depends(),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=DEFAULT_LIMIT),
) -> list[TreeMapRead]:
    trees = await service.get_map_trees(filters=filters, skip=skip, limit=limit)
    return [
        TreeMapRead.model_validate(tree).model_copy(
            update={"latest_survey_status": survey_status}
        )
        for tree, survey_status in trees
    ]


@router.get(
    path="/trees/{tree_id}",
    response_model=TreeRead,
    status_code=status.HTTP_200_OK,
    summary="Получение растения",
    description="Показывает растение (дерево) по идентификатору (id).",
)
async def get_tree(
    tree_db: Tree = Depends(dependency=get_tree_db),
) -> TreeRead:
    return TreeRead.model_validate(obj=tree_db)


@router.get(
    path="/sectors/{sector_id}/trees",
    response_model=list[TreeRead],
    status_code=status.HTTP_200_OK,
    summary="Получение всех растений на участке",
    description="Показывает список всех растений (деревьев) на учетном участке\
        с определенным идентификатором (id).",
)
async def get_trees_by_sector_id(
    sector_id: int, service: TreeService = Depends()
) -> list[TreeRead]:
    trees_db = await service.get_trees_by_sector_id(sector_id=sector_id)
    return [TreeRead.model_validate(obj=tree_db) for tree_db in trees_db]


@router.post(
    path="/trees",
    response_model=TreeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создание нового растения",
    description="Создает новое растение (дерево).",
    dependencies=[
        Depends(dependency=permission_dependency(permission=IsVolunteer)),
        Depends(dependency=check_tree_creation_access),
    ],
)
async def create_tree(
    tree_in: TreeCreate,
    current_user: User = Depends(dependency=current_user),
    sector: Sector = Depends(dependency=get_sector_from_body),
    service: TreeService = Depends(),
) -> TreeRead:
    tree_with_author = TreeCreateWithAuthor(
        **tree_in.model_dump(), author_id=current_user.id
    )

    tree_db = await service.create_tree(obj_in=tree_with_author, sector=sector)
    return TreeRead.model_validate(obj=tree_db)


@router.patch(
    path="/trees/{tree_id}",
    response_model=TreeRead,
    summary="Изменение растения",
    description="Изменяет поля записи растения по идентификатору (id).",
    dependencies=[
        Depends(dependency=permission_dependency(permission=IsCurator)),
        Depends(dependency=check_tree_modification_access),
    ],
)
async def update_tree(
    tree_in: TreeUpdate,
    tree_db: Tree = Depends(dependency=get_tree_db),
    service: TreeService = Depends(),
) -> TreeRead:
    tree_update_db = await service.update_tree(obj_in=tree_in, tree_db=tree_db)
    return TreeRead.model_validate(obj=tree_update_db)


@router.delete(
    path="/trees/{tree_id}",
    description="Нельзя удалять зарегистрированные растения. Измените статус \
        растения на `Растение удалено`",
    deprecated=True,
    dependencies=[
        Depends(dependency=permission_dependency(permission=IsCurator)),
        Depends(dependency=check_tree_modification_access),
    ],
)
async def delete_tree(tree_id: int, service: TreeService = Depends()) -> None:
    await service.delete_tree(tree_id=tree_id)
