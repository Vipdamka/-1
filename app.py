"""
Модуль backend-части системы публикаций расписания занятий.
Реализован на FastAPI с использованием SQLAlchemy и SQLite.
Версия API: /api/v1/

Архитектура:
  - models: SQLAlchemy ORM-модели (Group, Teacher, Room, Subject)
  - schemas: Pydantic-схемы для валидации запросов/ответов
  - routes: Обработчики эндпоинтов, сгруппированные по сущностям
  - services: Бизнес-логика (проверка конфликтов, построение расписания)
"""

import os
import sys
from datetime import datetime, date
from typing import List, Optional, Dict
from contextlib import asynccontextmanager

# ---- Библиотеки ----
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import (
    create_engine, Column, Integer, String, ForeignKey
)
from sqlalchemy.orm import (
    declarative_base, sessionmaker, Session,
    relationship, joinedload
)
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict

# ============================================================
#  КОНФИГУРАЦИЯ ПРИЛОЖЕНИЯ
# ============================================================

# Путь к файлу базы данных SQLite
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'schedule.db')}"

# Создание движка SQLAlchemy для SQLite
# connect_args: отключаем проверку подключения для SQLite (оптимизация)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False  # Включить True для отладки SQL-запросов
)

# Базовый класс для ORM-моделей
Base = declarative_base()

# Фабрика сессий для работы с БД
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Инициализация FastAPI-приложения с lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Действия при запуске и остановке приложения.
    startup: создаём таблицы в БД и заполняем начальными данными.
    shutdown: (при необходимости) закрываем соединения.
    """
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield

app = FastAPI(
    title="Система публикаций расписания занятий",
    description="Дипломный проект. REST API для управления расписанием.",
    version="1.0.0",
    lifespan=lifespan
)

# Разрешаем CORS для возможности разработки фронтенда отдельно
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
#  ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================

def get_db() -> Session:
    """
    Генератор сессий БД для внедрения зависимостей FastAPI.
    Сессия автоматически закрывается после завершения запроса.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def normalize_time(time_str: str) -> str:
    """
    Приводит время к формату HH:MM (добавляет ведущий ноль при необходимости).
    """
    parts = time_str.strip().split(":")
    h = parts[0].zfill(2)
    m = parts[1].zfill(2) if len(parts) > 1 else "00"
    return f"{h}:{m}"


# ============================================================
#  ORM-МОДЕЛИ (SQLAlchemy)
# ============================================================

class Group(Base):
    """
    Модель учебной группы.
    """
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, comment="Название группы, например ИУ5-21Б")
    course = Column(Integer, nullable=False, comment="Номер курса")
    faculty = Column(String(100), nullable=False, comment="Факультет / институт")

    # Связь: у группы может быть много предметов в расписании
    subjects = relationship("Subject", back_populates="group", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Group(id={self.id}, name='{self.name}')>"


class Teacher(Base):
    """
    Модель преподавателя.
    """
    __tablename__ = "teachers"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(200), nullable=False, comment="ФИО преподавателя")
    email = Column(String(200), nullable=True, comment="Электронная почта")

    # Связь: у преподавателя может быть много предметов
    subjects = relationship("Subject", back_populates="teacher", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Teacher(id={self.id}, name='{self.full_name}')>"


class Room(Base):
    """
    Модель аудитории (учебной комнаты).
    """
    __tablename__ = "rooms"

    id = Column(Integer, primary_key=True, index=True)
    number = Column(String(20), nullable=False, comment="Номер аудитории, например 501")
    building = Column(String(100), nullable=False, comment="Название корпуса, например ГУК")

    # Связь: в аудитории могут проходить разные занятия
    subjects = relationship("Subject", back_populates="room", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Room(id={self.id}, number='{self.number}')>"


class Subject(Base):
    """
    Модель учебного предмета / занятия в расписании.

    Хранит информацию о конкретной паре: день недели, время,
    привязку к группе, преподавателю и аудитории.
    """
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, comment="Название дисциплины")

    # Внешние ключи
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=False)

    # Временные параметры
    day_of_week = Column(Integer, nullable=False, comment="День недели: 0=Пн ... 6=Вс")
    start_time = Column(String(5), nullable=False, comment="Время начала в формате HH:MM")
    end_time = Column(String(5), nullable=False, comment="Время окончания в формате HH:MM")
    week_type = Column(
        String(20), nullable=False, default="обе",
        comment="Тип недели: 'числитель', 'знаменатель', 'обе'"
    )

    # ORM-связи для автоматической загрузки связанных объектов
    teacher = relationship("Teacher", back_populates="subjects")
    group = relationship("Group", back_populates="subjects")
    room = relationship("Room", back_populates="subjects")

    def __repr__(self):
        return f"<Subject(id={self.id}, name='{self.name}')>"


