"""
Генератор технического описания проекта в формате DOCX.
"""

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
import os

doc = Document()

# ============================================================
# Стили по умолчанию
# ============================================================
style = doc.styles['Normal']
font = style.font
font.name = 'Times New Roman'
font.size = Pt(14)
style.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')

for level in range(1, 4):
    hs = doc.styles[f'Heading {level}']
    hs.font.name = 'Times New Roman'
    hs.font.color.rgb = RGBColor(0, 51, 102)
    hs.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')

# ============================================================
# Титульная страница
# ============================================================
for _ in range(6):
    doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ')
run.font.size = Pt(14)
run.bold = True

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Техническое описание дипломного проекта')
run.font.size = Pt(16)
run.bold = True

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Система публикаций расписания занятий')
run.font.size = Pt(18)
run.bold = True

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Schedule Management System')
run.font.size = Pt(14)
run.italic = True

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('REST API + SPA Frontend с Material Design 3')
run.font.size = Pt(14)

for _ in range(6):
    doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Москва, 2025')
run.font.size = Pt(14)

doc.add_page_break()

# ============================================================
# Содержание
# ============================================================
doc.add_heading('Содержание', level=1)
toc_items = [
    '1. Общие сведения о проекте',
    '2. Архитектура системы',
    '3. Структура проекта',
    '4. Backend (серверная часть)',
    '  4.1. Стек технологий',
    '  4.2. Модели данных (SQLAlchemy ORM)',
    '  4.3. Pydantic-схемы',
    '  4.4. REST API эндпоинты',
    '  4.5. Бизнес-логика: проверка конфликтов',
    '  4.6. Инициализация и сиды',
    '5. Frontend (клиентская часть)',
    '  5.1. Стек технологий',
    '  5.2. SPA-архитектура',
    '  5.3. Состояние приложения',
    '  5.4. API-слой',
    '  5.5. Рендеринг расписания',
    '  5.6. Панель администратора',
    '  5.7. CRUD-операции',
    '6. Material Design 3',
    '  6.1. Дизайн-токены',
    '  6.2. CSS-компоненты',
    '  6.3. JS-модуль MaterialYou',
    '  6.4. Иконки Material Symbols',
    '  6.5. Светлая и тёмная тема',
    '7. Адаптивность и кроссбраузерность',
    '8. Инструкция по запуску',
    '9. Заключение',
]
for item in toc_items:
    doc.add_paragraph(item, style='List Number' if item[0].isdigit() else 'List Bullet')

doc.add_page_break()

# ============================================================
# 1. Общие сведения
# ============================================================
doc.add_heading('1. Общие сведения о проекте', level=1)

doc.add_paragraph(
    'Настоящий документ содержит техническое описание дипломного проекта '
    '"Система публикаций расписания занятий" (Schedule Management System). '
    'Система предназначена для создания, хранения, просмотра и управления '
    'расписанием учебных занятий в высших учебных заведениях.'
)

doc.add_heading('Назначение системы', level=2)
doc.add_paragraph(
    'Основная цель системы — предоставить удобный веб-интерфейс для студентов '
    'и преподавателей учебного заведения для просмотра расписания занятий, '
    'а также администраторам для управления справочными данными (группы, '
    'преподаватели, аудитории, предметы) и составления расписания.'
)

doc.add_heading('Функциональные возможности', level=2)
features = [
    'Просмотр расписания занятий на неделю с группировкой по дням',
    'Фильтрация расписания по группе, преподавателю, аудитории и типу недели',
    'Подсветка текущего дня и текущей пары в реальном времени',
    'Полноценное CRUD-управление справочными данными (группы, преподаватели, аудитории)',
    'CRUD-управление предметами (занятиями) в расписании',
    'Автоматическая проверка конфликтов при назначении аудитории',
    'Два режима отображения: полная таблица и карточки',
    'Светлая и тёмная тема с сохранением выбора',
    'Адаптивный интерфейс для десктопа, планшета и мобильных устройств',
    'Интерфейс на русском языке, соответствует стандартам Material Design 3',
]
for f in features:
    doc.add_paragraph(f, style='List Bullet')

doc.add_page_break()

# ============================================================
# 2. Архитектура
# ============================================================
doc.add_heading('2. Архитектура системы', level=1)

