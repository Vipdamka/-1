/**
 * Клиентский JavaScript для системы публикаций расписания занятий.
 *
 * Реализует:
 *  - SPA-логику (без перезагрузок страницы)
 *  - Построение и обновление таблицы расписания
 *  - Панель администратора для CRUD-операций
 *  - Подсветку текущего дня и текущей пары
 *  - Фильтрацию по группе, преподавателю, аудитории и типу недели
 *
 * Интеграция с Material Design 3: используется глобальный объект MaterialYou
 * (из material3.js) для ripple-эффекта, управления темой, диалогов и snackbar.
 */

// ================================================================
//  КОНСТАНТЫ И СОСТОЯНИЕ ПРИЛОЖЕНИЯ
// ================================================================

/** Базовый URL API (версия v1) */
const API_BASE = '/api/v1';

/** Названия дней недели на русском (индекс = day_of_week) */
const DAY_NAMES = [
    'Понедельник', 'Вторник', 'Среда',
    'Четверг', 'Пятница', 'Суббота', 'Воскресенье'
];

/** Сокращённые названия дней для заголовков таблицы */
const DAY_NAMES_SHORT = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];

/** Типы недели для отображения */
const WEEK_TYPE_LABELS = {
    'числитель': 'Числитель',
    'знаменатель': 'Знаменатель',
    'обе': 'Обе'
};

/**
 * Глобальное состояние приложения.
 * Хранит все данные, загруженные с сервера, и текущие фильтры.
 */
const state = {
    groups: [],         // Список групп
    teachers: [],       // Список преподавателей
    rooms: [],          // Список аудиторий
    subjects: [],       // Список всех предметов
    schedule: {},       // Текущее расписание { day_key: [subjects] }
    currentWeekType: '',  // Выбранный тип недели ('' = обе)
    filterGroupId: '',    // Выбранная группа ('' = все)
    filterTeacherId: '',  // Выбранный преподаватель ('' = все)
    filterRoomId: '',     // Выбранная аудитория ('' = все)
    adminOpen: false,     // Открыта ли панель администратора
    currentTab: 'groups'  // Активная вкладка в админке
};

// ================================================================
//  ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
// ================================================================

/**
 * Форматирует время из строки "HH:MM" в более читаемый вид.
 * @param {string} time - Время в формате HH:MM
 * @returns {string} Отформатированное время
 */
function formatTime(time) {
    return time;
}

/**
 * Возвращает сокращённое название дня недели.
 * @param {number} dayIndex - Индекс дня (0-6)
 * @returns {string} Сокращённое название
 */
function shortDayName(dayIndex) {
    return DAY_NAMES_SHORT[dayIndex] || '???';
}

/**
 * Экранирует HTML-спецсимволы для безопасной вставки в DOM.
 * @param {string} str - Исходная строка
 * @returns {string} Экранированная строка
 */
function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// ================================================================
//  HTTP-ЗАПРОСЫ (REST API)
// ================================================================

/**
 * Базовый HTTP-запрос к API.
 * @param {string} method - HTTP-метод (GET, POST, PUT, DELETE)
 * @param {string} path - Путь эндпоинта (например, /groups)
 * @param {object|null} body - Тело запроса (для POST/PUT)
 * @returns {Promise<object>} JSON-ответ
 */
async function apiRequest(method, path, body = null) {
    const url = `${API_BASE}${path}`;
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' }
    };
    if (body) {
        options.body = JSON.stringify(body);
    }

    const response = await fetch(url, options);
    const data = await response.json();

    if (!response.ok) {
        // Извлекаем сообщение об ошибке из ответа сервера
        const detail = data.detail || `Ошибка ${response.status}`;
        throw new Error(detail);
    }

    return data;
}

/** API для работы с группами */
const GroupsAPI = {
    list: () => apiRequest('GET', '/groups'),
    get: (id) => apiRequest('GET', `/groups/${id}`),
    create: (data) => apiRequest('POST', '/groups', data),
    update: (id, data) => apiRequest('PUT', `/groups/${id}`, data),
    delete: (id) => apiRequest('DELETE', `/groups/${id}`)
};

