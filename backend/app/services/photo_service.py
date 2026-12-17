import os
from pathlib import Path

from fastapi import Depends, UploadFile

from app.core.config import settings
from app.core.exceptions import (
    ExceptionDetails,
    PhotoRemovingError,
    PhotoUploadingError,
)
from app.core.transaction_manager import atomic_transaction
from app.models import Photo, SurveyDefect
from app.repositories.photo import PhotoRepository
from app.schemas import PhotoCreate
from app.schemas.defaults import SurveyDefectDefaults
from app.services.mixins import UpdateObjMixin
from app.utils.photo_uploader import save_uploaded_images


class PhotoService(UpdateObjMixin):
    """Сервисный слой для управления фотографиями."""

    def __init__(self, repo: PhotoRepository = Depends()) -> None:
        self.repo = repo

    async def create_photo_batch(
        self,
        photos_data: list[dict],
        defect_type_id: int | None = None,
        survey_id: int | None = None,
        survey_defect_id: int | None = None,
    ) -> list[Photo]:
        photos_to_create = []
        for image_data in photos_data:
            photo_in = PhotoCreate(
                **image_data,
                defect_type_id=defect_type_id,
                survey_id=survey_id,
                survey_defect_id=survey_defect_id,
            )
            photos_to_create.append(photo_in)
        return await self.repo.create_many(objs_in=photos_to_create)

    async def upload_and_link_photos(
        self,
        files: list[UploadFile],
        defect_type_id: int | None = None,
        survey_id: int | None = None,
        survey_defect_id: int | None = None,
        defect_to_reactivate: SurveyDefect | None = None,
    ) -> list[Photo]:

        saved_images_data, saved_file_paths = await save_uploaded_images(
            files=files
        )

        try:
            async with atomic_transaction(session=self.repo.session):
                photos_db = await self.create_photo_batch(
                    photos_data=saved_images_data,
                    defect_type_id=defect_type_id,
                    survey_id=survey_id,
                    survey_defect_id=survey_defect_id,
                )
                if photos_db and defect_to_reactivate is not None:
                    defect_to_reactivate.defect_status = (
                        SurveyDefectDefaults.DEFECT_STATUS
                    )
            return photos_db

        except Exception as e:
            for path in saved_file_paths:
                if os.path.exists(path):
                    os.remove(path)
            raise PhotoUploadingError(
                f"{ExceptionDetails.FAILED_UPLOAD_PHOTO}: {e}"
            )

    async def _stage_deletion(self, photo: Photo) -> list[Path]:
        """Подготавливает файл фотографии к физическому удалению с диска."""

        paths_photo_to_delete = [
            settings.media_root / photo.file_path,
            settings.media_root / photo.thumbnail_path,
        ]

        await self.repo.remove(id=photo.id)
        return paths_photo_to_delete

    async def delete_photo(
        self,
        photo: Photo,
        defect_to_reactivate: SurveyDefect | None = None,
    ) -> None:
        """Удаляет фотографию из базы данных и с диска."""
        try:
            async with atomic_transaction(session=self.repo.session):
                paths_photo_to_delete = await self._stage_deletion(photo=photo)
                if defect_to_reactivate is not None:
                    defect_to_reactivate.defect_status = (
                        SurveyDefectDefaults.DEFECT_STATUS
                    )
            for path in paths_photo_to_delete:
                if os.path.exists(path=path):
                    os.remove(path=path)
        except Exception as e:
            raise PhotoRemovingError(
                f"{ExceptionDetails.FAILED_REMOVE_PHOTO}: {e}"
            ) from e