doc.add_paragraph(
    'Система построена по архитектуре "клиент-сервер" с REST API. '
    'Backend реализован на Python FastAPI с использованием SQLAlchemy ORM '
    'и СУБД SQLite. Frontend представляет собой одностраничное приложение (SPA) '
    'на чистом JavaScript, HTML5 и CSS3, без использования сторонних фреймворков '
    'или библиотек (React, Vue, Angular).'
)

doc.add_heading('Диаграмма архитектуры', level=2)
doc.add_paragraph(
    'Клиент (браузер) ---HTTP/JSON---> FastAPI Server (Python)\n'
    '                                    |\n'
    '                                    v\n'
    '                              SQLAlchemy ORM\n'
    '                                    |\n'
    '                                    v\n'
    '                              SQLite (schedule.db)\n'
    '\n'
    'Сервер раздаёт статические файлы HTML/CSS/JS через корневой эндпоинт.\n'
    'Все AJAX-запросы выполняются через Fetch API к /api/v1/* эндпоинтам.'
)

doc.add_heading('Ключевые компоненты', level=2)
components = [
    ('Backend-сервер (app.py)', 'FastAPI-приложение, обрабатывающее HTTP-запросы. Включает модели данных, Pydantic-схемы, CRUD-эндпоинты, бизнес-логику проверки конфликтов, инициализацию БД.'),
    ('База данных (SQLite)', 'schedule.db — файловая реляционная БД. Содержит 4 таблицы: groups, teachers, rooms, subjects.'),
    ('SPA Frontend', 'Набор статических файлов (index.html, style.css, script.js), реализующих одностраничное приложение с динамической загрузкой данных.'),
    ('Material Design 3', 'Набор CSS-файлов с дизайн-токенами и компонентами (material3-tokens.css, material3-components.css), а также JS-модуль MaterialYou (material3.js).'),
]
for title, desc in components:
    p = doc.add_paragraph()
    run = p.add_run(title + ': ')
    run.bold = True
    p.add_run(desc)

doc.add_page_break()

# ============================================================
# 3. Структура проекта
# ============================================================
doc.add_heading('3. Структура проекта', level=1)

doc.add_paragraph(
    'Проект состоит из 1 Python-файла (backend), 1 файла зависимостей, '
    '1 SQLite-файла БД (создаётся автоматически) и 8 файлов в директории static/:'
)

# Таблица структуры
table = doc.add_table(rows=11, cols=3)
table.style = 'Light Grid Accent 1'

headers = ['Файл', 'Размер (строк)', 'Назначение']
for i, h in enumerate(headers):
    cell = table.rows[0].cells[i]
    cell.text = h
    for p in cell.paragraphs:
        for r in p.runs:
            r.bold = True

files = [
    ('app.py', '1037', 'Backend: FastAPI + SQLAlchemy модели + Pydantic + CRUD'),
    ('requirements.txt', '7', 'Зависимости Python (fastapi, uvicorn, sqlalchemy, pydantic)'),
    ('schedule.db', '—', 'SQLite БД (создаётся автоматически при запуске)'),
    ('static/index.html', '398', 'Главная страница SPA'),
    ('static/style.css', '616', 'Кастомные стили приложения (поверх M3)'),
    ('static/script.js', '949', 'Клиентская логика: API, рендер, CRUD, фильтры'),
    ('static/material3-tokens.css', '333', 'Дизайн-токены M3 (цвета, типографика, тени)'),
    ('static/material3-components.css', '1229', '16 CSS-компонентов Material Design 3'),
    ('static/material3.js', '546', 'JS-модуль MaterialYou (ripple, диалоги, тема)'),
    ('static/material3-demo.html', '581', 'Демо-страница всех M3-компонентов'),
]
for row_idx, (name, lines, desc) in enumerate(files, 1):
    table.rows[row_idx].cells[0].text = name
    table.rows[row_idx].cells[1].text = lines
    table.rows[row_idx].cells[2].text = desc

# Set column widths
for row in table.rows:
    row.cells[0].width = Cm(5)
    row.cells[1].width = Cm(2.5)
    row.cells[2].width = Cm(10)

doc.add_paragraph()

doc.add_page_break()

# ============================================================
# 4. Backend
# ============================================================
doc.add_heading('4. Backend (серверная часть)', level=1)