/** API для работы с преподавателями */
const TeachersAPI = {
    list: () => apiRequest('GET', '/teachers'),
    get: (id) => apiRequest('GET', `/teachers/${id}`),
    create: (data) => apiRequest('POST', '/teachers', data),
    update: (id, data) => apiRequest('PUT', `/teachers/${id}`, data),
    delete: (id) => apiRequest('DELETE', `/teachers/${id}`)
};

/** API для работы с аудиториями */
const RoomsAPI = {
    list: () => apiRequest('GET', '/rooms'),
    get: (id) => apiRequest('GET', `/rooms/${id}`),
    create: (data) => apiRequest('POST', '/rooms', data),
    update: (id, data) => apiRequest('PUT', `/rooms/${id}`, data),
    delete: (id) => apiRequest('DELETE', `/rooms/${id}`)
};

/** API для работы с предметами */
const SubjectsAPI = {
    list: () => apiRequest('GET', '/subjects'),
    get: (id) => apiRequest('GET', `/subjects/${id}`),
    create: (data) => apiRequest('POST', '/subjects', data),
    update: (id, data) => apiRequest('PUT', `/subjects/${id}`, data),
    delete: (id) => apiRequest('DELETE', `/subjects/${id}`)
};

/** API для получения расписания */
const ScheduleAPI = {
    get: (params) => {
        const query = new URLSearchParams();
        if (params.group_id) query.set('group_id', params.group_id);
        if (params.teacher_id) query.set('teacher_id', params.teacher_id);
        if (params.room_id) query.set('room_id', params.room_id);
        if (params.week_type) query.set('week_type', params.week_type);
        const qs = query.toString();
        return apiRequest('GET', `/schedule${qs ? '?' + qs : ''}`);
    }
};

// ================================================================
//  ЗАГРУЗКА ДАННЫХ
// ================================================================

/**
 * Загружает все справочные данные: группы, преподавателей, аудитории.
 */
async function loadReferenceData() {
    try {
        const [groups, teachers, rooms, subjects] = await Promise.all([
            GroupsAPI.list(),
            TeachersAPI.list(),
            RoomsAPI.list(),
            SubjectsAPI.list()
        ]);
        state.groups = groups;
        state.teachers = teachers;
        state.rooms = rooms;
        state.subjects = subjects;
    } catch (err) {
        console.error('Ошибка загрузки справочных данных:', err);
        showError('Не удалось загрузить справочные данные: ' + err.message);
    }
}

/**
 * Загружает расписание с текущими фильтрами.
 */
async function loadSchedule() {
    const container = document.getElementById('scheduleContainer');
    const loading = document.getElementById('loadingIndicator');
    const errorEl = document.getElementById('errorMessage');

    // Показываем индикатор загрузки
    loading.classList.remove('hidden');
    errorEl.classList.add('hidden');
    hideError();

    try {
        const params = {};
        if (state.filterGroupId) params.group_id = state.filterGroupId;
        if (state.filterTeacherId) params.teacher_id = state.filterTeacherId;
        if (state.filterRoomId) params.room_id = state.filterRoomId;
        if (state.currentWeekType) params.week_type = state.currentWeekType;

        const result = await ScheduleAPI.get(params);
        state.schedule = result.schedule || {};
        renderSchedule();
    } catch (err) {
        console.error('Ошибка загрузки расписания:', err);
        showError('Ошибка загрузки расписания: ' + err.message);
        container.innerHTML = `<div class="schedule__placeholder">${escapeHtml(err.message)}</div>`;
    } finally {
        loading.classList.add('hidden');
    }
}

/**
 * Загружает все данные (справочники + расписание).
 */
async function loadAll() {
    await loadReferenceData();
    populateFilters();
    await loadSchedule();
    if (state.adminOpen) {
        renderAdminTables();
    }
}

// ================================================================
//  ФИЛЬТРЫ (ВЫПАДАЮЩИЕ СПИСКИ)
// ================================================================

/**
 * Заполняет выпадающие списки фильтров данными из состояния.
 */
