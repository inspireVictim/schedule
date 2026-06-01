"""ScheduleApp — модуль работы с базой данных SQLite.

Содержит функции инициализации схемы, заполнения базовыми справочниками
и фабрику подключений с активированной поддержкой внешних ключей.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "schedule.db"
SCHEMA_PATH = BASE_DIR / "init_db.sql"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_cursor() -> Iterator[sqlite3.Cursor]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_schema() -> None:
    """Создание всех таблиц по сценарию init_db.sql."""
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with db_cursor() as cur:
        cur.executescript(sql)


def seed_data() -> None:
    """Заполнение базовыми справочными значениями (idempotent)."""
    with db_cursor() as cur:
        # Дни недели
        weekdays = [
            (1, "Пн", "Понедельник"),
            (2, "Вт", "Вторник"),
            (3, "Ср", "Среда"),
            (4, "Чт", "Четверг"),
            (5, "Пт", "Пятница"),
            (6, "Сб", "Суббота"),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO weekdays(sort_order, short_name, full_name) "
            "VALUES (?, ?, ?)",
            weekdays,
        )

        # Учебные пары (звонковая сетка)
        time_slots = [
            (1, "08:30", "09:50"),
            (2, "10:00", "11:20"),
            (3, "11:30", "12:50"),
            (4, "13:30", "14:50"),
            (5, "15:00", "16:20"),
            (6, "16:30", "17:50"),
            (7, "18:00", "19:20"),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO time_slots(slot_number, start_time, end_time) "
            "VALUES (?, ?, ?)",
            time_slots,
        )

        # Чётность недели
        parities = [
            ("any", "Еженедельно"),
            ("odd", "Нечётная"),
            ("even", "Чётная"),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO week_parity(code, name) VALUES (?, ?)",
            parities,
        )

        # Типы занятий
        lesson_types = [
            ("lecture", "Лекция", "#3F51B5"),
            ("practice", "Практическое занятие", "#FF9800"),
            ("lab", "Лабораторная работа", "#4CAF50"),
            ("seminar", "Семинар", "#9C27B0"),
            ("exam", "Экзамен", "#F44336"),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO lesson_types(code, name, color_hex) "
            "VALUES (?, ?, ?)",
            lesson_types,
        )

        # Типы аудиторий
        room_types = [
            ("lecture_hall", "Лекционная аудитория"),
            ("seminar_room", "Семинарская аудитория"),
            ("computer_lab", "Компьютерный класс"),
            ("laboratory", "Лаборатория"),
            ("gym", "Спортивный зал"),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO room_types(code, name) VALUES (?, ?)",
            room_types,
        )

        # Учёные звания
        titles = [
            ("проф.", "Профессор"),
            ("доц.", "Доцент"),
            ("ст. преп.", "Старший преподаватель"),
            ("преп.", "Преподаватель"),
            ("асс.", "Ассистент"),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO academic_titles(short_name, full_name) "
            "VALUES (?, ?)",
            titles,
        )

        # Текущий семестр
        cur.execute(
            "INSERT OR IGNORE INTO semesters(name, start_date, end_date, is_active) "
            "VALUES (?, ?, ?, ?)",
            ("Осенний семестр 2025/2026", "2025-09-01", "2026-01-25", 1),
        )

        # Учётные записи всех ролей (admin / dispatcher / viewer)
        from .auth import hash_password

        users = [
            ("admin",      hash_password("admin123"),  "Администратор системы",         "admin"),
            ("dispatcher", hash_password("disp123"),   "Диспетчер учебного управления", "dispatcher"),
            ("viewer",     hash_password("viewer123"), "Наблюдатель (только чтение)",   "viewer"),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO users(login, password_hash, full_name, role) "
            "VALUES (?, ?, ?, ?)",
            users,
        )


def seed_demo_data() -> None:
    """Расширенные демонстрационные данные.

    Создаются 2 факультета, 5 кафедр, 4 специальности, 6 групп,
    2 корпуса, 10 аудиторий, 8 преподавателей, 10 дисциплин
    и готовое расписание на неделю для трёх групп.
    """
    with db_cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM faculties")
        if cur.fetchone()["n"] > 0:
            return

        # ---------------- Факультеты ----------------
        cur.executemany(
            "INSERT INTO faculties(short_name, full_name, dean_full_name) "
            "VALUES (?, ?, ?)",
            [
                ("ФИТ", "Факультет информационных технологий", "Алиев А. А."),
                ("ЭФ",  "Экономический факультет",             "Каримов К. К."),
            ],
        )
        cur.execute("SELECT faculty_id, short_name FROM faculties")
        faculties = {r["short_name"]: r["faculty_id"] for r in cur.fetchall()}

        # ---------------- Кафедры ----------------
        cur.executemany(
            "INSERT INTO departments(faculty_id, short_name, full_name, head_full_name) "
            "VALUES (?, ?, ?, ?)",
            [
                (faculties["ФИТ"], "ПИ",  "Кафедра программной инженерии",     "Бакиев Б. Б."),
                (faculties["ФИТ"], "ВТ",  "Кафедра вычислительной техники",    "Сариев С. С."),
                (faculties["ФИТ"], "ИБ",  "Кафедра информационной безопасности","Назаров Н. Н."),
                (faculties["ЭФ"],  "ФиК", "Кафедра финансов и кредита",        "Усенов У. У."),
                (faculties["ЭФ"],  "МиМ", "Кафедра менеджмента и маркетинга",  "Орозов О. О."),
            ],
        )
        cur.execute("SELECT department_id, short_name FROM departments")
        depts = {r["short_name"]: r["department_id"] for r in cur.fetchall()}

        # ---------------- Специальности ----------------
        cur.executemany(
            "INSERT INTO specialties(faculty_id, code, name) VALUES (?, ?, ?)",
            [
                (faculties["ФИТ"], "710200", "Программная инженерия"),
                (faculties["ФИТ"], "710100", "Информатика и вычислительная техника"),
                (faculties["ЭФ"],  "580100", "Экономика"),
                (faculties["ЭФ"],  "580200", "Менеджмент"),
            ],
        )
        cur.execute("SELECT specialty_id, code FROM specialties")
        specs = {r["code"]: r["specialty_id"] for r in cur.fetchall()}

        # ---------------- Группы ----------------
        cur.executemany(
            "INSERT INTO groups(specialty_id, name, course_number, "
            "students_count, enrollment_year) VALUES (?, ?, ?, ?, ?)",
            [
                (specs["710200"], "ПИ-22-1", 3, 24, 2022),
                (specs["710200"], "ПИ-22-2", 3, 22, 2022),
                (specs["710200"], "ПИ-23-1", 2, 26, 2023),
                (specs["710100"], "ИВТ-22-1", 3, 20, 2022),
                (specs["580100"], "ЭК-23-1",  2, 28, 2023),
                (specs["580200"], "МН-23-1",  2, 25, 2023),
            ],
        )
        cur.execute("SELECT group_id, name FROM groups")
        groups = {r["name"]: r["group_id"] for r in cur.fetchall()}

        # ---------------- Корпуса и аудитории ----------------
        cur.executemany(
            "INSERT INTO buildings(name, address) VALUES (?, ?)",
            [
                ("Главный корпус",  "г. Бишкек, пр. Чуй, 265"),
                ("Корпус Б",        "г. Бишкек, ул. Боконбаева, 110"),
            ],
        )
        cur.execute("SELECT building_id, name FROM buildings")
        buildings = {r["name"]: r["building_id"] for r in cur.fetchall()}

        cur.execute("SELECT room_type_id, code FROM room_types")
        rt = {r["code"]: r["room_type_id"] for r in cur.fetchall()}

        cur.executemany(
            "INSERT INTO rooms(building_id, room_type_id, room_number, "
            "capacity, has_projector) VALUES (?, ?, ?, ?, ?)",
            [
                (buildings["Главный корпус"], rt["lecture_hall"], "101", 120, 1),
                (buildings["Главный корпус"], rt["lecture_hall"], "205", 80,  1),
                (buildings["Главный корпус"], rt["computer_lab"], "312", 24,  1),
                (buildings["Главный корпус"], rt["computer_lab"], "314", 24,  1),
                (buildings["Главный корпус"], rt["seminar_room"], "208", 30,  0),
                (buildings["Главный корпус"], rt["seminar_room"], "210", 30,  0),
                (buildings["Корпус Б"],       rt["lecture_hall"], "Б-101", 90,  1),
                (buildings["Корпус Б"],       rt["computer_lab"], "Б-203", 20,  1),
                (buildings["Корпус Б"],       rt["seminar_room"], "Б-305", 28,  0),
                (buildings["Корпус Б"],       rt["laboratory"],   "Б-410", 16,  1),
            ],
        )
        cur.execute(
            "SELECT room_id, room_number FROM rooms ORDER BY room_id"
        )
        rooms = {r["room_number"]: r["room_id"] for r in cur.fetchall()}

        cur.execute("SELECT title_id, short_name FROM academic_titles")
        titles = {r["short_name"]: r["title_id"] for r in cur.fetchall()}

        # ---------------- Преподаватели ----------------
        cur.executemany(
            "INSERT INTO teachers(department_id, title_id, last_name, "
            "first_name, middle_name, email) VALUES (?, ?, ?, ?, ?, ?)",
            [
                (depts["ПИ"],  titles["доц."],     "Иванов",   "Иван",    "Иванович",   "ivanov@univ.kg"),
                (depts["ПИ"],  titles["ст. преп."],"Петров",   "Пётр",    "Петрович",   "petrov@univ.kg"),
                (depts["ПИ"],  titles["преп."],    "Асанов",   "Асан",    "Асанович",   "asanov@univ.kg"),
                (depts["ВТ"],  titles["проф."],    "Сидоров",  "Сидор",   "Сидорович",  "sidorov@univ.kg"),
                (depts["ВТ"],  titles["доц."],     "Кулиева",  "Айгуль",  "Кубановна",  "kulieva@univ.kg"),
                (depts["ИБ"],  titles["доц."],     "Жунусов",  "Бакыт",   "Жунусович",  "zhunusov@univ.kg"),
                (depts["ФиК"], titles["проф."],    "Токтогулов","Эркин",  "Усенович",   "toktogulov@univ.kg"),
                (depts["МиМ"], titles["ст. преп."],"Беккулова","Жанара",  "Мирлановна", "bekkulova@univ.kg"),
            ],
        )
        cur.execute("SELECT teacher_id, last_name FROM teachers ORDER BY teacher_id")
        teachers = {r["last_name"]: r["teacher_id"] for r in cur.fetchall()}

        # ---------------- Дисциплины ----------------
        cur.executemany(
            "INSERT INTO subjects(department_id, code, name, total_hours, "
            "lecture_hours, practice_hours, lab_hours) VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (depts["ПИ"],  "B1.O.15", "Базы данных",                   108, 36, 18, 18),
                (depts["ПИ"],  "B1.O.17", "Веб-разработка",                144, 36, 36, 36),
                (depts["ПИ"],  "B1.O.19", "Объектно-ориентированное программирование", 108, 36, 36, 18),
                (depts["ВТ"],  "B1.O.08", "Алгоритмы и структуры данных",  144, 36, 36, 36),
                (depts["ВТ"],  "B1.O.10", "Компьютерные сети",             108, 36, 18, 18),
                (depts["ВТ"],  "B1.O.12", "Архитектура ЭВМ",                72, 36, 18,  0),
                (depts["ИБ"],  "B1.O.21", "Криптография",                  108, 36, 18, 18),
                (depts["ФиК"], "B1.O.05", "Финансовый менеджмент",          72, 36, 18,  0),
                (depts["МиМ"], "B1.O.06", "Основы маркетинга",              72, 36, 18,  0),
                (depts["ФИТ"] if False else depts["ПИ"], "B1.O.01", "Высшая математика", 144, 54, 54, 0),
            ],
        )
        cur.execute("SELECT subject_id, code FROM subjects ORDER BY subject_id")
        subjects = {r["code"]: r["subject_id"] for r in cur.fetchall()}

        # ---------------- Готовое расписание ----------------
        # семестр и базовые справочники
        cur.execute("SELECT semester_id FROM semesters WHERE is_active = 1 LIMIT 1")
        sem_id = cur.fetchone()["semester_id"]

        cur.execute("SELECT lesson_type_id, code FROM lesson_types")
        lt = {r["code"]: r["lesson_type_id"] for r in cur.fetchall()}

        cur.execute("SELECT weekday_id, sort_order FROM weekdays")
        wd = {r["sort_order"]: r["weekday_id"] for r in cur.fetchall()}

        cur.execute("SELECT slot_id, slot_number FROM time_slots")
        ts = {r["slot_number"]: r["slot_id"] for r in cur.fetchall()}

        cur.execute("SELECT parity_id, code FROM week_parity")
        pa = {r["code"]: r["parity_id"] for r in cur.fetchall()}

        # Каждая запись: (group, subject, teacher, room, lesson_type,
        #                 weekday, slot, parity, subgroup)
        schedule = [
            # Понедельник: гр. ПИ-22-1
            ("ПИ-22-1", "B1.O.15", "Иванов",   "101", "lecture",  1, 1, "any",  0),
            ("ПИ-22-1", "B1.O.15", "Петров",   "312", "lab",      1, 2, "any",  0),
            ("ПИ-22-1", "B1.O.17", "Асанов",   "314", "practice", 1, 3, "odd",  0),
            ("ПИ-22-1", "B1.O.17", "Асанов",   "314", "practice", 1, 3, "even", 0),
            # Вторник: гр. ПИ-22-1
            ("ПИ-22-1", "B1.O.08", "Сидоров",  "205", "lecture",  2, 1, "any",  0),
            ("ПИ-22-1", "B1.O.08", "Кулиева",  "Б-203","lab",     2, 2, "any",  0),
            ("ПИ-22-1", "B1.O.21", "Жунусов",  "208", "seminar",  2, 4, "any",  0),
            # Среда: гр. ПИ-22-1
            ("ПИ-22-1", "B1.O.19", "Иванов",   "101", "lecture",  3, 1, "any",  0),
            ("ПИ-22-1", "B1.O.19", "Петров",   "314", "lab",      3, 2, "any",  0),
            # Четверг
            ("ПИ-22-1", "B1.O.10", "Сидоров",  "205", "lecture",  4, 2, "any",  0),
            ("ПИ-22-1", "B1.O.10", "Кулиева",  "Б-410","lab",     4, 3, "odd",  0),

            # Параллельно — расписание гр. ПИ-22-2 в других слотах
            ("ПИ-22-2", "B1.O.15", "Иванов",   "101", "lecture",  1, 1, "any",  0),  # та же лекция, общая ауд.
            # ← это сделает конфликт аудитории, удалим
        ]
        # Уберём заведомо конфликтные строки — лекции у Иванова/в 101 в Пн 1-я пара уже занято группой ПИ-22-1
        schedule = schedule[:-1]
        # Добавим занятия гр. ПИ-22-2 без конфликтов
        schedule.extend([
            ("ПИ-22-2", "B1.O.15", "Петров",  "314", "lab",      1, 3, "any",  0),
            ("ПИ-22-2", "B1.O.17", "Асанов",  "Б-203","practice",2, 2, "any",  0),
            ("ПИ-22-2", "B1.O.08", "Сидоров", "205", "lecture",  3, 1, "any",  0),  # лекция совмещена
            ("ПИ-22-2", "B1.O.21", "Жунусов", "210", "seminar",  4, 1, "any",  0),

            # Расписание гр. ИВТ-22-1
            ("ИВТ-22-1","B1.O.08", "Сидоров", "205", "lecture",  3, 1, "any",  0),  # лекция в потоке
            ("ИВТ-22-1","B1.O.10", "Кулиева", "Б-410","lab",     1, 4, "any",  0),
            ("ИВТ-22-1","B1.O.12", "Сидоров", "Б-101","lecture", 2, 3, "any",  0),

            # Расписание гр. ЭК-23-1
            ("ЭК-23-1", "B1.O.05", "Токтогулов","Б-101","lecture", 1, 2, "any", 0),
            ("ЭК-23-1", "B1.O.06", "Беккулова", "Б-305","practice",2, 3, "any", 0),
        ])

        # Так как поток (одна и та же лекция для двух групп в одной аудитории
        # вызовет конфликт аудитории), уберём дублированные лекции:
        seen_room_slot = set()
        filtered = []
        for row in schedule:
            grp, sub, tch, room, lt_code, wd_n, sl_n, par, sg = row
            key_room = (room, wd_n, sl_n, par)
            if key_room in seen_room_slot:
                continue
            seen_room_slot.add(key_room)
            filtered.append(row)

        for grp, sub, tch, room, lt_code, wd_n, sl_n, par, sg in filtered:
            try:
                cur.execute(
                    "INSERT INTO schedule_entries(semester_id, group_id, subject_id, "
                    "teacher_id, room_id, lesson_type_id, weekday_id, slot_id, "
                    "parity_id, subgroup) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (
                        sem_id, groups[grp], subjects[sub], teachers[tch],
                        rooms[room], lt[lt_code], wd[wd_n], ts[sl_n],
                        pa[par], sg,
                    ),
                )
            except sqlite3.IntegrityError:
                # Если в демо-наборе оказался скрытый конфликт — просто пропускаем
                pass