doc.add_heading('4.1. Стек технологий', level=2)
tech = [
    ('Язык программирования', 'Python 3.11+'),
    ('Веб-фреймворк', 'FastAPI 0.104.1'),
    ('ASGI-сервер', 'Uvicorn 0.24.0 (с поддержкой стандартных возможностей)'),
    ('ORM', 'SQLAlchemy 2.0.23'),
    ('Валидация', 'Pydantic v2 (2.5.2)'),
    ('СУБД', 'SQLite (встроенная, файловая)'),
]
for label, val in tech:
    p = doc.add_paragraph()
    run = p.add_run(f'{label}: ')
    run.bold = True
    p.add_run(val)

doc.add_heading('4.2. Модели данных (SQLAlchemy ORM)', level=2)

doc.add_paragraph(
    'В системе определены 4 ORM-модели, соответствующие таблицам базы данных:'
)

models_desc = [
    ('Group (Группа)', 'Хранит информацию об учебной группе: название (уникальное), курс, факультет. Связана с Subject отношением one-to-many.'),
    ('Teacher (Преподаватель)', 'Хранит ФИО и email преподавателя. Связана с Subject отношением one-to-many.'),
    ('Room (Аудитория)', 'Хранит номер аудитории и название корпуса. Связана с Subject отношением one-to-many.'),
    ('Subject (Предмет/Занятие)', 'Центральная модель расписания. Содержит название дисциплины, внешние ключи на Teacher, Group, Room, а также day_of_week (0-6), start_time, end_time, week_type (числитель/знаменатель/обе).'),
]

for name, desc in models_desc:
    p = doc.add_paragraph()
    run = p.add_run(name + ': ')
    run.bold = True
    p.add_run(desc)

doc.add_heading('Схема базы данных', level=2)
doc.add_paragraph(
    'Таблицы БД:\n'
    '  groups (id INTEGER PK, name TEXT UNIQUE, course INTEGER, faculty TEXT)\n'
    '  teachers (id INTEGER PK, full_name TEXT, email TEXT)\n'
    '  rooms (id INTEGER PK, number TEXT, building TEXT)\n'
    '  subjects (id INTEGER PK, name TEXT, teacher_id FK, group_id FK, room_id FK,\n'
    '            day_of_week INTEGER, start_time TEXT, end_time TEXT, week_type TEXT)\n'
    '\n'
    'Все внешние ключи имеют каскадное удаление (CASCADE).'
)

doc.add_heading('4.3. Pydantic-схемы', level=2)
doc.add_paragraph(
    'Используются Pydantic v2 схемы с ConfigDict(from_attributes=True) для '
    'автоматического преобразования ORM-объектов в JSON. Основные схемы:'
)

schemas = [
    'GroupRead, TeacherRead, RoomRead — базовые схемы для чтения с полями из моделей',
    'SubjectRead — схема предмета, включающая внешние ключи',
    'SubjectDetail — расширенная схема с вложенными TeacherRead, GroupRead, RoomRead',
    'GroupCreate, TeacherCreate, RoomCreate, SubjectCreate — схемы для создания с валидацией полей',
    'SubjectCreate включает @model_validator для проверки, что end_time > start_time',
    'ScheduleResponse — схема ответа с расписанием (словарь {день: [SubjectDetail]})',
    'DeleteResponse — стандартный ответ на удаление',
]
for s in schemas:
    doc.add_paragraph(s, style='List Bullet')

doc.add_heading('4.4. REST API эндпоинты', level=2)

# API endpoints table
api_table = doc.add_table(rows=18, cols=3)
api_table.style = 'Light Grid Accent 1'

api_headers = ['Метод', 'Эндпоинт', 'Описание']
for i, h in enumerate(api_headers):
    cell = api_table.rows[0].cells[i]
    cell.text = h
    for p in cell.paragraphs:
        for r in p.runs:
            r.bold = True