# ============================================================
#  PYDANTIC-СХЕМЫ (Валидация запросов и ответов)
# ============================================================

# ------ Базовые схемы для чтения (ответы API) ------

class GroupRead(BaseModel):
    """Схема для чтения данных группы."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    course: int
    faculty: str


class TeacherRead(BaseModel):
    """Схема для чтения данных преподавателя."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: Optional[str] = None


class RoomRead(BaseModel):
    """Схема для чтения данных аудитории."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    number: str
    building: str


class SubjectRead(BaseModel):
    """Схема для чтения данных предмета (с вложенными объектами)."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    teacher_id: int
    group_id: int
    room_id: int
    day_of_week: int
    start_time: str
    end_time: str
    week_type: str


class SubjectDetail(SubjectRead):
    """
    Расширенная схема предмета с вложенными объектами преподавателя,
    группы и аудитории. Используется в расписании.
    """
    teacher: TeacherRead
    group: GroupRead
    room: RoomRead


# ------ Схемы для создания (POST) ------

class GroupCreate(BaseModel):
    """Схема для создания группы."""
    name: str = Field(..., min_length=1, max_length=100, description="Название группы")
    course: int = Field(..., ge=1, le=6, description="Номер курса (1-6)")
    faculty: str = Field(..., min_length=1, max_length=100, description="Факультет")


class TeacherCreate(BaseModel):
    """Схема для создания преподавателя."""
    full_name: str = Field(..., min_length=1, max_length=200, description="ФИО преподавателя")
    email: Optional[str] = Field(None, max_length=200, description="Электронная почта")


class RoomCreate(BaseModel):
    """Схема для создания аудитории."""
    number: str = Field(..., min_length=1, max_length=20, description="Номер аудитории")
    building: str = Field(..., min_length=1, max_length=100, description="Корпус")


class SubjectCreate(BaseModel):
    """Схема для создания предмета (занятия в расписании)."""
    name: str = Field(..., min_length=1, max_length=200, description="Название дисциплины")
    teacher_id: int = Field(..., gt=0, description="ID преподавателя")
    group_id: int = Field(..., gt=0, description="ID группы")
    room_id: int = Field(..., gt=0, description="ID аудитории")
    day_of_week: int = Field(..., ge=0, le=6, description="День недели (0=Пн, 6=Вс)")
    start_time: str = Field(..., pattern=r"^([01]\d|2[0-3]):([0-5]\d)$", description="Время начала HH:MM")
    end_time: str = Field(..., pattern=r"^([01]\d|2[0-3]):([0-5]\d)$", description="Время окончания HH:MM")
    week_type: str = Field(..., pattern=r"^(числитель|знаменатель|обе)$", description="Тип недели")

    @model_validator(mode="after")
    def validate_time_range(self):
        """
        Проверяет, что время окончания позже времени начала.
        """
        if self.end_time <= self.start_time:
            raise ValueError("Время окончания должно быть позже времени начала")
        return self


# ------ Схемы для обновления (PUT) ------

class GroupUpdate(GroupCreate):
    """Схема для обновления группы (поля те же, что при создании)."""
    pass


class TeacherUpdate(TeacherCreate):
    """Схема для обновления преподавателя."""
    pass


class RoomUpdate(RoomCreate):
    """Схема для обновления аудитории."""
    pass


class SubjectUpdate(SubjectCreate):
    """Схема для обновления предмета."""
    pass


# ------ Схемы ответов ------

class ScheduleDay(BaseModel):
    """Расписание на один день недели."""
    day_of_week: int
    day_name: str
    subjects: List[SubjectDetail]