function populateFilters() {
    // Фильтр группы
    const groupSelect = document.getElementById('groupSelect');
    const currentGroup = groupSelect.value;
    groupSelect.innerHTML = '<option value="">-- Все группы --</option>';
    state.groups.forEach(g => {
        const opt = document.createElement('option');
        opt.value = g.id;
        opt.textContent = `${g.name} (${g.faculty}, ${g.course} курс)`;
        groupSelect.appendChild(opt);
    });
    groupSelect.value = currentGroup;

    // Фильтр преподавателя
    const teacherSelect = document.getElementById('teacherSelect');
    const currentTeacher = teacherSelect.value;
    teacherSelect.innerHTML = '<option value="">-- Все преподаватели --</option>';
    state.teachers.forEach(t => {
        const opt = document.createElement('option');
        opt.value = t.id;
        opt.textContent = t.full_name;
        teacherSelect.appendChild(opt);
    });
    teacherSelect.value = currentTeacher;

    // Фильтр аудитории
    const roomSelect = document.getElementById('roomSelect');
    const currentRoom = roomSelect.value;
    roomSelect.innerHTML = '<option value="">-- Все аудитории --</option>';
    state.rooms.forEach(r => {
        const opt = document.createElement('option');
        opt.value = r.id;
        opt.textContent = `${r.number} (${r.building})`;
        roomSelect.appendChild(opt);
    });
    roomSelect.value = currentRoom;

    // Также обновляем выпадающие списки в модалке предмета
    populateSubjectFormSelects();
}

/**
 * Заполняет выпадающие списки в форме добавления/редактирования предмета.
 */
function populateSubjectFormSelects() {
    const groupSel = document.getElementById('subjectGroup');
    const teacherSel = document.getElementById('subjectTeacher');
    const roomSel = document.getElementById('subjectRoom');

    // Сохраняем выбранные значения
    const savedGroup = groupSel.value;
    const savedTeacher = teacherSel.value;
    const savedRoom = roomSel.value;

    // Группы
    groupSel.innerHTML = '<option value="">-- Выберите группу --</option>';
    state.groups.forEach(g => {
        const opt = document.createElement('option');
        opt.value = g.id;
        opt.textContent = g.name;
        groupSel.appendChild(opt);
    });
    groupSel.value = savedGroup;

    // Преподаватели
    teacherSel.innerHTML = '<option value="">-- Выберите преподавателя --</option>';
    state.teachers.forEach(t => {
        const opt = document.createElement('option');
        opt.value = t.id;
        opt.textContent = t.full_name;
        teacherSel.appendChild(opt);
    });
    teacherSel.value = savedTeacher;

    // Аудитории
    roomSel.innerHTML = '<option value="">-- Выберите аудиторию --</option>';
    state.rooms.forEach(r => {
        const opt = document.createElement('option');
        opt.value = r.id;
        opt.textContent = `${r.number} (${r.building})`;
        roomSel.appendChild(opt);
    });
    roomSel.value = savedRoom;
}

// ================================================================
//  ОТОБРАЖЕНИЕ РАСПИСАНИЯ (ТАБЛИЦА)
// ================================================================

/**
 * Рендерит таблицу расписания на основе state.schedule.
 */
