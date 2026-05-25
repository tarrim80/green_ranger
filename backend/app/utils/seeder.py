import asyncio
import io
import logging
import random
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Tuple, cast

from faker import Faker
from fastapi import UploadFile
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from geojson_pydantic import Point as GeoPoint
from shapely.geometry import Point as ShapelyPoint
from shapely.geometry import Polygon
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import AsyncSessionLocal
from app.core.user import UserManager
from app.models import DefectType, Survey, User
from app.repositories import (
    DefectTypeRepository,
    PhotoRepository,
    SectorRepository,
    SurveyDefectRepository,
    SurveyRepository,
    TeamRepository,
    TreeRepository,
    UserRepository,
)
from app.schemas.defect_type import DefectTypeCreate
from app.schemas.enums import (
    DefectStatusEnum,
    RoleEnum,
    SurveyStatusEnum,
    TreeConditionEnum,
)
from app.schemas.sector import SectorCreate
from app.schemas.survey import SurveyCreate, SurveyUpdate
from app.schemas.survey_defect import SurveyDefectCreate
from app.schemas.team import TeamCreate
from app.schemas.tree import TreeCreateWithAuthor
from app.schemas.user import UserCreate, UserUpdate
from app.services.defect_type_service import DefectTypeService
from app.services.photo_service import PhotoService
from app.services.sector_service import SectorService
from app.services.survey_defect_service import SurveyDefectService
from app.services.survey_service import SurveyService
from app.services.team_service import TeamService
from app.services.tree_service import TreeService
from app.utils.geometry_converter import geometry_to_dict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seeder")

fake_ru = Faker("ru_RU")

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ASSETS_DIR = BASE_DIR.parent / "assets"
TREES_ASSETS = ASSETS_DIR / "Trees"
DEFECTS_ASSETS = ASSETS_DIR / "Defects"
DEFECT_TYPES_ASSETS = ASSETS_DIR / "DefectTypes"

DEFECT_TYPES_DATA = [
    {
        "name": "Сухостой",
        "description": "Мёртвое дерево. Дерево, не имеющее кроны.",
        "folder": "Сухостой",
    },
    {
        "name": "Трещина",
        "description": "Глубокий раскол в коре, проникающий и расширяющийся в древесине.",
        "folder": "Трещина",
    },
    {
        "name": "Опасный наклон ствола",
        "description": "Дерево имеет наклон ствола более 30° либо явные признаки выхода корней дерева на поверхность.",
        "folder": "Опасный наклон ствола",
    },
    {
        "name": "Малые углы отхождения ветви от ствола",
        "description": "В месте отхождения ветви под малым углом образуется карман из коры.",
        "folder": "Малый угол отхождения ветви",
    },
    {
        "name": "Нарушения в структуре дерева (гниения)",
        "description": "В результате деятельности грибков (например, трутовиков) дерево разрушается изнутри",
        "folder": "Гниение",
    },
    {
        "name": "Некроз",
        "description": "Некрозом является локализованный участок на стволе или ветви, где кора повреждена или отсутствует.",
        "folder": "Некроз",
    },
    {
        "name": "Нарушения корневой системы",
        "description": "Такие деревья могут упасть без предупреждения даже под тяжестью листьев.",
        "folder": "Нарушения корневой системы",
    },
    {
        "name": "Слабая структура скелета дерева",
        "description": "Особо опасна большая ветвь, непропорциональная остальной кроне",
        "folder": "Слабая структура скелета дерева",
    },
]