api_rows = [
    ('GET', '/api/v1/groups', 'Список всех групп'),
    ('GET', '/api/v1/groups/{id}', 'Детальная информация о группе'),
    ('POST', '/api/v1/groups', 'Создание новой группы'),
    ('PUT', '/api/v1/groups/{id}', 'Обновление группы'),
    ('DELETE', '/api/v1/groups/{id}', 'Удаление группы'),
    ('GET', '/api/v1/teachers', 'Список всех преподавателей'),
    ('GET', '/api/v1/teachers/{id}', 'Детальная информация о преподавателе'),
    ('POST', '/api/v1/teachers', 'Создание преподавателя'),
    ('PUT', '/api/v1/teachers/{id}', 'Обновление преподавателя'),
    ('DELETE', '/api/v1/teachers/{id}', 'Удаление преподавателя'),
    ('GET', '/api/v1/rooms', 'Список всех аудиторий'),
    ('GET', '/api/v1/rooms/{id}', 'Детальная информация об аудитории'),
    ('POST', '/api/v1/rooms', 'Создание аудитории'),
    ('PUT', '/api/v1/rooms/{id}', 'Обновление аудитории'),
    ('DELETE', '/api/v1/rooms/{id}', 'Удаление аудитории'),
    ('GET', '/api/v1/subjects', 'Список всех предметов с вложенными данными'),
    ('POST', '/api/v1/subjects', 'Создание предмета (с проверкой конфликтов)'),
]
for row_idx, (method, endpoint, desc) in enumerate(api_rows, 1):
    api_table.rows[row_idx].cells[0].text = method
    api_table.rows[row_idx].cells[1].text = endpoint
    api_table.rows[row_idx].cells[2].text = desc

doc.add_paragraph()

# Add more endpoints
add_table = doc.add_table(rows=5, cols=3)
add_table.style = 'Light Grid Accent 1'
add_headers = ['Метод', 'Эндпоинт', 'Описание']
for i, h in enumerate(add_headers):
    cell = add_table.rows[0].cells[i]
    cell.text = h
    for p in cell.paragraphs:
        for r in p.runs:
            r.bold = True

add_rows = [
    ('PUT', '/api/v1/subjects/{id}', 'Обновление предмета (с проверкой конфликтов)'),
    ('DELETE', '/api/v1/subjects/{id}', 'Удаление предмета из расписания'),
    ('GET', '/api/v1/subjects/{id}', 'Детальная информация о предмете'),
    ('GET', '/api/v1/schedule', 'Главный эндпоинт расписания (с фильтрацией)'),
]
for row_idx, (method, endpoint, desc) in enumerate(add_rows, 1):
    add_table.rows[row_idx].cells[0].text = method
    add_table.rows[row_idx].cells[1].text = endpoint
    add_table.rows[row_idx].cells[2].text = desc

doc.add_paragraph()

p = doc.add_paragraph()
run = p.add_run('Параметры эндпоинта /api/v1/schedule:')
run.bold = True

params = [
    'group_id (опционально) — ID группы для фильтрации',
    'teacher_id (опционально) — ID преподавателя для фильтрации',
    'room_id (опционально) — ID аудитории для фильтрации',
    'week_type (опционально) — "числитель" или "знаменатель"',
]
for param in params:
    doc.add_paragraph(param, style='List Bullet')

doc.add_paragraph(
    'Ответ: {"schedule": {"0": [SubjectDetail...], "1": [...]}, "week_type": "обе"}'
)

doc.add_heading('4.5. Бизнес-логика: проверка конфликтов', level=2)
doc.add_paragraph(
    'Функция check_schedule_conflict() реализует проверку временных пересечений '
    'при создании или обновлении предмета. Критерии конфликта:'
)
conflict_items = [
    'Одна и та же аудитория (room_id)',
    'Один и тот же день недели (day_of_week)',
    'Временной интервал пересекается: (start1 < end2) AND (start2 < end1)',
    'Тип недели совпадает или хотя бы один из них = "обе"',
    'При обновлении исключается текущий предмет из проверки',
]
for item in conflict_items:
    doc.add_paragraph(item, style='List Bullet')
doc.add_paragraph(
    'При обнаружении конфликта возвращается HTTP 400 с описанием: '
    'какая аудитория, в какой день, каким предметом занята.'
)

doc.add_heading('4.6. Инициализация и сиды', level=2)
doc.add_paragraph(
    'При запуске сервера через lifespan-обработчик выполняются:'
)
seed_items = [
    'Автоматическое создание всех таблиц через Base.metadata.create_all()',
    'Заполнение БД начальными данными (сидами), если таблицы пусты:',
    '  — 2 учебные группы (ИУ5-21Б, ИУ5-22Б)',
    '  — 5 преподавателей с email-адресами',
    '  — 4 аудитории в двух корпусах (ГУК, УЛК)',
    '  — 10 учебных предметов, распределённых по дням недели (Пн–Пт)',
    '  — Часть пар имеет разный тип недели (числитель/знаменатель)',
]
for item in seed_items:
    doc.add_paragraph(item, style='List Bullet')