class ScheduleResponse(BaseModel):
    """Ответ с полным расписанием на неделю."""
    schedule: Dict[str, List[SubjectDetail]]  # Ключ — день недели (строка)
    week_type: str


class DeleteResponse(BaseModel):
    """Ответ на успешное удаление."""
    ok: bool = True
    message: str


class MessageResponse(BaseModel):
    """Простой ответ с сообщением."""
    message: str


# ============================================================
#  БИЗНЕС-ЛОГИКА: ПРОВЕРКА КОНФЛИКТОВ РАСПИСАНИЯ
# ============================================================

def check_schedule_conflict(
    db: Session,
    room_id: int,
    day_of_week: int,
    start_time: str,
    end_time: str,
    week_type: str,
    exclude_subject_id: Optional[int] = None
) -> Optional[str]:
    """
    Проверяет, не накладывается ли новая пара на существующую.

    Критерии пересечения:
      1. Одна и та же аудитория (room_id)
      2. Один и тот же день недели (day_of_week)
      3. Временной интервал пересекается: (start1 < end2) AND (start2 < end1)
      4. Тип недели совпадает или хотя бы один из них — 'обе'

    Параметры:
        db: Сессия БД
        room_id: ID аудитории
        day_of_week: День недели
        start_time: Начало новой пары
        end_time: Конец новой пары
        week_type: Тип недели новой пары
        exclude_subject_id: ID предмета для исключения (при обновлении)

    Возвращает:
        Строку с описанием конфликта или None, если конфликта нет.
    """
    # Базовый запрос: ищем занятия в той же аудитории и день недели
    query = db.query(Subject).filter(
        Subject.room_id == room_id,
        Subject.day_of_week == day_of_week,
        Subject.start_time < end_time,   # Существующее началось до окончания нового
        Subject.end_time > start_time    # Существующее закончилось после начала нового
    )

    # Исключаем текущий предмет при обновлении
    if exclude_subject_id is not None:
        query = query.filter(Subject.id != exclude_subject_id)

    # Проверяем пересечение по типу недели:
    # - Если оба "обе" — пересечение
    # - Если один "обе", а другой "числитель"/"знаменатель" — пересечение
    # - Если совпадают "числитель"+"числитель" или "знаменатель"+"знаменатель" — пересечение
    # Иначе — нет пересечения
    existing_subjects = query.all()

    for subj in existing_subjects:
        if week_type == "обе" or subj.week_type == "обе" or week_type == subj.week_type:
            return (
                f"Конфликт расписания: аудитория {subj.room.number} ({subj.room.building}) "
                f"уже занята в этот день и время предметом '{subj.name}' "
                f"(группа {subj.group.name}, преподаватель {subj.teacher.full_name})."
            )

    return None


# ============================================================
#  БИЗНЕС-ЛОГИКА: ПОСТРОЕНИЕ РАСПИСАНИЯ
# ============================================================

# Названия дней недели для отображения
DAY_NAMES_RU = [
    "Понедельник", "Вторник", "Среда",
    "Четверг", "Пятница", "Суббота", "Воскресенье"
]