function renderSchedule() {
    const container = document.getElementById('scheduleContainer');
    const schedule = state.schedule;

    // Проверяем, есть ли данные
    const allSubjects = Object.values(schedule).flat();
    if (allSubjects.length === 0) {
        container.innerHTML = `
            <div class="schedule__placeholder">
                Нет занятий для отображения. Измените параметры фильтрации.
            </div>
        `;
        return;
    }

    // Собираем все уникальные временные слоты и сортируем их
    const timeSlots = new Map();
    // Ключ: "start-end", значение: { start_time, end_time }
    allSubjects.forEach(s => {
        const key = `${s.start_time}-${s.end_time}`;
        if (!timeSlots.has(key)) {
            timeSlots.set(key, { start_time: s.start_time, end_time: s.end_time });
        }
    });

    // Сортируем временные слоты по времени начала
    const sortedSlots = Array.from(timeSlots.values()).sort((a, b) => {
        return a.start_time.localeCompare(b.start_time);
    });

    // Определяем дни недели, которые есть в расписании (0-5, Пн-Сб)
    const daysWithData = new Set();
    Object.keys(schedule).forEach(dayKey => {
        const dayNum = parseInt(dayKey);
        if (dayNum >= 0 && dayNum <= 5) {
            daysWithData.add(dayNum);
        }
    });
    const displayDays = Array.from(daysWithData).sort((a, b) => a - b);

    // Получаем текущие день недели и время для подсветки
    const now = new Date();
    const currentDay = now.getDay(); // 0 = Вс, 1 = Пн, ...
    const currentDayIndex = currentDay === 0 ? 6 : currentDay - 1; // Приводим к нашей системе (0=Пн)
    const currentTime = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;

    // Определяем текущий временной слот
    let currentSlotKey = null;
    for (const slot of sortedSlots) {
        if (slot.start_time <= currentTime && currentTime < slot.end_time) {
            currentSlotKey = `${slot.start_time}-${slot.end_time}`;
            break;
        }
    }

    // Строим HTML таблицы
    let html = '<table class="schedule-table">';

    // --- ЗАГОЛОВОК ТАБЛИЦЫ (дни недели) ---
    html += '<thead><tr>';
    html += '<th>Время</th>';
    displayDays.forEach(dayNum => {
        const isToday = dayNum === currentDayIndex;
        html += `<th class="${isToday ? 'today-header' : ''}">${DAY_NAMES[dayNum]}</th>`;
    });
    html += '</tr></thead>';

    // --- ТЕЛО ТАБЛИЦЫ (строки = временные слоты) ---
    html += '<tbody>';
    sortedSlots.forEach(slot => {
        const slotKey = `${slot.start_time}-${slot.end_time}`;
        const isCurrentSlot = slotKey === currentSlotKey;

        html += `<tr class="${isCurrentSlot ? 'current-row' : ''}">`;
        html += `<td class="time-cell">${slot.start_time} – ${slot.end_time}</td>`;

        displayDays.forEach(dayNum => {
            const dayKey = String(dayNum);
            const subjectsInSlot = (schedule[dayKey] || []).filter(s => {
                return s.start_time === slot.start_time && s.end_time === slot.end_time;
            });

            if (subjectsInSlot.length === 0) {
                // Пустая ячейка
                const isToday = dayNum === currentDayIndex;
                html += `<td class="${isToday ? 'today-column' : ''}">
                            <div class="empty-cell">—</div>
                         </td>`;
            } else {
                // Ячейка с предметами
                const isToday = dayNum === currentDayIndex;
                html += `<td class="${isToday ? 'today-column' : ''}">`;
                subjectsInSlot.forEach(s => {
                    html += `
                        <div class="schedule-card">
                            <div class="schedule-card__name">${escapeHtml(s.name)}</div>
                            <div class="schedule-card__info">
                                <span><span class="material-symbols-outlined schedule-card__icon" aria-hidden="true">school</span> ${escapeHtml(s.teacher.full_name)}</span>
                                <span><span class="material-symbols-outlined schedule-card__icon" aria-hidden="true">group</span> ${escapeHtml(s.group.name)}</span>
                                <span><span class="material-symbols-outlined schedule-card__icon" aria-hidden="true">location_on</span> ${escapeHtml(s.room.number)} (${escapeHtml(s.room.building)})</span>
                                <span><span class="material-symbols-outlined schedule-card__icon" aria-hidden="true">swap_horiz</span> ${WEEK_TYPE_LABELS[s.week_type] || s.week_type}</span>
                            </div>
                        </div>
                    `;
                });
                html += '</td>';
            }
        });

        html += '</tr>';
    });

    html += '</tbody></table>';
    container.innerHTML = html;
}

// ================================================================
//  ПАНЕЛЬ АДМИНИСТРАТОРА
// ================================================================

/**
 * Открывает или закрывает боковую панель администратора.
 */
function toggleAdminPanel() {
    const panel = document.getElementById('adminPanel');
    state.adminOpen = !state.adminOpen;
    panel.classList.toggle('open', state.adminOpen);

    if (state.adminOpen) {
        renderAdminTables();
    }
}

/**
 * Закрывает панель администратора.
 */
function closeAdminPanel() {
    const panel = document.getElementById('adminPanel');
    state.adminOpen = false;
    panel.classList.remove('open');
}

/**
 * Переключает активную вкладку в панели администратора.
 * @param {string} tabName - Название вкладки ('groups', 'teachers', 'rooms', 'subjects')
 */
function switchAdminTab(tabName) {
    state.currentTab = tabName;

    // Обновляем классы вкладок
    document.querySelectorAll('.admin-tabs__tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.tab === tabName);
    });

    // Обновляем классы контента
    document.querySelectorAll('.admin-content__tab').forEach(content => {
        content.classList.toggle('active', content.id === `tab${capitalize(tabName)}`);
    });
}