doc.add_page_break()

# ============================================================
# 5. Frontend
# ============================================================
doc.add_heading('5. Frontend (клиентская часть)', level=1)

doc.add_heading('5.1. Стек технологий', level=2)
front_tech = [
    ('Языки', 'HTML5, CSS3, JavaScript (ES2020+)'),
    ('Фреймворки', 'Отсутствуют (чистый JS без React/Vue/Angular)'),
    ('Сборка', 'Нет сборщика (ES-модули через <script> с IIFE)'),
    ('Дизайн-система', 'Material Design 3 (собственная реализация)'),
    ('HTTP-клиент', 'Fetch API (нативный)'),
    ('Иконки', 'Material Symbols (Google Fonts CDN)'),
]
for label, val in front_tech:
    p = doc.add_paragraph()
    run = p.add_run(f'{label}: ')
    run.bold = True
    p.add_run(val)

doc.add_heading('5.2. SPA-архитектура', level=2)
doc.add_paragraph(
    'Приложение построено как Single Page Application (SPA). '
    'Основной HTML-файл (index.html) содержит разметку всех секций приложения. '
    'JavaScript (script.js) управляет динамическим содержимым. '
    'Сервер загружается один раз, все дальнейшие взаимодействия — через '
    'асинхронные HTTP-запросы к REST API.'
)

doc.add_heading('Основные секции интерфейса', level=2)
sections = [
    'Top App Bar — фиксированная верхняя панель с меню, заголовком и кнопками',
    'Navigation Rail — вертикальная панель навигации слева (десктоп)',
    'Панель фильтров — выпадающие списки (группа, преподаватель, аудитория) и чипсы типа недели',
    'Таблица расписания — динамически генерируемая таблица с днями недели и временными слотами',
    'Панель администратора — боковая панель (выезжает справа) с CRUD-таблицами',
    'Модальные окна — для создания и редактирования всех типов сущностей',
    'FAB (Floating Action Button) — плавающая кнопка быстрого добавления занятия',
]
for s in sections:
    doc.add_paragraph(s, style='List Bullet')

doc.add_heading('5.3. Состояние приложения', level=2)
doc.add_paragraph(
    'Глобальное состояние приложения хранится в объекте state (script.js):'
)
state_props = [
    'state.groups, state.teachers, state.rooms, state.subjects — справочные данные',
    'state.schedule — текущее расписание { day_key: [subjects] }',
    'state.currentWeekType — выбранный тип недели для фильтра',
    'state.filterGroupId, state.filterTeacherId, state.filterRoomId — активные фильтры',
    'state.adminOpen — флаг открытия панели администратора',
    'state.currentTab — активная вкладка в админке',
]
for sp in state_props:
    doc.add_paragraph(sp, style='List Bullet')

doc.add_heading('5.4. API-слой', level=2)
doc.add_paragraph(
    'Для работы с REST API реализованы объекты-обёртки (API Wrapper pattern):'
)
api_wrappers = [
    'apiRequest(method, path, body) — базовая функция HTTP-запроса через Fetch',
    'GroupsAPI — { list, get, create, update, delete }',
    'TeachersAPI — { list, get, create, update, delete }',
    'RoomsAPI — { list, get, create, update, delete }',
    'SubjectsAPI — { list, get, create, update, delete }',
    'ScheduleAPI — { get(params) } c построением query-строки',
]
for aw in api_wrappers:
    doc.add_paragraph(aw, style='List Bullet')

doc.add_heading('5.5. Рендеринг расписания', level=2)
doc.add_paragraph(
    'Функция renderSchedule() строит HTML-таблицу расписания:'
)
render_steps = [
    'Проверка наличия данных (если пусто — отображение плейсхолдера)',
    'Сбор уникальных временных слотов из всех предметов',
    'Сортировка слотов по времени начала',
    'Определение дней недели, присутствующих в расписании',
    'Построение заголовка таблицы с названиями дней',
    'Для каждой строки (временной слот) — ячейки с карточками предметов',
    'Подсветка текущего дня (класс today-header, today-column)',
    'Подсветка текущей пары (класс current-row)',
    'Автообновление подсветки каждые 60 секунд через setInterval',
]
for rs in render_steps:
    doc.add_paragraph(rs, style='List Bullet')