def build_schedule(
    db: Session,
    group_id: Optional[int] = None,
    teacher_id: Optional[int] = None,
    room_id: Optional[int] = None,
    week_type: Optional[str] = None
) -> Dict[str, List[SubjectDetail]]:
    """
    Формирует расписание на неделю с фильтрацией.

    Параметры:
        db: Сессия БД
        group_id: Фильтр по группе
        teacher_id: Фильтр по преподавателю
        room_id: Фильтр по аудитории
        week_type: Фильтр по типу недели

    Возвращает:
        Словарь {день_недели: [список предметов]}
    """
    # Базовый запрос с жадной загрузкой связанных объектов
    query = db.query(Subject).options(
        joinedload(Subject.teacher),
        joinedload(Subject.group),
        joinedload(Subject.room)
    )

    # Применяем фильтры
    if group_id is not None:
        query = query.filter(Subject.group_id == group_id)
    if teacher_id is not None:
        query = query.filter(Subject.teacher_id == teacher_id)
    if room_id is not None:
        query = query.filter(Subject.room_id == room_id)

    subjects = query.order_by(Subject.day_of_week, Subject.start_time).all()

    # Фильтруем по типу недели на Python (так как и "обе" должны включаться)
    if week_type and week_type in ("числитель", "знаменатель"):
        filtered = []
        for s in subjects:
            if s.week_type == week_type or s.week_type == "обе":
                filtered.append(s)
        subjects = filtered

    # Группируем по дням недели
    schedule: Dict[str, List[SubjectDetail]] = {}
    for s in subjects:
        day_key = str(s.day_of_week)
        if day_key not in schedule:
            schedule[day_key] = []
        schedule[day_key].append(SubjectDetail(
            id=s.id,
            name=s.name,
            teacher_id=s.teacher_id,
            group_id=s.group_id,
            room_id=s.room_id,
            day_of_week=s.day_of_week,
            start_time=s.start_time,
            end_time=s.end_time,
            week_type=s.week_type,
            teacher=TeacherRead(
                id=s.teacher.id,
                full_name=s.teacher.full_name,
                email=s.teacher.email
            ),
            group=GroupRead(
                id=s.group.id,
                name=s.group.name,
                course=s.group.course,
                faculty=s.group.faculty
            ),
            room=RoomRead(
                id=s.room.id,
                number=s.room.number,
                building=s.room.building
            )
        ))

    return schedule


# ============================================================
#  ИНИЦИАЛИЗАЦИЯ БАЗЫ ДАННЫХ И СИДЫ
# ============================================================

def seed_database(db: Session):
    """
    Заполняет базу данных начальными данными (сидами).

    Создаёт:
      - 2 учебные группы
      - 5 преподавателей
      - 4 аудитории
      - 10 учебных предметов (пар) на неделю
    """
    # Проверяем, есть ли уже данные в БД
    existing_groups = db.query(Group).count()
    if existing_groups > 0:
        return  # Данные уже есть, ничего не делаем

    # --- Группы ---
    groups = [
        Group(name="ИУ5-21Б", course=3, faculty="Институт кибернетики и информатики"),
        Group(name="ИУ5-22Б", course=3, faculty="Институт кибернетики и информатики"),
    ]
    db.add_all(groups)
    db.flush()  # Получаем ID созданных групп

    # --- Преподаватели ---
    teachers = [
        Teacher(full_name="Иванов Иван Иванович", email="ivanov@bmstu.ru"),
        Teacher(full_name="Петрова Анна Сергеевна", email="petrova@bmstu.ru"),
        Teacher(full_name="Сидоров Павел Алексеевич", email="sidorov@bmstu.ru"),
        Teacher(full_name="Козлова Елена Дмитриевна", email="kozlova@bmstu.ru"),
        Teacher(full_name="Николаев Дмитрий Викторович", email="nikolaev@bmstu.ru"),
    ]
    db.add_all(teachers)
    db.flush()

    # --- Аудитории ---
    rooms = [
        Room(number="501", building="Главный учебный корпус"),
        Room(number="314", building="Главный учебный корпус"),
        Room(number="212", building="Учебно-лабораторный корпус"),
        Room(number="107", building="Учебно-лабораторный корпус"),
    ]
    db.add_all(rooms)
    db.flush()

    # --- Предметы (занятия) ---
    # Для демонстрации создаём 10 пар, распределённых по неделе
    subjects_data = [
        # Понедельник
        Subject(name="Математический анализ", teacher_id=teachers[0].id,
                group_id=groups[0].id, room_id=rooms[0].id,
                day_of_week=0, start_time="09:00", end_time="10:30", week_type="числитель"),
        Subject(name="Математический анализ", teacher_id=teachers[0].id,
                group_id=groups[1].id, room_id=rooms[1].id,
                day_of_week=0, start_time="09:00", end_time="10:30", week_type="знаменатель"),
        Subject(name="Физика", teacher_id=teachers[1].id,
                group_id=groups[0].id, room_id=rooms[0].id,
                day_of_week=0, start_time="10:45", end_time="12:15", week_type="обе"),

        # Вторник
        Subject(name="Программирование", teacher_id=teachers[2].id,
                group_id=groups[0].id, room_id=rooms[2].id,
                day_of_week=1, start_time="09:00", end_time="10:30", week_type="числитель"),
        Subject(name="Программирование", teacher_id=teachers[2].id,
                group_id=groups[1].id, room_id=rooms[2].id,
                day_of_week=1, start_time="10:45", end_time="12:15", week_type="знаменатель"),

        # Среда
        Subject(name="Базы данных", teacher_id=teachers[3].id,
                group_id=groups[0].id, room_id=rooms[1].id,
                day_of_week=2, start_time="09:00", end_time="10:30", week_type="числитель"),
        Subject(name="Базы данных", teacher_id=teachers[3].id,
                group_id=groups[1].id, room_id=rooms[1].id,
                day_of_week=2, start_time="10:45", end_time="12:15", week_type="знаменатель"),

        # Четверг
        Subject(name="Английский язык", teacher_id=teachers[4].id,
                group_id=groups[0].id, room_id=rooms[3].id,
                day_of_week=3, start_time="09:00", end_time="10:30", week_type="обе"),
        Subject(name="Физика", teacher_id=teachers[1].id,
                group_id=groups[1].id, room_id=rooms[0].id,
                day_of_week=3, start_time="10:45", end_time="12:15", week_type="числитель"),

        # Пятница
        Subject(name="Web-технологии", teacher_id=teachers[3].id,
                group_id=groups[0].id, room_id=rooms[2].id,
                day_of_week=4, start_time="09:00", end_time="10:30", week_type="числитель"),
    ]
    db.add_all(subjects_data)
    db.commit()


