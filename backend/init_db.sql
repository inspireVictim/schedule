-- =====================================================================
-- ScheduleApp — информационная система автоматизации составления и
-- ведения расписания учебных занятий
-- Сценарий инициализации базы данных SQLite (приведена к 3НФ)
-- =====================================================================

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- ---------------------------------------------------------------------
-- 1. Справочник факультетов
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS faculties (
    faculty_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    short_name        TEXT    NOT NULL UNIQUE,
    full_name         TEXT    NOT NULL,
    dean_full_name    TEXT,
    created_at        TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------
-- 2. Справочник кафедр
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS departments (
    department_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    faculty_id        INTEGER NOT NULL,
    short_name        TEXT    NOT NULL,
    full_name         TEXT    NOT NULL,
    head_full_name    TEXT,
    UNIQUE (faculty_id, short_name),
    FOREIGN KEY (faculty_id) REFERENCES faculties(faculty_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_departments_faculty ON departments(faculty_id);

-- ---------------------------------------------------------------------
-- 3. Справочник специальностей (направлений подготовки)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS specialties (
    specialty_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    faculty_id        INTEGER NOT NULL,
    code              TEXT    NOT NULL UNIQUE,
    name              TEXT    NOT NULL,
    FOREIGN KEY (faculty_id) REFERENCES faculties(faculty_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- ---------------------------------------------------------------------
-- 4. Учебные группы
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS groups (
    group_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    specialty_id      INTEGER NOT NULL,
    name              TEXT    NOT NULL UNIQUE,
    course_number     INTEGER NOT NULL CHECK (course_number BETWEEN 1 AND 6),
    students_count    INTEGER NOT NULL DEFAULT 0 CHECK (students_count >= 0),
    enrollment_year   INTEGER NOT NULL CHECK (enrollment_year >= 2000),
    FOREIGN KEY (specialty_id) REFERENCES specialties(specialty_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_groups_specialty ON groups(specialty_id);

-- ---------------------------------------------------------------------
-- 5. Справочник учебных корпусов
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS buildings (
    building_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name              TEXT    NOT NULL UNIQUE,
    address           TEXT
);

-- ---------------------------------------------------------------------
-- 6. Справочник типов аудиторий
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS room_types (
    room_type_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    code              TEXT    NOT NULL UNIQUE,
    name              TEXT    NOT NULL
);

-- ---------------------------------------------------------------------
-- 7. Аудитории
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS rooms (
    room_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    building_id       INTEGER NOT NULL,
    room_type_id      INTEGER NOT NULL,
    room_number       TEXT    NOT NULL,
    capacity          INTEGER NOT NULL CHECK (capacity > 0),
    has_projector     INTEGER NOT NULL DEFAULT 0 CHECK (has_projector IN (0,1)),
    UNIQUE (building_id, room_number),
    FOREIGN KEY (building_id)  REFERENCES buildings(building_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (room_type_id) REFERENCES room_types(room_type_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_rooms_building ON rooms(building_id);

-- ---------------------------------------------------------------------
-- 8. Справочник учёных званий (должностей) преподавателей
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS academic_titles (
    title_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    short_name        TEXT    NOT NULL UNIQUE,
    full_name         TEXT    NOT NULL
);

-- ---------------------------------------------------------------------
-- 9. Преподаватели
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS teachers (
    teacher_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id     INTEGER NOT NULL,
    title_id          INTEGER NOT NULL,
    last_name         TEXT    NOT NULL,
    first_name        TEXT    NOT NULL,
    middle_name       TEXT,
    email             TEXT    UNIQUE,
    phone             TEXT,
    is_active         INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (title_id)      REFERENCES academic_titles(title_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_teachers_department ON teachers(department_id);
CREATE INDEX IF NOT EXISTS idx_teachers_last_name  ON teachers(last_name);

-- ---------------------------------------------------------------------
-- 10. Дисциплины (учебные предметы)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS subjects (
    subject_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id     INTEGER NOT NULL,
    code              TEXT    NOT NULL UNIQUE,
    name              TEXT    NOT NULL,
    total_hours       INTEGER NOT NULL DEFAULT 0 CHECK (total_hours >= 0),
    lecture_hours     INTEGER NOT NULL DEFAULT 0 CHECK (lecture_hours >= 0),
    practice_hours    INTEGER NOT NULL DEFAULT 0 CHECK (practice_hours >= 0),
    lab_hours         INTEGER NOT NULL DEFAULT 0 CHECK (lab_hours >= 0),
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- ---------------------------------------------------------------------
-- 11. Ассоциативная таблица «преподаватель — дисциплина»
--     (один преподаватель может вести несколько дисциплин,
--      одну дисциплину могут вести несколько преподавателей)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS teacher_subjects (
    teacher_subject_id INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_id        INTEGER NOT NULL,
    subject_id        INTEGER NOT NULL,
    UNIQUE (teacher_id, subject_id),
    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id)
        ON UPDATE CASCADE ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- 12. Справочник типов занятий (лекция, практика, лабораторная и т. д.)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS lesson_types (
    lesson_type_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    code              TEXT    NOT NULL UNIQUE,
    name              TEXT    NOT NULL,
    color_hex         TEXT    NOT NULL DEFAULT '#3F51B5'
);

-- ---------------------------------------------------------------------
-- 13. Справочник дней недели
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS weekdays (
    weekday_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    sort_order        INTEGER NOT NULL UNIQUE CHECK (sort_order BETWEEN 1 AND 7),
    short_name        TEXT    NOT NULL UNIQUE,
    full_name         TEXT    NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- 14. Справочник учебных пар (временных слотов)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS time_slots (
    slot_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_number       INTEGER NOT NULL UNIQUE CHECK (slot_number BETWEEN 1 AND 8),
    start_time        TEXT    NOT NULL,
    end_time          TEXT    NOT NULL,
    CHECK (start_time < end_time)
);

-- ---------------------------------------------------------------------
-- 15. Справочник чётности недели (чётная/нечётная/обе)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS week_parity (
    parity_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    code              TEXT    NOT NULL UNIQUE,
    name              TEXT    NOT NULL
);

-- ---------------------------------------------------------------------
-- 16. Справочник учебных семестров
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS semesters (
    semester_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name              TEXT    NOT NULL UNIQUE,
    start_date        TEXT    NOT NULL,
    end_date          TEXT    NOT NULL,
    is_active         INTEGER NOT NULL DEFAULT 0 CHECK (is_active IN (0,1)),
    CHECK (start_date < end_date)
);

-- ---------------------------------------------------------------------
-- 17. Центральная таблица — записи расписания
--     Каждая строка соответствует одному учебному занятию в сетке
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS schedule_entries (
    entry_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    semester_id       INTEGER NOT NULL,
    group_id          INTEGER NOT NULL,
    subject_id        INTEGER NOT NULL,
    teacher_id        INTEGER NOT NULL,
    room_id           INTEGER NOT NULL,
    lesson_type_id    INTEGER NOT NULL,
    weekday_id        INTEGER NOT NULL,
    slot_id           INTEGER NOT NULL,
    parity_id         INTEGER NOT NULL,
    subgroup          INTEGER NOT NULL DEFAULT 0 CHECK (subgroup IN (0,1,2)),
    comment           TEXT,
    created_at        TEXT    NOT NULL DEFAULT (datetime('now')),
    -- Ограничения уникальности предотвращают «накладки»:
    -- одна группа не может присутствовать в двух местах одновременно
    UNIQUE (semester_id, group_id,   weekday_id, slot_id, parity_id, subgroup),
    -- один преподаватель не может вести два занятия в одно и то же время
    UNIQUE (semester_id, teacher_id, weekday_id, slot_id, parity_id),
    -- одна аудитория не может быть занята двумя занятиями одновременно
    UNIQUE (semester_id, room_id,    weekday_id, slot_id, parity_id),
    FOREIGN KEY (semester_id)    REFERENCES semesters(semester_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (group_id)       REFERENCES groups(group_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (subject_id)     REFERENCES subjects(subject_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (teacher_id)     REFERENCES teachers(teacher_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (room_id)        REFERENCES rooms(room_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (lesson_type_id) REFERENCES lesson_types(lesson_type_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (weekday_id)     REFERENCES weekdays(weekday_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (slot_id)        REFERENCES time_slots(slot_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (parity_id)      REFERENCES week_parity(parity_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_schedule_group   ON schedule_entries(group_id);
CREATE INDEX IF NOT EXISTS idx_schedule_teacher ON schedule_entries(teacher_id);
CREATE INDEX IF NOT EXISTS idx_schedule_room    ON schedule_entries(room_id);
CREATE INDEX IF NOT EXISTS idx_schedule_lookup
    ON schedule_entries(semester_id, weekday_id, slot_id, parity_id);

-- ---------------------------------------------------------------------
-- 18. Учётные записи пользователей системы (администратор/диспетчер)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    user_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    login             TEXT    NOT NULL UNIQUE,
    password_hash     TEXT    NOT NULL,
    full_name         TEXT    NOT NULL,
    role              TEXT    NOT NULL CHECK (role IN ('admin','dispatcher','viewer')),
    is_active         INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    created_at        TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------
-- 19. Журнал действий пользователей (аудит изменений расписания)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS action_logs (
    log_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER,
    action            TEXT    NOT NULL,
    entity            TEXT    NOT NULL,
    entity_id         INTEGER,
    details           TEXT,
    created_at        TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON UPDATE CASCADE ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_logs_entity ON action_logs(entity, entity_id);