doc.add_heading('5.6. Панель администратора', level=2)
doc.add_paragraph(
    'Боковая панель (600px, выезжает справа) с 4 вкладками:'
)
admin_tabs = [
    'Группы — таблица с колонками: ID, Название, Курс, Факультет, Действия',
    'Преподаватели — таблица с колонками: ID, ФИО, Email, Действия',
    'Аудитории — таблица с колонками: ID, Номер, Корпус, Действия',
    'Предметы — таблица с колонками: ID, Название, Группа, Преподаватель, Аудитория, День, Время, Неделя, Действия',
]
for at in admin_tabs:
    doc.add_paragraph(at, style='List Bullet')

doc.add_heading('5.7. CRUD-операции', level=2)
crud_items = [
    'Создание — открывается пустая форма в модальном окне',
    'Чтение — данные отображаются в таблицах (автообновление после изменений)',
    'Обновление — форма заполняется существующими данными по ID сущности',
    'Удаление — с подтверждением через confirm() перед отправкой',
    'После каждой операции — перезагрузка всех справочных данных и расписания',
    'При ошибках — отображение через M3 Snackbar и alert()',
]
for ci in crud_items:
    doc.add_paragraph(ci, style='List Bullet')

doc.add_page_break()

# ============================================================
# 6. Material Design 3
# ============================================================
doc.add_heading('6. Material Design 3', level=1)

doc.add_paragraph(
    'Полная реализация дизайн-системы Google Material Design 3 (Material You) '
    'на чистом CSS и JavaScript, без использования библиотек.'
)

doc.add_heading('6.1. Дизайн-токены (material3-tokens.css)', level=2)
doc.add_paragraph(
    'Определено более 100 CSS-переменных в нотации Material Design 3:'
)
tokens = [
    '--md-sys-color-primary (тёплый синий #1B6EF3)',
    '--md-sys-color-secondary (фиолетовый #6750A4)',
    '--md-sys-color-tertiary (бирюзовый #009688)',
    '--md-sys-color-error (красный)',
    '5 уровней surface: surface, surface-container-low/medium/high/highest',
    '5 уровней тени (elevation 0–5)',
    '6 уровней скругления (shape: none, extra-small, small, medium, large, extra-large, full)',
    'Параметры анимации (motion: duration short/medium/long, easing standard/emphasized)',
    'Типографика Roboto через Google Fonts с 7 уровнями (display, headline, title, body, label)',
    'Полная тёмная тема с инверсией всех переменных',
]
for t in tokens:
    doc.add_paragraph(t, style='List Bullet')

doc.add_heading('6.2. CSS-компоненты (material3-components.css)', level=2)
doc.add_paragraph('Реализовано 13 M3-компонентов и 3 утилитарных раздела (всего 1229 строк):')

components_list = [
    ('Top App Bar', 'Фиксированная шапка 64px (десктоп) / 56px (мобильный), elevated при скролле'),
    ('Navigation Rail / Bar', 'Вертикальный рельс 80px (десктоп) / нижняя панель (мобильный)'),
    ('Card', '3 вариации: Elevated, Filled, Outlined'),
    ('Button', '5 вариаций: Filled, Filled Tonal, Outlined, Text, Elevated + Disabled'),
    ('FAB', '3 вариации: обычный 56px, малый 40px, extended с текстом'),
    ('Text Field', 'Outlined с анимацией label и состоянием ошибки'),
    ('Chip', 'Filter Chip с selected-состоянием'),
    ('Dialog', 'Модальное окно с анимацией fade + scale, мобильный fullscreen снизу'),
    ('Snackbar', 'Всплывающее уведомление с action-кнопкой, slide-up анимация'),
    ('List / List Item', 'Одно- и двухстрочный списки с leading/trailing иконками и badge'),
    ('Select', 'Outlined select с плавающим label'),
    ('Switch', 'Переключатель для тёмной темы'),
    ('Ripple', 'Анимация волны при клике на элемент'),
]
for name, desc in components_list:
    p = doc.add_paragraph()
    run = p.add_run(f'{name}: ')
    run.bold = True
    p.add_run(desc)

doc.add_heading('6.3. JS-модуль MaterialYou (material3.js)', level=2)
doc.add_paragraph(
    'Модуль MaterialYou (546 строк) реализован через IIFE и предоставляет публичный API:'
)