# ============================================================
#  CRUD-ЭНДПОИНТЫ: ГРУППЫ (/api/v1/groups)
# ============================================================

@app.get("/api/v1/groups", response_model=List[GroupRead], tags=["Группы"])
def list_groups(db: Session = Depends(get_db)):
    """Возвращает список всех учебных групп."""
    return db.query(Group).order_by(Group.name).all()


@app.get("/api/v1/groups/{group_id}", response_model=GroupRead, tags=["Группы"])
def get_group(group_id: int, db: Session = Depends(get_db)):
    """Возвращает информацию о группе по её ID."""
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")
    return group


@app.post("/api/v1/groups", response_model=GroupRead, status_code=201, tags=["Группы"])
def create_group(data: GroupCreate, db: Session = Depends(get_db)):
    """Создаёт новую учебную группу."""
    # Проверяем уникальность названия
    existing = db.query(Group).filter(Group.name == data.name).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Группа с названием '{data.name}' уже существует"
        )
    group = Group(**data.model_dump())
    db.add(group)
    db.commit()
    db.refresh(group)
    return group


@app.put("/api/v1/groups/{group_id}", response_model=GroupRead, tags=["Группы"])
def update_group(group_id: int, data: GroupUpdate, db: Session = Depends(get_db)):
    """Обновляет данные учебной группы."""
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")
    # Проверяем уникальность названия (исключая текущую группу)
    existing = db.query(Group).filter(
        Group.name == data.name, Group.id != group_id
    ).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Группа с названием '{data.name}' уже существует"
        )
    for key, value in data.model_dump().items():
        setattr(group, key, value)
    db.commit()
    db.refresh(group)
    return group


@app.delete("/api/v1/groups/{group_id}", response_model=DeleteResponse, tags=["Группы"])
def delete_group(group_id: int, db: Session = Depends(get_db)):
    """Удаляет учебную группу и все связанные с ней предметы."""
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")
    db.delete(group)
    db.commit()
    return DeleteResponse(message=f"Группа '{group.name}' удалена")


# ============================================================
#  CRUD-ЭНДПОИНТЫ: ПРЕПОДАВАТЕЛИ (/api/v1/teachers)
# ============================================================

@app.get("/api/v1/teachers", response_model=List[TeacherRead], tags=["Преподаватели"])
def list_teachers(db: Session = Depends(get_db)):
    """Возвращает список всех преподавателей."""
    return db.query(Teacher).order_by(Teacher.full_name).all()


@app.get("/api/v1/teachers/{teacher_id}", response_model=TeacherRead, tags=["Преподаватели"])
def get_teacher(teacher_id: int, db: Session = Depends(get_db)):
    """Возвращает информацию о преподавателе по его ID."""
    teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Преподаватель не найден")
    return teacher


