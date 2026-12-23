import os
from pathlib import Path

from fastapi import Depends, UploadFile
from sqlalchemy.exc import IntegrityError

from app.core.constants import DEFAULT_LIMIT
from app.core.exceptions import (
    DefectTypeCreationError,
    DefectTypeRemovingError,
    DefectTypeUpdatingError,
    ExceptionDetails,
    NotFoundError,
)
from app.core.transaction_manager import atomic_transaction
from app.models import DefectType, Photo, User
from app.repositories.defect_type import DefectTypeRepository
from app.schemas import DefectTypeCreate, DefectTypeUpdate
from app.services.mixins import UpdateObjMixin
from app.services.photo_service import PhotoService
from app.utils.photo_uploader import save_uploaded_images


class DefectTypeService(UpdateObjMixin):
    """Сервисный слой для управления видами дефектов."""

    def __init__(
        self,
        repo: DefectTypeRepository = Depends(),
        photo_service: PhotoService = Depends(),
    ) -> None:
        self.repo = repo
        self.photo_service = photo_service

    async def get_all_defect_types(
        self, skip: int = 0, limit: int = DEFAULT_LIMIT
    ) -> list[DefectType]:
        """Получает список всех видов дефектов."""
        defect_types_db = await self.repo.get_multi(skip=skip, limit=limit)
        return defect_types_db

    async def create_with_photos(
        self,
        defect_type_in: DefectTypeCreate,
        files: list[UploadFile] | None = None,
    ) -> DefectType:
        """Создает новый вид дефекта с привязкой фотографий."""
        saved_file_paths = []
        photos_data = []
        try:
            if files:
                photos_data, saved_file_paths = await save_uploaded_images(
                    files=files
                )
            new_data = defect_type_in.model_dump()
            new_defect_type = DefectType(**new_data)
            async with atomic_transaction(session=self.repo.session):
                self.repo.session.add(instance=new_defect_type)
                await self.repo.session.flush()
                await self.photo_service.create_photo_batch(
                    photos_data=photos_data, defect_type_id=new_defect_type.id
                )
                await self.repo.session.refresh(
                    instance=new_defect_type, attribute_names=["images"]
                )
            return new_defect_type
        except Exception as e:
            for filename in saved_file_paths:
                os.remove(filename)
            if isinstance(e, IntegrityError):
                raise DefectTypeCreationError(
                    ExceptionDetails.ALREADY_EXIST_DEFECT_TYPE_NAME
                )
            raise DefectTypeCreationError(
                f"{ExceptionDetails.FAILED_CREATE_DEFECT_TYPE}: {e}"
            )

    async def update_defect_type(
        self, defect_type_db: DefectType, obj_in: DefectTypeUpdate
    ) -> DefectType:
        """Обновляет данные существующего вида дефекта."""
        try:
            defect_type = await self.update_obj(
                db_obj=defect_type_db, obj_in=obj_in
            )
            return defect_type
        except Exception as e:
            raise DefectTypeUpdatingError(
                f"{ExceptionDetails.FAILED_UPDATE_RECORD}: {e}"
            ) from e

    async def _stage_deletion(self, defect_type_db: DefectType) -> list[Path]:
        """Подготавливает вид дефекта и связанные изображения к удалению."""
        paths_image_to_delete = []
        for image in defect_type_db.images:
            paths_defect_type_image = await self.photo_service._stage_deletion(
                photo=image
            )
            paths_image_to_delete.extend(paths_defect_type_image)
        await self.repo.remove(id=defect_type_db.id)
        return paths_image_to_delete

    async def delete_with_images(self, defect_type_db: DefectType) -> None:
        """Удаляет вид дефекта и все связанные с ним изображения."""
        try:
            async with atomic_transaction(session=self.repo.session):
                paths_image_to_delete = await self._stage_deletion(
                    defect_type_db=defect_type_db
                )
            if paths_image_to_delete:
                for path in paths_image_to_delete:
                    if os.path.exists(path=path):
                        os.remove(path=path)
        except Exception as e:
            raise DefectTypeRemovingError(
                f"{ExceptionDetails.FAILED_REMOVE_DEFECT_TYPE}: {e}"
            ) from e