/**
 * Преобразует первую букву строки в заглавную.
 * @param {string} str - Исходная строка
 * @returns {string} Строка с заглавной первой буквой
 */
function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

// ================================================================
//  ОТОБРАЖЕНИЕ ТАБЛИЦ АДМИНКИ
// ================================================================

/**
 * Рендерит все таблицы в панели администратора.
 */
function renderAdminTables() {
    renderGroupsTable();
    renderTeachersTable();
    renderRoomsTable();
    renderSubjectsTable();
}

function renderGroupsTable() {
    const tbody = document.getElementById('groupsTableBody');
    tbody.innerHTML = state.groups.map(g => `
        <tr>
            <td>${g.id}</td>
            <td><strong>${escapeHtml(g.name)}</strong></td>
            <td>${g.course}</td>
            <td>${escapeHtml(g.faculty)}</td>
            <td class="actions">
                <button class="md3-button md3-button--outlined md3-ripple" style="height:32px;padding:0 12px;font-size:12px;" onclick="editEntity('group', ${g.id})"><span class="material-symbols-outlined" style="font-size:16px;vertical-align:middle;margin-right:2px;" aria-hidden="true">edit</span> Ред.</button>
                <button class="md3-button md3-button--filled-tonal md3-ripple" style="height:32px;min-width:32px;width:32px;padding:0;background:var(--md-sys-color-error-container);color:var(--md-sys-color-on-error-container);" onclick="deleteEntity('group', ${g.id}, '${escapeHtml(g.name)}')" aria-label="Удалить"><span class="material-symbols-outlined" style="font-size:16px;">delete</span></button>
            </td>
        </tr>
    `).join('');
}

function renderTeachersTable() {
    const tbody = document.getElementById('teachersTableBody');
    tbody.innerHTML = state.teachers.map(t => `
        <tr>
            <td>${t.id}</td>
            <td><strong>${escapeHtml(t.full_name)}</strong></td>
            <td>${t.email ? escapeHtml(t.email) : '—'}</td>
            <td class="actions">
                <button class="md3-button md3-button--outlined md3-ripple" style="height:32px;padding:0 12px;font-size:12px;" onclick="editEntity('teacher', ${t.id})"><span class="material-symbols-outlined" style="font-size:16px;vertical-align:middle;margin-right:2px;" aria-hidden="true">edit</span> Ред.</button>
                <button class="md3-button md3-button--filled-tonal md3-ripple" style="height:32px;min-width:32px;width:32px;padding:0;background:var(--md-sys-color-error-container);color:var(--md-sys-color-on-error-container);" onclick="deleteEntity('teacher', ${t.id}, '${escapeHtml(t.full_name)}')" aria-label="Удалить"><span class="material-symbols-outlined" style="font-size:16px;">delete</span></button>
            </td>
        </tr>
    `).join('');
}

function renderRoomsTable() {
    const tbody = document.getElementById('roomsTableBody');
    tbody.innerHTML = state.rooms.map(r => `
        <tr>
            <td>${r.id}</td>
            <td><strong>${escapeHtml(r.number)}</strong></td>
            <td>${escapeHtml(r.building)}</td>
            <td class="actions">
                <button class="md3-button md3-button--outlined md3-ripple" style="height:32px;padding:0 12px;font-size:12px;" onclick="editEntity('room', ${r.id})"><span class="material-symbols-outlined" style="font-size:16px;vertical-align:middle;margin-right:2px;" aria-hidden="true">edit</span> Ред.</button>
                <button class="md3-button md3-button--filled-tonal md3-ripple" style="height:32px;min-width:32px;width:32px;padding:0;background:var(--md-sys-color-error-container);color:var(--md-sys-color-on-error-container);" onclick="deleteEntity('room', ${r.id}, '${escapeHtml(r.number)}')" aria-label="Удалить"><span class="material-symbols-outlined" style="font-size:16px;">delete</span></button>
            </td>
        </tr>
    `).join('');
}