@app.post("/api/v1/teachers", response_model=TeacherRead, status_code=201, tags=["Преподаватели"])
def create_teacher(data: TeacherCreate, db: Session = Depends(get_db)):
    """Создаёт нового преподавателя."""
    teacher = Teacher(**data.model_dump())
    db.add(teacher)
    db.commit()
    db.refresh(teacher)
    return teacher


@app.put("/api/v1/teachers/{teacher_id}", response_model=TeacherRead, tags=["Преподаватели"])
def update_teacher(teacher_id: int, data: TeacherUpdate, db: Session = Depends(get_db)):
    """Обновляет данные преподавателя."""
    teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Преподаватель не найден")
    for key, value in data.model_dump().items():
        setattr(teacher, key, value)
    db.commit()
    db.refresh(teacher)
    return teacher


@app.delete("/api/v1/teachers/{teacher_id}", response_model=DeleteResponse, tags=["Преподаватели"])
def delete_teacher(teacher_id: int, db: Session = Depends(get_db)):
    """Удаляет преподавателя и все связанные с ним предметы."""
    teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Преподаватель не найден")
    db.delete(teacher)
    db.commit()
    return DeleteResponse(message=f"Преподаватель '{teacher.full_name}' удалён")


# ============================================================
#  CRUD-ЭНДПОИНТЫ: АУДИТОРИИ (/api/v1/rooms)
# ============================================================

@app.get("/api/v1/rooms", response_model=List[RoomRead], tags=["Аудитории"])
def list_rooms(db: Session = Depends(get_db)):
    """Возвращает список всех аудиторий."""
    return db.query(Room).order_by(Room.building, Room.number).all()


@app.get("/api/v1/rooms/{room_id}", response_model=RoomRead, tags=["Аудитории"])
def get_room(room_id: int, db: Session = Depends(get_db)):
    """Возвращает информацию об аудитории по её ID."""
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Аудитория не найдена")
    return room


@app.post("/api/v1/rooms", response_model=RoomRead, status_code=201, tags=["Аудитории"])
def create_room(data: RoomCreate, db: Session = Depends(get_db)):
    """Создаёт новую аудиторию."""
    room = Room(**data.model_dump())
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


@app.put("/api/v1/rooms/{room_id}", response_model=RoomRead, tags=["Аудитории"])
def update_room(room_id: int, data: RoomUpdate, db: Session = Depends(get_db)):
    """Обновляет данные аудитории."""
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Аудитория не найдена")
    for key, value in data.model_dump().items():
        setattr(room, key, value)
    db.commit()
    db.refresh(room)
    return room


@app.delete("/api/v1/rooms/{room_id}", response_model=DeleteResponse, tags=["Аудитории"])
def delete_room(room_id: int, db: Session = Depends(get_db)):
    """Удаляет аудиторию и все связанные с ней предметы."""
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Аудитория не найдена")
    db.delete(room)
    db.commit()
    return DeleteResponse(message=f"Аудитория '{room.number}' ({room.building}) удалена")


# ============================================================
#  CRUD-ЭНДПОИНТЫ: ПРЕДМЕТЫ (ЗАНЯТИЯ) (/api/v1/subjects)
# ============================================================

@app.get("/api/v1/subjects", response_model=List[SubjectDetail], tags=["Предметы"])
def list_subjects(db: Session = Depends(get_db)):
    """Возвращает список всех предметов с вложенными данными."""
    subjects = db.query(Subject).options(
        joinedload(Subject.teacher),
        joinedload(Subject.group),
        joinedload(Subject.room)
    ).order_by(Subject.day_of_week, Subject.start_time).all()

    return [
        SubjectDetail(
            id=s.id,
            name=s.name,
            teacher_id=s.teacher_id,
            group_id=s.group_id,
            room_id=s.room_id,
            day_of_week=s.day_of_week,
            start_time=s.start_time,
            end_time=s.end_time,
            week_type=s.week_type,
            teacher=TeacherRead(id=s.teacher.id, full_name=s.teacher.full_name, email=s.teacher.email),
            group=GroupRead(id=s.group.id, name=s.group.name, course=s.group.course, faculty=s.group.faculty),
            room=RoomRead(id=s.room.id, number=s.room.number, building=s.room.building)
        )
        for s in subjects
    ]