materialyou = [
    'MaterialYou.init() — инициализация темы, ripple-эффекта, текстовых полей, select\'ов, MutationObserver',
    'MaterialYou.setTheme(mode) / toggleTheme() / getTheme() — управление темой с localStorage',
    'MaterialYou.showDialog(options) — динамическое создание диалога с заголовком, контентом, actions',
    'MaterialYou.showSnackbar(message, options) — отображение уведомления с автозакрытием',
    'MaterialYou.setLoading(show, message) — полноэкранный индикатор загрузки',
    'MaterialYou.initRipple() — ripple-эффект на .md3-ripple элементах',
    'Событие md3-theme-changed — dispatch\'ится при смене темы для кастомных обработчиков',
    'MutationObserver — автоматическая инициализация динамически добавленных элементов',
]
for my in materialyou:
    doc.add_paragraph(my, style='List Bullet')

doc.add_heading('6.4. Иконки Material Symbols', level=2)
doc.add_paragraph(
    'Все иконки в интерфейсе заменены на официальные иконки Material Symbols '
    '(Google Fonts) в стиле Outlined. Подключение через CDN:'
)
doc.add_paragraph(
    'https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined'
)
doc.add_paragraph(
    'Настройки шрифта через CSS font-variation-settings: FILL (0/1), wght (100-700), '
    'GRAD (-50..200), opsz (20..48). Активная иконка использует FILL=1, wght=700.'
)

doc.add_paragraph('Маппинг иконок:')

icons_table = doc.add_table(rows=18, cols=3)
icons_table.style = 'Light Grid Accent 1'
icons_headers = ['Смысл', 'Material Symbol', 'Контекст']
for i, h in enumerate(icons_headers):
    cell = icons_table.rows[0].cells[i]
    cell.text = h
    for p in cell.paragraphs:
        for r in p.runs:
            r.bold = True

icons_rows = [
    ('Расписание', 'calendar_month', 'Navigation Rail, Top App Bar'),
    ('Настройки', 'settings', 'Navigation Rail, админ-панель'),
    ('Меню', 'menu', 'Top App Bar (гамбургер)'),
    ('Тёмная тема', 'dark_mode', 'Top App Bar, Rail'),
    ('Светлая тема', 'light_mode', 'Top App Bar, Rail'),
    ('Добавить', 'add', 'FAB, кнопки админ-панели'),
    ('Закрыть', 'close', 'Модальные окна, админ-панель'),
    ('Редактировать', 'edit', 'Таблицы админ-панели'),
    ('Удалить', 'delete', 'Таблицы админ-панели'),
    ('Преподаватель', 'school', 'Карточка расписания'),
    ('Группа', 'group', 'Карточка расписания'),
    ('Аудитория', 'location_on', 'Карточка расписания'),
    ('Тип недели', 'swap_horiz', 'Карточка расписания'),
    ('Время', 'schedule', 'Демо-карточки'),
    ('Поиск', 'search', 'Демо-страница'),
    ('Стрелка вперёд', 'arrow_forward', 'Список'),
    ('Избранное / Тег', 'star / label', 'Чипсы (демо)'),
]
for row_idx, (meaning, symbol, context) in enumerate(icons_rows, 1):
    icons_table.rows[row_idx].cells[0].text = meaning
    icons_table.rows[row_idx].cells[1].text = symbol
    icons_table.rows[row_idx].cells[2].text = context

doc.add_paragraph()

doc.add_heading('6.5. Светлая и тёмная тема', level=2)
doc.add_paragraph(
    'Поддержка двух тем реализована через атрибут data-theme на <html>:'
)
theme_items = [
    'data-theme="light" (по умолчанию) — светлая цветовая схема',
    'data-theme="dark" — тёмная цветовая схема с изменёнными значениями всех токенов',
    'Выбор темы сохраняется в localStorage под ключом "md3-theme"',
    'При загрузке определяется системная тема через prefers-color-scheme media query',
    'Слушатель change на prefers-color-scheme синхронизирует тему с системной',
    'Иконка темы переключается между dark_mode и light_mode',
]
for ti in theme_items:
    doc.add_paragraph(ti, style='List Bullet')

doc.add_page_break()

# ============================================================
# 7. Адаптивность
# ============================================================
doc.add_heading('7. Адаптивность и кроссбраузерность', level=1)

doc.add_paragraph('Интерфейс адаптируется под три категории устройств:')