function renderSubjectsTable() {
    const tbody = document.getElementById('subjectsTableBody');
    tbody.innerHTML = state.subjects.map(s => `
        <tr>
            <td>${s.id}</td>
            <td><strong>${escapeHtml(s.name)}</strong></td>
            <td>${escapeHtml(s.group.name)}</td>
            <td>${escapeHtml(s.teacher.full_name)}</td>
            <td>${escapeHtml(s.room.number)}</td>
            <td>${DAY_NAMES[s.day_of_week]}</td>
            <td>${s.start_time}–${s.end_time}</td>
            <td>${WEEK_TYPE_LABELS[s.week_type]}</td>
            <td class="actions">
                <button class="md3-button md3-button--outlined md3-ripple" style="height:32px;padding:0 12px;font-size:12px;" onclick="editEntity('subject', ${s.id})"><span class="material-symbols-outlined" style="font-size:16px;vertical-align:middle;margin-right:2px;" aria-hidden="true">edit</span> Ред.</button>
                <button class="md3-button md3-button--filled-tonal md3-ripple" style="height:32px;min-width:32px;width:32px;padding:0;background:var(--md-sys-color-error-container);color:var(--md-sys-color-on-error-container);" onclick="deleteEntity('subject', ${s.id}, '${escapeHtml(s.name)}')" aria-label="Удалить"><span class="material-symbols-outlined" style="font-size:16px;">delete</span></button>
            </td>
        </tr>
    `).join('');
}

// ================================================================
//  CRUD: СОЗДАНИЕ / РЕДАКТИРОВАНИЕ ЧЕРЕЗ МОДАЛЬНЫЕ ОКНА
// ================================================================

/**
 * Открывает модальное окно для создания или редактирования сущности.
 * @param {string} entityType - Тип сущности ('group', 'teacher', 'room', 'subject')
 * @param {number|null} editId - ID для редактирования (null = создание)
 */
function openModal(entityType, editId = null) {
    const overlay = document.getElementById('modalOverlay');
    overlay.classList.remove('hidden');

    const modal = document.getElementById(`modal${capitalize(entityType)}`);
    modal.classList.remove('hidden');

    const titleEl = document.getElementById(`modal${capitalize(entityType)}Title`);
    const editIdField = document.getElementById(`edit${capitalize(entityType)}Id`);

    if (editId) {
        // Режим редактирования: заполняем форму данными
        titleEl.textContent = `Редактирование ${getEntityTitle(entityType)}`;
        editIdField.value = editId;

        // Находим сущность в состоянии
        let entity = null;
        if (entityType === 'group') {
            entity = state.groups.find(g => g.id === editId);
        } else if (entityType === 'teacher') {
            entity = state.teachers.find(t => t.id === editId);
        } else if (entityType === 'room') {
            entity = state.rooms.find(r => r.id === editId);
        } else if (entityType === 'subject') {
            entity = state.subjects.find(s => s.id === editId);
        }

        if (entity) {
            fillForm(entityType, entity);
        }
    } else {
        // Режим создания: очищаем форму
        titleEl.textContent = `Добавление ${getEntityTitle(entityType)}`;
        editIdField.value = '';
        clearForm(entityType);
    }
}

/**
 * Возвращает название сущности в родительном падеже.
 */
function getEntityTitle(type) {
    const titles = {
        group: 'группы',
        teacher: 'преподавателя',
        room: 'аудитории',
        subject: 'предмета'
    };
    return titles[type] || type;
}

/**
 * Заполняет форму данными сущности для редактирования.
 */
function fillForm(type, entity) {
    if (type === 'group') {
        document.getElementById('groupName').value = entity.name;
        document.getElementById('groupCourse').value = entity.course;
        document.getElementById('groupFaculty').value = entity.faculty;
    } else if (type === 'teacher') {
        document.getElementById('teacherName').value = entity.full_name;
        document.getElementById('teacherEmail').value = entity.email || '';
    } else if (type === 'room') {
        document.getElementById('roomNumber').value = entity.number;
        document.getElementById('roomBuilding').value = entity.building;
    } else if (type === 'subject') {
        document.getElementById('subjectName').value = entity.name;
        document.getElementById('subjectGroup').value = entity.group_id;
        document.getElementById('subjectTeacher').value = entity.teacher_id;
        document.getElementById('subjectRoom').value = entity.room_id;
        document.getElementById('subjectDay').value = entity.day_of_week;
        document.getElementById('subjectStart').value = entity.start_time;
        document.getElementById('subjectEnd').value = entity.end_time;
        document.getElementById('subjectWeekType').value = entity.week_type;
    }
}

