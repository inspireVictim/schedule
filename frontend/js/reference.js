/* =========================================================================
   Управление справочными разделами: группы, преподаватели, дисциплины,
   аудитории, факультеты, кафедры, специальности.
   ========================================================================= */

const Reference = (() => {
    // Кэш справочников — обновляется после любой записи
    const cache = {
        faculties: [], departments: [], specialties: [],
        groups: [], buildings: [], roomTypes: [], rooms: [],
        titles: [], teachers: [], subjects: [],
        lessonTypes: [], weekdays: [], timeSlots: [], parities: [], semesters: [],
    };

    async function reloadAll() {
        [
            cache.faculties, cache.departments, cache.specialties,
            cache.groups, cache.buildings, cache.roomTypes, cache.rooms,
            cache.titles, cache.teachers, cache.subjects,
            cache.lessonTypes, cache.weekdays, cache.timeSlots,
            cache.parities, cache.semesters,
        ] = await Promise.all([
            API.listFaculties(), API.listDepartments(), API.listSpecialties(),
            API.listGroups(), API.listBuildings(), API.listRoomTypes(),
            API.listRooms(), API.listTitles(), API.listTeachers(),
            API.listSubjects(), API.listLessonTypes(), API.listWeekdays(),
            API.listTimeSlots(), API.listParities(), API.listSemesters(),
        ]);
        renderAll();
    }

    // ===================== Рендер таблиц =====================
    function renderAll() {
        renderGroups();
        renderTeachers();
        renderSubjects();
        renderRooms();
        renderStructure();
    }

    function renderGroups() {
        const tbody = document.getElementById('groups-tbody');
        UI.clearChildren(tbody);
        cache.groups.forEach((g) => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${g.name}</strong></td>
                <td>${g.course_number} курс</td>
                <td>${g.students_count}</td>
                <td>${g.specialty_code} — ${g.specialty_name}</td>
                <td>${g.faculty_short_name}</td>
                <td><button class="btn btn-danger" data-del-group="${g.group_id}">Удалить</button></td>
            `;
            tbody.appendChild(tr);
        });
    }

    function renderTeachers() {
        const tbody = document.getElementById('teachers-tbody');
        UI.clearChildren(tbody);
        cache.teachers.forEach((t) => {
            const tr = document.createElement('tr');
            const fio = `${t.last_name} ${t.first_name}${t.middle_name ? ' ' + t.middle_name : ''}`;
            tr.innerHTML = `
                <td><strong>${fio}</strong></td>
                <td>${t.title_short_name}</td>
                <td>${t.department_short_name}</td>
                <td>${t.email || '—'}</td>
                <td><button class="btn btn-danger" data-del-teacher="${t.teacher_id}">Удалить</button></td>
            `;
            tbody.appendChild(tr);
        });
    }

    function renderSubjects() {
        const tbody = document.getElementById('subjects-tbody');
        UI.clearChildren(tbody);
        cache.subjects.forEach((s) => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${s.code}</td>
                <td><strong>${s.name}</strong></td>
                <td>${s.department_short_name}</td>
                <td>${s.total_hours}</td>
                <td>${s.lecture_hours}</td>
                <td>${s.practice_hours}</td>
                <td>${s.lab_hours}</td>
                <td><button class="btn btn-danger" data-del-subject="${s.subject_id}">Удалить</button></td>
            `;
            tbody.appendChild(tr);
        });
    }

    function renderRooms() {
        const tbody = document.getElementById('rooms-tbody');
        UI.clearChildren(tbody);
        cache.rooms.forEach((r) => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${r.building_name}</td>
                <td><strong>${r.room_number}</strong></td>
                <td>${r.room_type_name}</td>
                <td>${r.capacity}</td>
                <td>${r.has_projector ? 'Да' : 'Нет'}</td>
                <td><button class="btn btn-danger" data-del-room="${r.room_id}">Удалить</button></td>
            `;
            tbody.appendChild(tr);
        });
    }

    function renderStructure() {
        const facList = document.getElementById('faculties-list');
        UI.clearChildren(facList);
        cache.faculties.forEach((f) => {
            const li = document.createElement('li');
            li.innerHTML = `
                <div>
                    <strong>${f.short_name}</strong>
                    <small>${f.full_name}</small>
                </div>
                <button class="btn btn-danger" data-del-faculty="${f.faculty_id}">×</button>
            `;
            facList.appendChild(li);
        });

        const deptList = document.getElementById('departments-list');
        UI.clearChildren(deptList);
        cache.departments.forEach((d) => {
            const li = document.createElement('li');
            li.innerHTML = `
                <div>
                    <strong>${d.short_name}</strong> (${d.faculty_short_name})
                    <small>${d.full_name}</small>
                </div>
                <button class="btn btn-danger" data-del-department="${d.department_id}">×</button>
            `;
            deptList.appendChild(li);
        });

        const spList = document.getElementById('specialties-list');
        UI.clearChildren(spList);
        cache.specialties.forEach((s) => {
            const li = document.createElement('li');
            li.innerHTML = `
                <div>
                    <strong>${s.code}</strong>
                    <small>${s.name} · ${s.faculty_short_name}</small>
                </div>
            `;
            spList.appendChild(li);
        });
    }

    // ===================== Заполнение select-ов в модалках =====================
    // Безопасное заполнение: молча пропускает отсутствующие селекты и
    // ошибки в labelFn, чтобы один проблемный селект не блокировал остальные.
    function safeFill(selector, items, valueKey, labelFn) {
        const select = document.querySelector(selector);
        if (!select) {
            console.warn('Selector not found:', selector);
            return;
        }
        try {
            UI.fillSelect(select, items || [], valueKey, labelFn);
        } catch (err) {
            console.error('fillSelect failed for', selector, err);
        }
    }

    function fillModalSelects() {
        // Группа
        safeFill('#modal-group select[name="specialty_id"]',
                 cache.specialties, 'specialty_id',
                 (s) => `${s.code} — ${s.name}`);

        // Преподаватель
        safeFill('#modal-teacher select[name="department_id"]',
                 cache.departments, 'department_id',
                 (d) => `${d.short_name} (${d.faculty_short_name})`);
        safeFill('#modal-teacher select[name="title_id"]',
                 cache.titles, 'title_id', (t) => t.full_name);

        // Дисциплина
        safeFill('#modal-subject select[name="department_id"]',
                 cache.departments, 'department_id',
                 (d) => `${d.short_name} (${d.faculty_short_name})`);

        // Аудитория
        safeFill('#modal-room select[name="building_id"]',
                 cache.buildings, 'building_id', (b) => b.name);
        safeFill('#modal-room select[name="room_type_id"]',
                 cache.roomTypes, 'room_type_id', (t) => t.name);

        // Кафедра / специальность
        safeFill('#modal-department select[name="faculty_id"]',
                 cache.faculties, 'faculty_id',
                 (f) => `${f.short_name} — ${f.full_name}`);
        safeFill('#modal-specialty select[name="faculty_id"]',
                 cache.faculties, 'faculty_id',
                 (f) => `${f.short_name} — ${f.full_name}`);

        // Форма записи расписания
        safeFill('#modal-entry select[name="group_id"]',
                 cache.groups, 'group_id', (g) => g.name);
        safeFill('#modal-entry select[name="subject_id"]',
                 cache.subjects, 'subject_id',
                 (s) => `${s.name} (${s.code})`);
        safeFill('#modal-entry select[name="teacher_id"]',
                 cache.teachers, 'teacher_id',
                 (t) => t.short_name || t.last_name);
        safeFill('#modal-entry select[name="lesson_type_id"]',
                 cache.lessonTypes, 'lesson_type_id', (t) => t.name);
        safeFill('#modal-entry select[name="room_id"]',
                 cache.rooms, 'room_id',
                 (r) => `${r.room_number} — ${r.building_name}`);
        safeFill('#modal-entry select[name="weekday_id"]',
                 cache.weekdays, 'weekday_id', (w) => w.full_name);
        safeFill('#modal-entry select[name="slot_id"]',
                 cache.timeSlots, 'slot_id',
                 (s) => `${s.slot_number}-я (${s.start_time}–${s.end_time})`);
        safeFill('#modal-entry select[name="parity_id"]',
                 cache.parities, 'parity_id', (p) => p.name);
    }

    return { reloadAll, renderAll, fillModalSelects, cache };
})();