@app.get("/api/v1/subjects/{subject_id}", response_model=SubjectDetail, tags=["Предметы"])
def get_subject(subject_id: int, db: Session = Depends(get_db)):
    """Возвращает информацию о предмете по его ID."""
    subject = db.query(Subject).options(
        joinedload(Subject.teacher),
        joinedload(Subject.group),
        joinedload(Subject.room)
    ).filter(Subject.id == subject_id).first()

    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")

    return SubjectDetail(
        id=subject.id,
        name=subject.name,
        teacher_id=subject.teacher_id,
        group_id=subject.group_id,
        room_id=subject.room_id,
        day_of_week=subject.day_of_week,
        start_time=subject.start_time,
        end_time=subject.end_time,
        week_type=subject.week_type,
        teacher=TeacherRead(id=subject.teacher.id, full_name=subject.teacher.full_name, email=subject.teacher.email),
        group=GroupRead(id=subject.group.id, name=subject.group.name, course=subject.group.course, faculty=subject.group.faculty),
        room=RoomRead(id=subject.room.id, number=subject.room.number, building=subject.room.building)
    )


@app.post("/api/v1/subjects", response_model=SubjectDetail, status_code=201, tags=["Предметы"])
def create_subject(data: SubjectCreate, db: Session = Depends(get_db)):
    """Создаёт новый предмет (занятие) с проверкой конфликтов."""
    # Проверяем существование связанных сущностей
    teacher = db.query(Teacher).filter(Teacher.id == data.teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Преподаватель не найден")

    group = db.query(Group).filter(Group.id == data.group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")

    room = db.query(Room).filter(Room.id == data.room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Аудитория не найдена")

    # Проверка на временной конфликт (наложение пар) — ключевая функция
    conflict_msg = check_schedule_conflict(
        db=db,
        room_id=data.room_id,
        day_of_week=data.day_of_week,
        start_time=data.start_time,
        end_time=data.end_time,
        week_type=data.week_type
    )
    if conflict_msg:
        raise HTTPException(status_code=400, detail=conflict_msg)

    # Создаём запись
    subject = Subject(**data.model_dump())
    db.add(subject)
    db.commit()
    db.refresh(subject)

    # Загружаем связанные данные для ответа
    db.refresh(subject, attribute_names=["teacher", "group", "room"])
    return SubjectDetail(
        id=subject.id,
        name=subject.name,
        teacher_id=subject.teacher_id,
        group_id=subject.group_id,
        room_id=subject.room_id,
        day_of_week=subject.day_of_week,
        start_time=subject.start_time,
        end_time=subject.end_time,
        week_type=subject.week_type,
        teacher=TeacherRead(id=subject.teacher.id, full_name=subject.teacher.full_name, email=subject.teacher.email),
        group=GroupRead(id=subject.group.id, name=subject.group.name, course=subject.group.course, faculty=subject.group.faculty),
        room=RoomRead(id=subject.room.id, number=subject.room.number, building=subject.room.building)
    )


@app.put("/api/v1/subjects/{subject_id}", response_model=SubjectDetail, tags=["Предметы"])
def update_subject(subject_id: int, data: SubjectUpdate, db: Session = Depends(get_db)):
    """Обновляет предмет с повторной проверкой конфликтов."""
    subject = db.query(Subject).options(
        joinedload(Subject.teacher),
        joinedload(Subject.group),
        joinedload(Subject.room)
    ).filter(Subject.id == subject_id).first()

    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")

    # Проверяем существование связанных сущностей
    if not db.query(Teacher).filter(Teacher.id == data.teacher_id).first():
        raise HTTPException(status_code=404, detail="Преподаватель не найден")
    if not db.query(Group).filter(Group.id == data.group_id).first():
        raise HTTPException(status_code=404, detail="Группа не найдена")
    if not db.query(Room).filter(Room.id == data.room_id).first():
        raise HTTPException(status_code=404, detail="Аудитория не найдена")

    # Проверка на конфликт (исключая текущий предмет)
    conflict_msg = check_schedule_conflict(
        db=db,
        room_id=data.room_id,
        day_of_week=data.day_of_week,
        start_time=data.start_time,
        end_time=data.end_time,
        week_type=data.week_type,
        exclude_subject_id=subject_id
    )
    if conflict_msg:
        raise HTTPException(status_code=400, detail=conflict_msg)

    # Обновляем поля
    for key, value in data.model_dump().items():
        setattr(subject, key, value)
    db.commit()
    db.refresh(subject)

    return SubjectDetail(
        id=subject.id,
        name=subject.name,
        teacher_id=subject.teacher_id,
        group_id=subject.group_id,
        room_id=subject.room_id,
        day_of_week=subject.day_of_week,
        start_time=subject.start_time,
        end_time=subject.end_time,
        week_type=subject.week_type,
        teacher=TeacherRead(id=subject.teacher.id, full_name=subject.teacher.full_name, email=subject.teacher.email),
        group=GroupRead(id=subject.group.id, name=subject.group.name, course=subject.group.course, faculty=subject.group.faculty),
        room=RoomRead(id=subject.room.id, number=subject.room.number, building=subject.room.building)
    )


@app.delete("/api/v1/subjects/{subject_id}", response_model=DeleteResponse, tags=["Предметы"])
def delete_subject(subject_id: int, db: Session = Depends(get_db)):
    """Удаляет предмет из расписания."""
    subject = db.query(Subject).filter(Subject.id == subject_id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")
    db.delete(subject)
    db.commit()
    return DeleteResponse(message=f"Предмет '{subject.name}' удалён из расписания")


# ============================================================
#  ГЛАВНЫЙ ЭНДПОИНТ: ПОЛУЧЕНИЕ РАСПИСАНИЯ (/api/v1/schedule)
# ============================================================

@app.get("/api/v1/schedule", response_model=ScheduleResponse, tags=["Расписание"])
def get_schedule(
    group_id: Optional[int] = Query(None, description="ID группы для фильтрации"),
    teacher_id: Optional[int] = Query(None, description="ID преподавателя для фильтрации"),
    room_id: Optional[int] = Query(None, description="ID аудитории для фильтрации"),
    week_type: Optional[str] = Query(None, description="Тип недели: 'числитель', 'знаменатель'"),
    db: Session = Depends(get_db)
):
    """
    Главный эндпоинт для получения расписания на неделю.

    Параметры фильтрации (все опциональны):
      - group_id: показать расписание для конкретной группы
      - teacher_id: показать расписание для конкретного преподавателя
      - room_id: показать расписание для конкретной аудитории
      - week_type: показать только 'числитель' или 'знаменатель'

    Возвращает расписание, сгруппированное по дням недели,
    с вложенными объектами (группа, преподаватель, аудитория).
    """
    # Проверяем существование фильтров
    if group_id is not None:
        group = db.query(Group).filter(Group.id == group_id).first()
        if not group:
            raise HTTPException(status_code=404, detail="Группа не найдена")

    if teacher_id is not None:
        teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
        if not teacher:
            raise HTTPException(status_code=404, detail="Преподаватель не найден")

    if room_id is not None:
        room = db.query(Room).filter(Room.id == room_id).first()
        if not room:
            raise HTTPException(status_code=404, detail="Аудитория не найдена")

    schedule = build_schedule(
        db=db,
        group_id=group_id,
        teacher_id=teacher_id,
        room_id=room_id,
        week_type=week_type
    )

    return ScheduleResponse(schedule=schedule, week_type=week_type or "обе")


# ============================================================
#  СТАТИЧЕСКИЕ ФАЙЛЫ (ФРОНТЕНД)
# ============================================================

# Монтируем статическую директорию для раздачи HTML, CSS, JS
static_dir = os.path.join(BASE_DIR, "static")
if os.path.isdir(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    print(f"[OK] Статические файлы загружены из: {static_dir}")
else:
    print(f"[WARN] Директория static не найдена: {static_dir}")


# ============================================================
#  ТОЧКА ВХОДА
# ============================================================

if __name__ == "__main__":
    """
    Запуск приложения.
    Использование: python app.py
    По умолчанию сервер запускается на http://localhost:8000
    """
    import uvicorn
    print("=" * 60)
    print("  Система публикаций расписания занятий")
    print("  Сервер запущен: http://localhost:8000")
    print("  API документация: http://localhost:8000/docs")
    print("=" * 60)
    uvicorn.run(app, host="127.0.0.1", port=8000)