responsive = [
    ('Десктоп (>=840px)', 'Полная раскладка: Top App Bar + Navigation Rail (слева) + контент. 3 колонки в карточках.'),
    ('Планшет (600-839px)', 'Navigation Rail скрывается. Контент на всю ширину. 2 колонки.'),
    ('Мобильный (<600px)', 'Navigation Bar снизу. Top App Bar 56px. Модальные окна открываются снизу. 1 колонка.'),
]
for title, desc in responsive:
    p = doc.add_paragraph()
    run = p.add_run(f'{title}: ')
    run.bold = True
    p.add_run(desc)

doc.add_paragraph(
    'Кроссбраузерность обеспечена использованием стандартных технологий: '
    'CSS Custom Properties (var()), CSS Grid, Flexbox, Fetch API, ES2020+. '
    'Поддержка IE не требуется (дипломный проект для современных браузеров).'
)

doc.add_page_break()

# ============================================================
# 8. Инструкция по запуску
# ============================================================
doc.add_heading('8. Инструкция по запуску', level=1)

doc.add_heading('Требования', level=2)
doc.add_paragraph('• Python 3.11 или выше')
doc.add_paragraph('• pip (менеджер пакетов Python)')
doc.add_paragraph('• Современный браузер (Chrome, Firefox, Edge, Safari)')

doc.add_heading('Установка и запуск', level=2)
doc.add_paragraph('1. Установите зависимости:')
p = doc.add_paragraph()
run = p.add_run('   pip install -r requirements.txt')
run.font.name = 'Courier New'
run.font.size = Pt(11)

doc.add_paragraph('2. Запустите сервер:')
p = doc.add_paragraph()
run = p.add_run('   python app.py')
run.font.name = 'Courier New'
run.font.size = Pt(11)

doc.add_paragraph('3. Откройте в браузере:')
p = doc.add_paragraph()
run = p.add_run('   http://localhost:8000')
run.font.name = 'Courier New'
run.font.size = Pt(11)

doc.add_paragraph('4. API документация (Swagger):')
p = doc.add_paragraph()
run = p.add_run('   http://localhost:8000/docs')
run.font.name = 'Courier New'
run.font.size = Pt(11)

doc.add_paragraph('5. Демо-страница M3-компонентов:')
p = doc.add_paragraph()
run = p.add_run('   http://localhost:8000/material3-demo.html')
run.font.name = 'Courier New'
run.font.size = Pt(11)

doc.add_heading('Использование', level=2)
usage = [
    'При первом запуске БД автоматически заполняется демонстрационными данными',
    'Для просмотра расписания выберите группу/преподавателя/аудиторию в фильтрах',
    'Для управления данными нажмите "Администрирование" в Top App Bar',
    'Для быстрого добавления занятия используйте FAB (кнопка "плюс")',
    'Для переключения темы нажмите на иконку луны/солнца',
]
for u in usage:
    doc.add_paragraph(u, style='List Bullet')

doc.add_page_break()

# ============================================================
# 9. Заключение
# ============================================================
doc.add_heading('9. Заключение', level=1)

doc.add_paragraph(
    'Разработанная "Система публикаций расписания занятий" представляет собой '
    'полноценное веб-приложение с REST API на FastAPI и одностраничным клиентом '
    'на чистом JavaScript с дизайн-системой Material Design 3.'
)

doc.add_paragraph('Ключевые результаты:')

results = [
    'Полностью функциональный бэкенд с CRUD-операциями для всех сущностей',
    'Интеллектуальная проверка конфликтов расписания по аудитории, времени и типу недели',
    'Современный адаптивный интерфейс с Material Design 3 на чистом CSS/JS',
    'Светлая и тёмная тема с сохраняемыми настройками',
    'Все иконки заменены на Material Symbols с правильной цветовой схемой',
    'Демо-страница всех M3-компонентов для презентации',
    'Общий объём кода: ~5200 строк (Python + CSS + JS + HTML)',
    'Отсутствие внешних зависимостей на фронтенде (без React, Vue, Angular)',
]
for r in results:
    doc.add_paragraph(r, style='List Bullet')

doc.add_paragraph()
doc.add_paragraph(
    'Проект готов к демонстрации и защите дипломной работы бакалавра. '
    'Функционал может быть расширен добавлением авторизации, импорта/экспорта '
    'расписания, интеграцией с системами управления обучением (LMS).'
)

# ============================================================
# Сохранение
# ============================================================
output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'technical_description.docx')
doc.save(output_path)
print(f"[OK] Документ сохранён: {output_path}")