/**
 * Очищает форму.
 */
function clearForm(type) {
    if (type === 'group') {
        document.getElementById('groupName').value = '';
        document.getElementById('groupCourse').value = '';
        document.getElementById('groupFaculty').value = '';
    } else if (type === 'teacher') {
        document.getElementById('teacherName').value = '';
        document.getElementById('teacherEmail').value = '';
    } else if (type === 'room') {
        document.getElementById('roomNumber').value = '';
        document.getElementById('roomBuilding').value = '';
    } else if (type === 'subject') {
        document.getElementById('subjectName').value = '';
        document.getElementById('subjectGroup').value = '';
        document.getElementById('subjectTeacher').value = '';
        document.getElementById('subjectRoom').value = '';
        document.getElementById('subjectDay').value = '0';
        document.getElementById('subjectStart').value = '09:00';
        document.getElementById('subjectEnd').value = '10:30';
        document.getElementById('subjectWeekType').value = 'обе';
    }
}

/**
 * Закрывает модальное окно.
 */
function closeModal(type) {
    const overlay = document.getElementById('modalOverlay');
    overlay.classList.add('hidden');

    const modal = document.getElementById(`modal${capitalize(type)}`);
    modal.classList.add('hidden');
}

/**
 * Сохраняет сущность (создаёт или обновляет).
 * Вызывается при отправке формы.
 */
async function saveEntity(type) {
    const editIdField = document.getElementById(`edit${capitalize(type)}Id`);
    const editId = editIdField.value;

    let data = {};
    let savePromise;

    try {
        if (type === 'group') {
            data = {
                name: document.getElementById('groupName').value.trim(),
                course: parseInt(document.getElementById('groupCourse').value),
                faculty: document.getElementById('groupFaculty').value.trim()
            };
            if (editId) {
                savePromise = GroupsAPI.update(parseInt(editId), data);
            } else {
                savePromise = GroupsAPI.create(data);
            }
        } else if (type === 'teacher') {
            data = {
                full_name: document.getElementById('teacherName').value.trim(),
                email: document.getElementById('teacherEmail').value.trim() || null
            };
            if (editId) {
                savePromise = TeachersAPI.update(parseInt(editId), data);
            } else {
                savePromise = TeachersAPI.create(data);
            }
        } else if (type === 'room') {
            data = {
                number: document.getElementById('roomNumber').value.trim(),
                building: document.getElementById('roomBuilding').value.trim()
            };
            if (editId) {
                savePromise = RoomsAPI.update(parseInt(editId), data);
            } else {
                savePromise = RoomsAPI.create(data);
            }
        } else if (type === 'subject') {
            data = {
                name: document.getElementById('subjectName').value.trim(),
                group_id: parseInt(document.getElementById('subjectGroup').value),
                teacher_id: parseInt(document.getElementById('subjectTeacher').value),
                room_id: parseInt(document.getElementById('subjectRoom').value),
                day_of_week: parseInt(document.getElementById('subjectDay').value),
                start_time: document.getElementById('subjectStart').value,
                end_time: document.getElementById('subjectEnd').value,
                week_type: document.getElementById('subjectWeekType').value
            };
            if (editId) {
                savePromise = SubjectsAPI.update(parseInt(editId), data);
            } else {
                savePromise = SubjectsAPI.create(data);
            }
        }

        await savePromise;

        // Закрываем модалку и перезагружаем данные
        closeModal(type);
        await loadAll();

    } catch (err) {
        alert('Ошибка: ' + err.message);
    }
}

/**
 * Редактирование сущности (открывает модальное окно с данными).
 */
function editEntity(type, id) {
    openModal(type, id);
}

/**
 * Удаление сущности с подтверждением.
 */
async function deleteEntity(type, id, name) {
    if (!confirm(`Вы уверены, что хотите удалить "${name}"? Это действие нельзя отменить.`)) {
        return;
    }

    try {
        if (type === 'group') {
            await GroupsAPI.delete(id);
        } else if (type === 'teacher') {
            await TeachersAPI.delete(id);
        } else if (type === 'room') {
            await RoomsAPI.delete(id);
        } else if (type === 'subject') {
            await SubjectsAPI.delete(id);
        }

        await loadAll();
    } catch (err) {
        alert('Ошибка при удалении: ' + err.message);
    }
}