SECTORS_DATA = [
    {
        "name": "Березовая роща",
        "species": "Береза",
        "coords": [
            (76.911160, 43.224378),
            (76.910900, 43.223200),
            (76.911797, 43.222894),
            (76.912824, 43.223035),
            (76.912417, 43.223793),
            (76.911160, 43.224378),
        ],
    },
    {
        "name": "Дубовый склон",
        "species": "Дуб",
        "coords": [
            (76.911800, 43.222900),
            (76.910900, 43.223200),
            (76.910500, 43.220500),
            (76.912200, 43.220700),
            (76.913839, 43.220730),
            (76.913467, 43.221749),
            (76.913168, 43.222341),
            (76.912832, 43.222981),
            (76.911800, 43.222900),
        ],
    },
    {
        "name": "Осиновая низина",
        "species": "Осина",
        "coords": [
            (76.912200, 43.220700),
            (76.910500, 43.220500),
            (76.911100, 43.217500),
            (76.913100, 43.217800),
            (76.914515, 43.218932),
            (76.914245, 43.219623),
            (76.912200, 43.220700),
        ],
    },
    {
        "name": "Сосновый бор",
        "species": "Сосна",
        "coords": [
            (76.913100, 43.217800),
            (76.911100, 43.217500),
            (76.911600, 43.214800),
            (76.914200, 43.214600),
            (76.914659, 43.216564),
            (76.916411, 43.216483),
            (76.917244, 43.216239),
            (76.917944, 43.217359),
            (76.916968, 43.217775),
            (76.916502, 43.218705),
            (76.914862, 43.218919),
            (76.914264, 43.218520),
            (76.913100, 43.217800),
        ],
    },
    {
        "name": "Березовый тупик",
        "species": "Береза",
        "coords": [
            (76.914200, 43.214600),
            (76.911600, 43.214800),
            (76.911659, 43.214439),
            (76.915649, 43.213992),
            (76.915300, 43.214900),
            (76.914200, 43.214600),
        ],
    },
    {
        "name": "Южный склон",
        "species": "Дуб",
        "coords": [
            (76.915300, 43.214900),
            (76.915660, 43.213985),
            (76.916193, 43.213769),
            (76.916358, 43.212522),
            (76.918300, 43.213100),
            (76.919100, 43.214800),
            (76.917200, 43.215800),
            (76.915300, 43.214900),
        ],
    },
    {
        "name": "Восточный край",
        "species": "Сосна",
        "coords": [
            (76.917200, 43.215800),
            (76.919100, 43.214800),
            (76.921200, 43.215300),
            (76.920100, 43.217000),
            (76.918100, 43.217400),
            (76.917200, 43.215800),
        ],
    },
    {
        "name": "Тихий уголок",
        "species": "Осина",
        "coords": [
            (76.918100, 43.217400),
            (76.920100, 43.217000),
            (76.919600, 43.218200),
            (76.918000, 43.219200),
            (76.916400, 43.219100),
            (76.917000, 43.217900),
            (76.918100, 43.217400),
        ],
    },
    {
        "name": "Центральный парк",
        "species": "Дуб",
        "coords": [
            (76.914591, 43.219004),
            (76.918000, 43.219200),
            (76.915447, 43.224311),
            (76.915700, 43.226200),
            (76.913200, 43.225900),
            (76.911300, 43.225700),
            (76.911400, 43.224700),
            (76.912500, 43.223800),
            (76.913700, 43.221624),
            (76.914591, 43.219004),
        ],
    },
]

SURVEY_NOTES = [
    "Дерево выглядит стабильно.",
    "Крона в хорошем состоянии.",
    "Листва густая, признаков болезни нет.",
    "Наблюдается небольшое ухудшение состояния.",
    "Требуется повторный осмотр через месяц.",
    "После лечения состояние стабилизировалось.",
    "Плановый мониторинг.",
    "Ствол выглядит крепким.",
]

DEFECT_NOTES = [
    "Требует обработки.",
    "Состояние стабильное.",
    "Замечено развитие поражения.",
    "Рекомендуется санитарная обрезка.",
    "Признаков заживления нет.",
    "Дефект старый, не прогрессирует.",
]

TEAM_NAMES = [
    "Зеленый патруль",
    "Хранители леса",
    "Юные экологи",
    "Лесные следопыты",
    "Эко-отряд «Росток»",
    "Лесной дозор",
    "Друзья природы",
    "Зеленая ветка",
    "Хранители дубравы",
    "Эко-волна",
    "Чистый исток",
    "Юннаты Ботсада",
]


def get_random_point_in_polygon(
    poly_coords: List[Tuple[float, float]],
) -> GeoPoint:
    """Генерирует случайную точку внутри полигона."""
    polygon = Polygon(poly_coords)
    minx, miny, maxx, maxy = polygon.bounds
    while True:
        p = ShapelyPoint(
            random.uniform(minx, maxx), random.uniform(miny, maxy)
        )
        if polygon.contains(p):
            return GeoPoint(type="Point", coordinates=(p.x, p.y))  # type: ignore


class MockUploadFile(UploadFile):
    """Эмуляция UploadFile для сервисов."""

    def __init__(self, file_path: Path):
        file_bytes = file_path.read_bytes()
        super().__init__(file=io.BytesIO(file_bytes), filename=file_path.name)


