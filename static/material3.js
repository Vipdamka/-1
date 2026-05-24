/**
 * MaterialYou — модуль Material Design 3 для ванильного JavaScript.
 *
 * Предоставляет:
 *  - Ripple effect (волна при клике) для всех .md3-ripple
 *  - Управление темой (светлая/тёмная) с сохранением в localStorage
 *  - Динамические диалоги (Dialog)
 *  - Уведомления (Snackbar)
 *  - Инициализацию текстовых полей (TextField)
 *  - Автоопределение системной темы
 *
 * Использование:
 *   document.addEventListener('DOMContentLoaded', () => {
 *       MaterialYou.init();
 *   });
 */

const MaterialYou = (() => {
    'use strict';

    // ================================================================
    //  ВНУТРЕННЕЕ СОСТОЯНИЕ
    // ================================================================

    /** Текущая тема: 'light' | 'dark' */
    let currentTheme = 'light';

    /** Таймер для авто-скрытия Snackbar */
    let snackbarTimer = null;

    /** DOM-элемент Snackbar (создаётся один раз) */
    let snackbarEl = null;

    /** DOM-элемент scrim (создаётся один раз) */
    let scrimEl = null;

    /** DOM-элемент диалога (создаётся при showDialog) */
    let dialogEl = null;


    // ================================================================
    //  RIPPLE EFFECT
    // ================================================================

    /**
     * Создаёт ripple-эффект в указанной позиции внутри элемента.
     * Добавляет кастомный <span>-элемент с анимацией, который
     * удаляется после завершения анимации.
     *
     * @param {MouseEvent|PointerEvent} event - Событие клика
     * @param {HTMLElement} element - Элемент, в котором показываем ripple
     */
    function createRipple(event, element) {
        const rect = element.getBoundingClientRect();
        const size = Math.max(rect.width, rect.height);

        // Координаты центра ripple относительно элемента
        const x = (event.clientX || event.touches?.[0]?.clientX || rect.left + rect.width / 2) - rect.left - size / 2;
        const y = (event.clientY || event.touches?.[0]?.clientY || rect.top + rect.height / 2) - rect.top - size / 2;

        // Создаём элемент ripple
        const ripple = document.createElement('span');
        ripple.className = 'md3-ripple__effect';
        ripple.style.cssText = `
            position: absolute;
            left: ${x}px;
            top: ${y}px;
            width: ${size}px;
            height: ${size}px;
            border-radius: 50%;
            background: currentColor;
            opacity: 0;
            transform: scale(0);
            pointer-events: none;
            animation: md3-ripple-animation 600ms ease-out forwards;
        `;

        // Вставляем ripple в элемент
        element.appendChild(ripple);

        // Удаляем после завершения анимации
        ripple.addEventListener('animationend', () => {
            ripple.remove();
        });
    }

    /**
     * Обработчик ripple-эффекта.
     * Вызывается при клике на элемент с классом .md3-ripple.
     *
     * @param {Event} event - Событие
     */
    function handleRipple(event) {
        const element = event.currentTarget;
        createRipple(event, element);
    }

    /**
     * Инициализирует ripple-эффект на всех элементах с классом .md3-ripple.
     * Принимает во внимание динамически добавляемые элементы через MutationObserver.
     */
    function initRipple() {
        // Навешиваем обработчики на существующие элементы
        document.querySelectorAll('.md3-ripple:not(.md3-ripple--initialized)').forEach(el => {
            el.classList.add('md3-ripple--initialized');
            el.addEventListener('click', handleRipple);
        });

        // Стиль для ripple-анимации (добавляем один раз)
        if (!document.getElementById('md3-ripple-style')) {
            const style = document.createElement('style');
            style.id = 'md3-ripple-style';
            style.textContent = `
                @keyframes md3-ripple-animation {
                    to {
                        transform: scale(4);
                        opacity: 0.12;
                    }
                }
            `;
            document.head.appendChild(style);
        }
    }


    // ================================================================
    //  УПРАВЛЕНИЕ ТЕМОЙ
    // ================================================================

    /**
     * Определяет системную тему пользователя.
     * @returns {'light'|'dark'}
     */
    function getSystemTheme() {
        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
            return 'dark';
        }
        return 'light';
    }

    /**
     * Устанавливает тему приложения.
     * @param {'light'|'dark'} mode - Режим темы
     */
    function setTheme(mode) {
        currentTheme = mode;
        document.documentElement.setAttribute('data-theme', mode);
        localStorage.setItem('md3-theme', mode);

        // Обновляем состояние switch, если он есть
        const themeSwitch = document.getElementById('md3-theme-switch');
        if (themeSwitch) {
            themeSwitch.checked = mode === 'dark';
        }

        // Обновляем иконку темы, если есть
        const themeIcon = document.getElementById('md3-theme-icon');
        if (themeIcon) {
            themeIcon.textContent = mode === 'light' ? 'dark_mode' : 'light_mode';
        }

        // Вызываем событие смены темы (для кастомной логики)
        document.dispatchEvent(new CustomEvent('md3-theme-changed', { detail: { theme: mode } }));
    }

    /**
     * Переключает тему между светлой и тёмной.
     */
    function toggleTheme() {
        const newTheme = currentTheme === 'light' ? 'dark' : 'light';
        setTheme(newTheme);
    }

    /**
     * Инициализирует переключатель темы.
     */
    function initTheme() {
        // Восстанавливаем сохранённую тему
        const savedTheme = localStorage.getItem('md3-theme');
        if (savedTheme && (savedTheme === 'light' || savedTheme === 'dark')) {
            setTheme(savedTheme);
        } else {
            // Используем системную тему
            setTheme(getSystemTheme());
        }

        // Слушаем изменения системной темы
        window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
            if (!localStorage.getItem('md3-theme')) {
                setTheme(e.matches ? 'dark' : 'light');
            }
        });

        // Обработчик для switch темы
        const themeSwitch = document.getElementById('md3-theme-switch');
        if (themeSwitch) {
            themeSwitch.addEventListener('change', (e) => {
                setTheme(e.target.checked ? 'dark' : 'light');
            });
        }

        // Обработчик для кнопки-иконки
        const themeBtn = document.getElementById('md3-theme-toggle');
        if (themeBtn) {
            themeBtn.addEventListener('click', toggleTheme);
        }
    }


    // ================================================================
    //  SNACKBAR
    // ================================================================

    /**
     * Показывает Snackbar (всплывающее уведомление).
     *
     * @param {string} message - Текст уведомления
     * @param {Object} [options] - Настройки
     * @param {string} [options.actionLabel] - Текст кнопки действия
     * @param {Function} [options.onAction] - Колбэк при нажатии на кнопку
     * @param {number} [options.duration=4000] - Длительность показа в мс
     */
    function showSnackbar(message, options = {}) {
        const {
            actionLabel = null,
            onAction = null,
            duration = 4000
        } = options;

        // Создаём Snackbar при первом вызове
        if (!snackbarEl) {
            snackbarEl = document.createElement('div');
            snackbarEl.className = 'md3-snackbar';
            snackbarEl.id = 'md3-snackbar';
            document.body.appendChild(snackbarEl);
        }

        // Очищаем предыдущий таймер
        if (snackbarTimer) {
            clearTimeout(snackbarTimer);
            snackbarTimer = null;
        }

        // Наполняем контент
        snackbarEl.innerHTML = `
            <span class="md3-snackbar__message">${escapeHtml(message)}</span>
            ${actionLabel ? `<button class="md3-snackbar__action">${escapeHtml(actionLabel)}</button>` : ''}
        `;

        // Обработчик кнопки действия
        const actionBtn = snackbarEl.querySelector('.md3-snackbar__action');
        if (actionBtn && onAction) {
            actionBtn.addEventListener('click', () => {
                onAction();
                hideSnackbar();
            });
        }

        // Показываем
        snackbarEl.classList.add('md3-snackbar--open');

        // Авто-скрытие
        snackbarTimer = setTimeout(() => {
            hideSnackbar();
        }, duration);
    }

    /**
     * Скрывает Snackbar.
     */
    function hideSnackbar() {
        if (snackbarEl) {
            snackbarEl.classList.remove('md3-snackbar--open');
        }
        if (snackbarTimer) {
            clearTimeout(snackbarTimer);
            snackbarTimer = null;
        }
    }


    // ================================================================
    //  DIALOG
    // ================================================================

    /**
     * Показывает модальный диалог.
     *
     * @param {Object} options - Настройки диалога
     * @param {string} options.title - Заголовок
     * @param {string} options.content - HTML-контент
     * @param {Array<{label: string, onClick: Function, variant?: string}>} [options.actions] - Кнопки
     */
    function showDialog(options) {
        const {
            title = '',
            content = '',
            actions = []
        } = options;

        // Создаём scrim, если его нет
        if (!scrimEl) {
            scrimEl = document.createElement('div');
            scrimEl.className = 'md3-dialog-scrim';
            scrimEl.id = 'md3-dialog-scrim';
            scrimEl.addEventListener('click', (e) => {
                // Закрываем при клике вне диалога
                if (e.target === scrimEl) {
                    closeDialog();
                }
            });
            document.body.appendChild(scrimEl);

            // Слушаем Escape для закрытия
            document.addEventListener('keydown', (e) => {
                if (e.key === 'Escape' && scrimEl.classList.contains('md3-dialog-scrim--open')) {
                    closeDialog();
                }
            });
        }

        // Создаём диалог
        if (dialogEl) {
            dialogEl.remove();
        }

        dialogEl = document.createElement('div');
        dialogEl.className = 'md3-dialog';

        const actionsHtml = actions.map((action, index) => `
            <button class="md3-button md3-button--text md3-ripple" data-action-index="${index}">
                ${escapeHtml(action.label)}
            </button>
        `).join('');

        dialogEl.innerHTML = `
            ${title ? `<h3 class="md3-dialog__header">${escapeHtml(title)}</h3>` : ''}
            <div class="md3-dialog__content">${content}</div>
            ${actions.length ? `<div class="md3-dialog__actions">${actionsHtml}</div>` : ''}
        `;

        scrimEl.innerHTML = '';
        scrimEl.appendChild(dialogEl);
        scrimEl.classList.add('md3-dialog-scrim--open');

        // Навешиваем обработчики на кнопки
        dialogEl.querySelectorAll('.md3-dialog__actions .md3-button').forEach(btn => {
            const index = parseInt(btn.dataset.actionIndex);
            const action = actions[index];
            btn.addEventListener('click', () => {
                if (action.onClick) {
                    action.onClick();
                }
                closeDialog();
            });
        });

        // Инициализируем ripple на кнопках диалога
        initRipple();

        // Блокируем скролл body
        document.body.style.overflow = 'hidden';
    }

    /**
     * Закрывает диалог.
     */
    function closeDialog() {
        if (scrimEl) {
            scrimEl.classList.remove('md3-dialog-scrim--open');
        }
        document.body.style.overflow = '';
    }


    // ================================================================
    //  TEXT FIELD
    // ================================================================

    /**
     * Инициализирует текстовое поле M3.
     * Добавляет placeholder для работы CSS-селектора :placeholder-shown.
     *
     * @param {HTMLElement} field - Элемент .md3-text-field
     */
    function initTextField(field) {
        const input = field.querySelector('.md3-text-field__input');
        if (!input) return;

        // Добавляем placeholder (невидимый) для CSS-селектора
        if (!input.hasAttribute('placeholder')) {
            input.setAttribute('placeholder', ' ');
        }
    }

    /**
     * Инициализирует все текстовые поля на странице.
     */
    function initTextFields() {
        document.querySelectorAll('.md3-text-field').forEach(initTextField);
    }


    // ================================================================
    //  SELECT
    // ================================================================

    /**
     * Инициализирует выпадающий список M3.
     *
     * @param {HTMLElement} select - Элемент .md3-select
     */
    function initSelect(select) {
        const nativeSelect = select.querySelector('select');
        if (nativeSelect && !nativeSelect.hasAttribute('data-md3-initialized')) {
            nativeSelect.setAttribute('data-md3-initialized', 'true');
            // Обновляем label при изменении
            nativeSelect.addEventListener('change', () => {
                // CSS сам обрабатывает :focus и [value]
            });
        }
    }

    /**
     * Инициализирует все выпадающие списки на странице.
     */
    function initSelects() {
        document.querySelectorAll('.md3-select').forEach(initSelect);
    }


    // ================================================================
    //  ЭКРАН ЗАГРУЗКИ (Loading)
    // ================================================================

    /**
     * Показывает или скрывает индикатор загрузки.
     * @param {boolean} show - Показать/скрыть
     * @param {string} [message] - Текст загрузки
     */
    function setLoading(show, message = 'Загрузка...') {
        let loader = document.getElementById('md3-loading');
        if (!loader && show) {
            loader = document.createElement('div');
            loader.id = 'md3-loading';
            loader.style.cssText = `
                position: fixed; top: 0; left: 0; right: 0; bottom: 0;
                background: var(--md-sys-color-scrim);
                display: flex; align-items: center; justify-content: center;
                z-index: 3000;
            `;
            loader.innerHTML = `
                <div style="
                    background: var(--md-sys-color-surface-container);
                    padding: 24px 32px;
                    border-radius: var(--md-sys-shape-corner-medium);
                    font: var(--md-sys-typescale-body-large);
                    color: var(--md-sys-color-on-surface);
                    box-shadow: var(--md-sys-elevation-3);
                ">${escapeHtml(message)}</div>
            `;
            document.body.appendChild(loader);
        } else if (loader && !show) {
            loader.remove();
        }
    }


    // ================================================================
    //  ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
    // ================================================================

    /**
     * Экранирует HTML-спецсимволы.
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
    //  ИНИЦИАЛИЗАЦИЯ
    // ================================================================

    /**
     * Главная функция инициализации MaterialYou.
     * Вызывается один раз после загрузки DOM.
     */
    function init() {
        // 1. Настраиваем тему
        initTheme();

        // 2. Инициализируем ripple-эффект
        initRipple();

        // 3. Инициализируем текстовые поля
        initTextFields();

        // 4. Инициализируем выпадающие списки
        initSelects();

        // 5. Наблюдаем за динамически добавляемыми элементами
        const observer = new MutationObserver(() => {
            initRipple();
            initTextFields();
            initSelects();
        });
        observer.observe(document.body, { childList: true, subtree: true });

        // 6. Убираем класс анимации после загрузки
        document.documentElement.classList.remove('md3-pending');
    }


    // ================================================================
    //  ПУБЛИЧНЫЙ API
    // ================================================================

    return {
        init,
        setTheme,
        toggleTheme,
        getTheme: () => currentTheme,
        showSnackbar,
        hideSnackbar,
        showDialog,
        closeDialog,
        setLoading,
        initRipple,
        initTextField,
        initSelect,
        escapeHtml
    };

})();


// Авто-инициализация при загрузке DOM
document.addEventListener('DOMContentLoaded', () => {
    MaterialYou.init();
});
