/* =========================================================================
   Построение визуальной сетки расписания на CSS Grid.
   Поддерживает три режима: по группе, по преподавателю, по аудитории.
   ========================================================================= */

const Schedule = (() => {
    let currentEntries = [];

    function activeSemesterId() {
        const sem = Reference.cache.semesters.find((s) => s.is_active === 1);
        return sem ? sem.semester_id : Reference.cache.semesters[0]?.semester_id;
    }

    async function reload() {
        const semesterId = activeSemesterId();
        if (!semesterId) return;

        const mode = document.getElementById('schedule-mode').value;
        const targetId = Number(document.getElementById('schedule-target').value);
        if (!targetId) {
            currentEntries = [];
            render();
            return;
        }
        const params = { semester_id: semesterId };
        if (mode === 'group') params.group_id = targetId;
        if (mode === 'teacher') params.teacher_id = targetId;
        if (mode === 'room') params.room_id = targetId;

        currentEntries = await API.listScheduleEntries(params);
        render();
    }

    function refillTargetSelect() {
        const mode = document.getElementById('schedule-mode').value;
        const select = document.getElementById('schedule-target');
        const label = document.getElementById('schedule-target-label');

        UI.clearChildren(select);
        if (mode === 'group') {
            label.textContent = 'Группа';
            Reference.cache.groups.forEach((g) => {
                select.appendChild(UI.option(g.group_id, g.name));
            });
        } else if (mode === 'teacher') {
            label.textContent = 'Преподаватель';
            Reference.cache.teachers.forEach((t) => {
                select.appendChild(UI.option(t.teacher_id, t.short_name));
            });
        } else {
            label.textContent = 'Аудитория';
            Reference.cache.rooms.forEach((r) => {
                select.appendChild(UI.option(
                    r.room_id, `${r.room_number} (${r.building_name})`
                ));
            });
        }
    }

    function render() {
        const grid = document.getElementById('schedule-grid');
        UI.clearChildren(grid);

        const weekdays = Reference.cache.weekdays;
        const slots = Reference.cache.timeSlots;

        // Шапка: пустая ячейка + дни недели
        grid.appendChild(headerCell(''));
        weekdays.forEach((w) => grid.appendChild(headerCell(w.full_name)));

        slots.forEach((slot) => {
            // Левая колонка — время пары
            const timeCell = document.createElement('div');
            timeCell.className = 'grid-cell-time';
            timeCell.innerHTML = `
                <strong>${slot.slot_number}</strong>
                ${slot.start_time}<br>${slot.end_time}
            `;
            grid.appendChild(timeCell);

            // Ячейки по дням недели
            weekdays.forEach((w) => {
                const cell = document.createElement('div');
                cell.className = 'grid-cell';
                const lessons = currentEntries.filter(
                    (e) => e.weekday_id === w.weekday_id && e.slot_id === slot.slot_id
                );
                lessons.forEach((lesson) => cell.appendChild(lessonCard(lesson)));
                grid.appendChild(cell);
            });
        });
    }

    function headerCell(text) {
        const div = document.createElement('div');
        div.className = 'grid-cell-header';
        div.textContent = text;
        return div;
    }

    function lessonCard(lesson) {
        const div = document.createElement('div');
        div.className = 'lesson-card';
        div.style.setProperty('--c', lesson.color_hex);

        const parity = lesson.parity_code === 'any'
            ? ''
            : ` · ${lesson.parity_code === 'odd' ? 'нечёт.' : 'чёт.'}`;

        div.innerHTML = `
            <button class="lesson-delete" data-del-entry="${lesson.entry_id}"
                    data-requires-edit-schedule title="Удалить">×</button>
            <div class="lesson-subject">${lesson.subject_name}</div>
            <div class="lesson-meta">${lesson.teacher_name}</div>
            <div class="lesson-meta">
                ауд. ${lesson.room_number} · ${lesson.building_name}${parity}
            </div>
            <div class="lesson-meta">гр. ${lesson.group_name}</div>
            <span class="lesson-type-badge">${lesson.lesson_type_name}</span>
        `;
        return div;
    }

    return { reload, refillTargetSelect };
})();
