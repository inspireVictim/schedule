/* =========================================================================
   Точка входа dashboard: связывание всех модулей и навешивание обработчиков.
   ========================================================================= */

document.addEventListener('DOMContentLoaded', async () => {
    // Защита маршрута: без токена — на страницу входа
    if (!API.getToken()) {
        location.href = '/';
        return;
    }

    const user = API.getUser();
    if (user) {
        document.getElementById('user-name').textContent =
            `${user.full_name} (${user.role})`;
        // Класс на body управляет видимостью элементов редактирования (CSS)
        document.body.classList.add('role-' + user.role);
    }

    // ===================== Навигация по разделам =====================
    document.getElementById('main-nav').addEventListener('click', (e) => {
        const btn = e.target.closest('.nav-item');
        if (!btn) return;
        UI.switchView(btn.dataset.view);
    });

    // ===================== Выход =====================
    document.getElementById('logout-btn').addEventListener('click', () => {
        API.clear();
        location.href = '/';
    });

    // ===================== Открытие модалок =====================
    document.body.addEventListener('click', (e) => {
        const opener = e.target.closest('[data-modal]');
        if (opener) UI.openModal(opener.dataset.modal);

        const closer = e.target.closest('[data-close]');
        if (closer) UI.closeModal();
    });

    document.getElementById('modal-overlay').addEventListener('click', (e) => {
        if (e.target.id === 'modal-overlay') UI.closeModal();
    });

    // ===================== Добавление занятия в сетку =====================
    document.getElementById('add-entry-btn').addEventListener('click', async () => {
        // Если кэш пустой (быстрый клик до завершения загрузки) — подгрузим
        if (Reference.cache.groups.length === 0) {
            try {
                await Reference.reloadAll();
            } catch (err) {
                UI.toast('Не удалось загрузить справочники: ' + err.message, 'error');
                return;
            }
        }
        Reference.fillModalSelects();
        UI.openModal('modal-entry');
    });

    document.getElementById('entry-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const errorBox = document.getElementById('entry-error');
        errorBox.hidden = true;

        const payload = UI.readForm(e.target);
        const semId = Reference.cache.semesters.find((s) => s.is_active === 1)
            ?.semester_id || Reference.cache.semesters[0]?.semester_id;
        payload.semester_id = semId;

        try {
            await API.createScheduleEntry(payload);
            UI.closeModal();
            UI.toast('Занятие добавлено в сетку', 'success');
            e.target.reset();
            await Schedule.reload();
        } catch (err) {
            // Формируем читаемое описание конфликтов
            if (err.payload?.detail?.conflicts) {
                const lines = err.payload.detail.conflicts
                    .map((c) => '• ' + c.message)
                    .join('\n');
                errorBox.textContent = 'Обнаружен конфликт расписания:\n' + lines;
                errorBox.style.whiteSpace = 'pre-line';
            } else {
                errorBox.textContent = err.message || 'Ошибка сохранения';
            }
            errorBox.hidden = false;
        }
    });

    // ===================== Универсальный обработчик справочных форм =====================
    const entityHandlers = {
        group:      (body) => API.createGroup(body),
        teacher:    (body) => API.createTeacher(body),
        subject:    (body) => API.createSubject(body),
        room:       (body) => API.createRoom(body),
        faculty:    (body) => API.createFaculty(body),
        department: (body) => API.createDepartment(body),
        specialty:  (body) => API.createSpecialty(body),
    };

    document.body.addEventListener('submit', async (e) => {
        const form = e.target;
        const entity = form.dataset.entity;
        if (!entity || !entityHandlers[entity]) return;
        e.preventDefault();
        try {
            await entityHandlers[entity](UI.readForm(form));
            UI.closeModal();
            UI.toast('Запись сохранена', 'success');
            form.reset();
            await Reference.reloadAll();
            Schedule.refillTargetSelect();
            await Schedule.reload();
        } catch (err) {
            UI.toast(err.message || 'Ошибка сохранения', 'error');
        }
    });

    // ===================== Универсальные удаления (delegation) =====================
    document.body.addEventListener('click', async (e) => {
        const handlers = [
            ['data-del-group', API.deleteGroup, 'Удалить группу?'],
            ['data-del-teacher', API.deleteTeacher, 'Удалить преподавателя?'],
            ['data-del-subject', API.deleteSubject, 'Удалить дисциплину?'],
            ['data-del-room', API.deleteRoom, 'Удалить аудиторию?'],
            ['data-del-faculty', API.deleteFaculty, 'Удалить факультет?'],
            ['data-del-department', API.deleteDepartment, 'Удалить кафедру?'],
            ['data-del-entry', API.deleteScheduleEntry, 'Удалить занятие?'],
        ];
        for (const [attr, fn, prompt] of handlers) {
            const btn = e.target.closest(`[${attr}]`);
            if (!btn) continue;
            if (!confirm(prompt)) return;
            try {
                await fn(Number(btn.getAttribute(attr)));
                UI.toast('Удалено', 'success');
                if (attr === 'data-del-entry') {
                    await Schedule.reload();
                } else {
                    await Reference.reloadAll();
                    Schedule.refillTargetSelect();
                    await Schedule.reload();
                }
            } catch (err) {
                UI.toast(err.message || 'Не удалось удалить', 'error');
            }
            return;
        }
    });

    // ===================== Управление сеткой расписания =====================
    document.getElementById('schedule-mode').addEventListener('change', async () => {
        Schedule.refillTargetSelect();
        await Schedule.reload();
    });
    document.getElementById('schedule-target').addEventListener('change',
        () => Schedule.reload());

    // ===================== Начальная загрузка =====================
    try {
        await Reference.reloadAll();
        Schedule.refillTargetSelect();
        await Schedule.reload();
    } catch (err) {
        if (err.status === 401) {
            API.clear();
            location.href = '/';
            return;
        }
        UI.toast('Не удалось загрузить данные: ' + err.message, 'error');
    }
});