// ================================================================
//  ТЕМА — делегировано MaterialYou (material3.js)
// ================================================================

/**
 * Переключает тему через MaterialYou.
 */
function toggleTheme() {
    if (typeof MaterialYou !== 'undefined') {
        MaterialYou.toggleTheme();
    }
}

/**
 * Устанавливает тему через MaterialYou.
 */
function setTheme(mode) {
    if (typeof MaterialYou !== 'undefined') {
        MaterialYou.setTheme(mode);
    }
}

// ================================================================
//  УПРАВЛЕНИЕ ОШИБКАМИ
// ================================================================

/**
 * Показывает сообщение об ошибке на странице.
 * Дополнительно показывает Snackbar M3, если ошибка критическая.
 */
function showError(message) {
    const errorEl = document.getElementById('errorMessage');
    errorEl.textContent = message;
    errorEl.classList.remove('hidden');
    // Также показываем M3 Snackbar для обратной связи
    if (typeof MaterialYou !== 'undefined') {
        MaterialYou.showSnackbar(message, { duration: 5000 });
    }
}

/**
 * Скрывает сообщение об ошибке.
 */
function hideError() {
    const errorEl = document.getElementById('errorMessage');
    errorEl.classList.add('hidden');
}

// ================================================================
//  ИНИЦИАЛИЗАЦИЯ ПРИЛОЖЕНИЯ
// ================================================================

/**
 * Главная функция инициализации приложения.
 * Устанавливает обработчики событий и загружает данные.
 */
async function init() {
    console.log('[Schedule] Инициализация...');

    // 1. Тема настраивается через MaterialYou.init() в material3.js
    //    Синхронизируем иконку темы
    const syncThemeIcon = () => {
        const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
        const icon = document.getElementById('md3-theme-icon');
        if (icon) icon.textContent = isDark ? 'light_mode' : 'dark_mode';
        const railIcon = document.getElementById('railThemeIcon');
        if (railIcon) railIcon.textContent = isDark ? 'light_mode' : 'dark_mode';
    };
    syncThemeIcon();
    document.addEventListener('md3-theme-changed', syncThemeIcon);

    // 2. Обработчики панели администратора
    document.getElementById('btnAdminPanel').addEventListener('click', toggleAdminPanel);
    document.getElementById('btnCloseAdmin').addEventListener('click', closeAdminPanel);

    // 3. Обработчики вкладок админки
    document.querySelectorAll('.admin-tabs__tab').forEach(tab => {
        tab.addEventListener('click', () => {
            switchAdminTab(tab.dataset.tab);
        });
    });

    // 4. Обработчики фильтров (select)
    document.getElementById('groupSelect').addEventListener('change', async (e) => {
        state.filterGroupId = e.target.value;
        await loadSchedule();
    });

    document.getElementById('teacherSelect').addEventListener('change', async (e) => {
        state.filterTeacherId = e.target.value;
        await loadSchedule();
    });

    document.getElementById('roomSelect').addEventListener('change', async (e) => {
        state.filterRoomId = e.target.value;
        await loadSchedule();
    });

    // 5. Обработчики переключателей типа недели (M3 Chip)
    document.querySelectorAll('.md3-chip[data-week-type]').forEach(chip => {
        chip.addEventListener('click', async () => {
            document.querySelectorAll('.md3-chip[data-week-type]').forEach(c => c.classList.remove('md3-chip--selected'));
            chip.classList.add('md3-chip--selected');

            state.currentWeekType = chip.dataset.weekType;
            await loadSchedule();
        });
    });

    // 6. Закрытие модального окна по клику на overlay
    document.getElementById('modalOverlay').addEventListener('click', () => {
        ['group', 'teacher', 'room', 'subject'].forEach(closeModal);
    });

    // 7. FAB — быстрое добавление предмета
    document.getElementById('fabAdd').addEventListener('click', () => {
        openModal('subject');
    });

    // 8. Загружаем данные
    await loadAll();

    // 9. Автообновление подсветки текущего времени
    setInterval(() => {
        if (!state.adminOpen) {
            renderSchedule();
        }
    }, 60000);

    console.log('[Schedule] Система расписания инициализирована');
}

// Запускаем приложение после загрузки DOM
document.addEventListener('DOMContentLoaded', init);
