/* =========================================================================
   API-клиент. Все запросы к backend идут через Fetch API.
   Токен сохраняется в localStorage и автоматически добавляется в заголовки.
   ========================================================================= */

const API = (() => {
    const BASE = (() => {
        // Если страница открыта через file://, обращаемся к серверу напрямую
        if (location.protocol === 'file:') return 'http://127.0.0.1:8000';
        return '';
    })();

    const TOKEN_KEY = 'scheduleapp.token';
    const USER_KEY = 'scheduleapp.user';

    function setToken(token, user) {
        localStorage.setItem(TOKEN_KEY, token);
        localStorage.setItem(USER_KEY, JSON.stringify(user));
    }

    function getToken() { return localStorage.getItem(TOKEN_KEY); }
    function getUser()  {
        const raw = localStorage.getItem(USER_KEY);
        return raw ? JSON.parse(raw) : null;
    }
    function clear() {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
    }

    async function request(path, options = {}) {
        const headers = Object.assign(
            { 'Content-Type': 'application/json' },
            options.headers || {}
        );
        const token = getToken();
        if (token) headers['Authorization'] = `Bearer ${token}`;

        const response = await fetch(BASE + path, {
            method: options.method || 'GET',
            headers,
            body: options.body ? JSON.stringify(options.body) : undefined,
        });

        if (response.status === 204) return null;

        let payload = null;
        const ct = response.headers.get('content-type') || '';
        if (ct.includes('application/json')) {
            payload = await response.json();
        } else {
            payload = await response.text();
        }

        if (!response.ok) {
            const err = new Error(
                (payload && payload.detail && payload.detail.message)
                || (typeof payload?.detail === 'string' ? payload.detail : null)
                || `Ошибка HTTP ${response.status}`
            );
            err.status = response.status;
            err.payload = payload;
            throw err;
        }

        return payload;
    }

    return {
        // Аутентификация
        login: (login, password) =>
            request('/api/auth/login', {
                method: 'POST',
                body: { login, password },
            }),
        setToken, getToken, getUser, clear,

        // Справочники
        listFaculties:   () => request('/api/faculties'),
        createFaculty:   (b) => request('/api/faculties',
                                        { method: 'POST', body: b }),
        deleteFaculty:   (id) => request(`/api/faculties/${id}`,
                                         { method: 'DELETE' }),

        listDepartments: () => request('/api/departments'),
        createDepartment: (b) => request('/api/departments',
                                         { method: 'POST', body: b }),
        deleteDepartment: (id) => request(`/api/departments/${id}`,
                                          { method: 'DELETE' }),

        listSpecialties: () => request('/api/specialties'),
        createSpecialty: (b) => request('/api/specialties',
                                        { method: 'POST', body: b }),

        listGroups: () => request('/api/groups'),
        createGroup: (b) => request('/api/groups',
                                    { method: 'POST', body: b }),
        deleteGroup: (id) => request(`/api/groups/${id}`,
                                     { method: 'DELETE' }),

        listBuildings: () => request('/api/buildings'),
        createBuilding: (b) => request('/api/buildings',
                                       { method: 'POST', body: b }),

        listRoomTypes: () => request('/api/room-types'),
        listRooms: () => request('/api/rooms'),
        createRoom: (b) => request('/api/rooms',
                                   { method: 'POST', body: b }),
        deleteRoom: (id) => request(`/api/rooms/${id}`,
                                    { method: 'DELETE' }),

        listTitles: () => request('/api/academic-titles'),
        listTeachers: () => request('/api/teachers'),
        createTeacher: (b) => request('/api/teachers',
                                      { method: 'POST', body: b }),
        deleteTeacher: (id) => request(`/api/teachers/${id}`,
                                       { method: 'DELETE' }),

        listSubjects: () => request('/api/subjects'),
        createSubject: (b) => request('/api/subjects',
                                      { method: 'POST', body: b }),
        deleteSubject: (id) => request(`/api/subjects/${id}`,
                                       { method: 'DELETE' }),

        listLessonTypes: () => request('/api/lesson-types'),
        listWeekdays: () => request('/api/weekdays'),
        listTimeSlots: () => request('/api/time-slots'),
        listParities: () => request('/api/week-parities'),
        listSemesters: () => request('/api/semesters'),

        // Расписание
        listScheduleEntries: (params) => {
            const query = new URLSearchParams(params).toString();
            return request(`/api/schedule/entries?${query}`);
        },
        createScheduleEntry: (b) => request('/api/schedule/entries',
                                            { method: 'POST', body: b }),
        deleteScheduleEntry: (id) => request(`/api/schedule/entries/${id}`,
                                              { method: 'DELETE' }),
    };
})();