class Seeder:
    """Класс для наполнения БД тестовыми данными с использованием сервисного слоя."""

    def __init__(self, session: AsyncSession):
        self.session = session

        photo_repo = PhotoRepository(session)
        defect_type_repo = DefectTypeRepository(session)
        sector_repo = SectorRepository(session)
        team_repo = TeamRepository(session)
        user_repo = UserRepository(session)
        tree_repo = TreeRepository(session)
        survey_repo = SurveyRepository(session)
        defect_repo = SurveyDefectRepository(session)

        self.photo_service = PhotoService(repo=photo_repo)
        self.defect_type_service = DefectTypeService(
            repo=defect_type_repo, photo_service=self.photo_service
        )
        self.sector_service = SectorService(repo=sector_repo)
        self.team_service = TeamService(repo=team_repo, user_repo=user_repo)
        self.tree_service = TreeService(
            repo=tree_repo, sector_repo=sector_repo
        )
        self.survey_defect_service = SurveyDefectService(
            repo=defect_repo, photo_service=self.photo_service
        )
        self.survey_service = SurveyService(
            repo=survey_repo,
            tree_service=self.tree_service,
            defect_service=self.survey_defect_service,
            photo_service=self.photo_service,
        )

        user_db = SQLAlchemyUserDatabase(session, User)
        self.user_manager = UserManager(user_db, session)

    async def cleanup_db(self):
        """Очищает базу данных и медиа-директорию перед сидингом."""
        logger.info("-> Очистка базы данных и медиа...")
        try:
            photo_dir = settings.media_root / "photo"
            if photo_dir.exists():
                for item in photo_dir.iterdir():
                    if item.is_file():
                        item.unlink()
                    elif item.is_dir():
                        shutil.rmtree(item)

            await self.session.execute(
                text('UPDATE "user" SET team_id = NULL;')
            )

            tables = [
                "photo",
                "survey_defect",
                "survey",
                "tree",
                "sector",
                "team",
                "defect_type",
            ]
            for table in tables:
                await self.session.execute(text(f"DELETE FROM {table};"))
                try:
                    await self.session.execute(
                        text(
                            f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), 1, false);"
                        )
                    )
                except Exception:
                    continue

            await self.session.execute(
                text('DELETE FROM "user" WHERE id != 1;')
            )
            await self.session.execute(
                text(
                    "SELECT setval(pg_get_serial_sequence('user', 'id'), 1, true);"
                )
            )
            await self.session.commit()
        except Exception as e:
            logger.error(f"Ошибка при очистке БД: {e}")
            await self.session.rollback()
            raise e

    async def seed_defect_types(self):
        """Наполняет справочник видов дефектов с загрузкой эталонных фото."""
        logger.info("-> Создание справочника дефектов...")
        for idx, dt in enumerate(DEFECT_TYPES_DATA, 1):
            try:
                stmt = select(DefectType).where(DefectType.name == dt["name"])
                if (await self.session.execute(stmt)).scalar():
                    continue

                files = []
                if DEFECT_TYPES_ASSETS.exists():
                    pattern = f"defect_{idx}_*.jpg"
                    imgs = list(DEFECT_TYPES_ASSETS.glob(pattern))
                    for img in imgs:
                        files.append(cast(UploadFile, MockUploadFile(img)))

                await self.defect_type_service.create_with_photos(
                    DefectTypeCreate(
                        name=dt["name"], description=dt["description"]
                    ),
                    files,
                )
                await asyncio.sleep(0.01)
            except Exception as e:
                logger.error(
                    f"Ошибка при создании вида дефекта {dt['name']}: {e}"
                )

    async def seed_users(self) -> Tuple[List[User], List[User]]:
        """Создает волонтеров и кураторов."""
        logger.info("-> Создание волонтеров и кураторов...")
        all_users = []
        for i in range(20):
            try:
                gender = random.choice(["male", "female"])
                fn = (
                    fake_ru.first_name_male()
                    if gender == "male"
                    else fake_ru.first_name_female()
                )
                ln = (
                    fake_ru.last_name_male()
                    if gender == "male"
                    else fake_ru.last_name_female()
                )
                email = f"{fake_ru.lexify('???')}@gr.com".lower()

                u = await self.user_manager.create(
                    UserCreate(
                        email=email,
                        password="123",
                        telegram_id=random.randint(100000, 999999),
                        firstname=fn,
                        lastname=ln,
                        is_active=True,
                    )
                )
                all_users.append(u)
                await asyncio.sleep(0.01)
            except Exception as e:
                logger.error(f"Ошибка при создании пользователя {i}: {e}")

        curators = random.sample(all_users, min(5, len(all_users)))
        volunteers = [u for u in all_users if u not in curators]

        for c in curators:
            try:
                await self.user_manager.update(
                    UserUpdate(role=RoleEnum.CURATOR), c
                )
                await asyncio.sleep(0.01)
            except Exception as e:
                logger.error(f"Ошибка при назначении куратора {c.id}: {e}")

        return curators, volunteers

    async def seed_sectors_and_teams(
        self, curators: List[User], volunteers: List[User]
    ):
        """Создает команды и закрепляет их за секторами."""
        logger.info("-> Создание участков и команд...")
        teams = []
        v_pool = list(volunteers)
        names_pool = list(TEAM_NAMES)
        random.shuffle(names_pool)

        for _ in range(5):
            try:
                if len(v_pool) < 3 or not names_pool:
                    break
                members = [
                    v_pool.pop() for _ in range(random.randint(3, 4)) if v_pool
                ]
                m_ids = [m.id for m in members]
                t = await self.team_service.create_team(
                    TeamCreate(
                        name=names_pool.pop(),
                        leader_id=random.choice(m_ids),
                        member_ids=m_ids,
                    )
                )
                teams.append(t)
                await asyncio.sleep(0.01)
            except Exception as e:
                logger.error(f"Ошибка при создании команды: {e}")

        sectors_info = []
        for sd in SECTORS_DATA:
            try:
                s = await self.sector_service.create_sector(
                    SectorCreate(
                        name=sd["name"],
                        color=f"#{random.randint(0, 0xFFFFFF):06x}",
                        geometry={
                            "type": "Polygon",
                            "coordinates": [sd["coords"]],
                        },
                        curator_id=random.choice(curators).id,
                        team_id=random.choice(teams).id if teams else None,
                    )
                )
                sectors_info.append((s, sd["species"]))
                await asyncio.sleep(0.01)
            except Exception as e:
                logger.error(f"Ошибка при создании сектора {sd['name']}: {e}")
        return sectors_info

    async def seed_trees_and_history(self, sectors_info):
        """Создает деревья и цепочку обследований с дефектами."""
        logger.info("-> Расчет площадей и плотности посадки...")

        areas_data = []
        for sector, species in sectors_info:
            sector_geo = geometry_to_dict(sector.geometry)
            poly = Polygon(sector_geo["coordinates"][0])
            areas_data.append(
                {
                    "sector": sector,
                    "species": species,
                    "poly": poly,
                    "area": poly.area,
                }
            )

        min_area = min(d["area"] for d in areas_data)
        max_area = max(d["area"] for d in areas_data)
        area_range = max_area - min_area if max_area > min_area else 1

        defect_types = (
            (await self.session.execute(select(DefectType))).scalars().all()
        )

        for data in areas_data:
            sector = data["sector"]
            species = data["species"]
            poly = data["poly"]

            if max_area == min_area:
                num_trees_target = 50
            else:
                num_trees_target = int(
                    20 + (data["area"] - min_area) / area_range * 180
                )

            minx, miny, maxx, maxy = poly.bounds
            width = maxx - minx
            height = maxy - miny

            efficiency = poly.area / (width * height)
            num_points_to_try = int(num_trees_target / efficiency)

            step = ((width * height) / num_points_to_try) ** 0.5

            team_members = sector.team.members if sector.team else []
            trees_planted = 0

            x = minx
            while x < maxx:
                y = miny
                while y < maxy:
                    try:
                        noise_x = random.uniform(-step * 0.4, step * 0.4)
                        noise_y = random.uniform(-step * 0.4, step * 0.4)

                        point_x = x + noise_x
                        point_y = y + noise_y

                        if not poly.contains(ShapelyPoint(point_x, point_y)):
                            y += step
                            continue

                        if team_members and random.random() < 0.85:
                            tree_author_id = random.choice(team_members).id
                        else:
                            tree_author_id = sector.curator_id

                        tree = await self.tree_service.create_tree(
                            TreeCreateWithAuthor(
                                planting="Одиночное",
                                species=species,
                                description=fake_ru.sentence(),
                                location=GeoPoint(type="Point", coordinates=(point_x, point_y)),  # type: ignore
                                sector_id=sector.id,
                                author_id=tree_author_id,
                                is_emergency=random.random() < 0.05,
                            ),
                            sector,
                        )
                        trees_planted += 1

                        current_cond = TreeConditionEnum.HEALTHY
                        active_defects = []
                        num_surveys = random.randint(1, 4)

                        for s_idx in range(num_surveys):
                            await asyncio.sleep(0.005)

                            if team_members and random.random() < 0.95:
                                survey_author_id = random.choice(
                                    team_members
                                ).id
                            else:
                                survey_author_id = sector.curator_id

                            if random.random() < 0.15:
                                current_cond = random.choice(
                                    list(TreeConditionEnum)
                                )

                            folder = TREES_ASSETS / species
                            survey_files = []
                            if folder.exists():
                                imgs = list(folder.glob("*.jpg"))
                                if imgs:
                                    survey_files = [
                                        cast(
                                            UploadFile,
                                            MockUploadFile(
                                                random.choice(imgs)
                                            ),
                                        )
                                    ]

                            survey = (
                                await self.survey_service.create_with_photos(
                                    SurveyCreate(
                                        tree_id=tree.id,
                                        age=random.randint(10, 80),
                                        height=random.uniform(3, 20),
                                        diameter=random.uniform(15, 60),
                                        condition=current_cond,
                                        is_emergency_report=random.random()
                                        < 0.1,
                                        note=random.choice(SURVEY_NOTES),
                                        author_id=survey_author_id,
                                    ),
                                    survey_files,
                                )
                            )

                            is_last = s_idx == num_surveys - 1
                            if is_last:
                                final_status = random.choices(
                                    [
                                        SurveyStatusEnum.ON_REVIEW,
                                        SurveyStatusEnum.APPROVED,
                                        SurveyStatusEnum.NEEDS_CORRECTION,
                                        SurveyStatusEnum.REJECTED,
                                    ],
                                    weights=[40, 30, 20, 10],
                                )[0]
                            else:
                                final_status = random.choices(
                                    [
                                        SurveyStatusEnum.APPROVED,
                                        SurveyStatusEnum.REJECTED,
                                    ],
                                    weights=[90, 10],
                                )[0]

                            if final_status != SurveyStatusEnum.ON_REVIEW:
                                await self.survey_service.update_survey_with_photos(
                                    survey_db=survey,
                                    obj_in=SurveyUpdate(
                                        survey_status=final_status
                                    ),
                                    files=None,
                                )

                            if current_cond not in [
                                TreeConditionEnum.HEALTHY,
                                TreeConditionEnum.REMOVED,
                            ]:
                                if (
                                    len(active_defects) < 2
                                    and random.random() < 0.4
                                ):
                                    dt = random.choice(defect_types)
                                    active_defects.append(
                                        {
                                            "type_id": dt.id,
                                            "desc": random.choice(
                                                DEFECT_NOTES
                                            ),
                                            "folder": next(
                                                d["folder"]
                                                for d in DEFECT_TYPES_DATA
                                                if d["name"] == dt.name
                                            ),
                                        }
                                    )

                                for ad in active_defects:
                                    d_folder = DEFECTS_ASSETS / ad["folder"]
                                    d_files = []
                                    if d_folder.exists():
                                        d_imgs = list(d_folder.glob("*.jpg"))
                                        if d_imgs:
                                            d_files = [
                                                cast(
                                                    UploadFile,
                                                    MockUploadFile(
                                                        random.choice(d_imgs)
                                                    ),
                                                )
                                            ]

                                    await self.survey_defect_service.create_with_photos(
                                        SurveyDefectCreate(
                                            survey_id=survey.id,
                                            defect_type_id=ad["type_id"],
                                            description=ad["desc"],
                                            defect_status=random.choice(
                                                list(DefectStatusEnum)
                                            ),
                                        ),
                                        d_files,
                                    )

                    except Exception:
                        continue

                    y += step
                x += step

            logger.info(
                f"   - Участок '{sector.name}': посажено {trees_planted} деревьев."
            )


async def run():
    """Основная функция запуска сидера."""
    async with AsyncSessionLocal() as session:
        logger.info("--- СИДИНГ НАЧАТ ---")
        s = Seeder(session)
        await s.cleanup_db()
        await s.seed_defect_types()
        curators, vols = await s.seed_users()
        sectors = await s.seed_sectors_and_teams(curators, vols)
        await s.seed_trees_and_history(sectors)
        logger.info("--- СИДИНГ ЗАВЕРШЕН УСПЕШНО ---")


if __name__ == "__main__":
    asyncio.run(run())
