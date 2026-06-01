"""Маршруты управления нормативно-справочной информацией."""
from __future__ import annotations

import sqlite3
from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import require_admin
from ..database import db_cursor
from ..schemas import (
    BuildingCreate,
    DepartmentCreate,
    FacultyCreate,
    GroupCreate,
    RoomCreate,
    SpecialtyCreate,
    SubjectCreate,
    TeacherCreate,
)

router = APIRouter(prefix="/api", tags=["reference"])


def _rows(cur) -> list[dict]:
    return [dict(r) for r in cur.fetchall()]


# ------------------------------ Факультеты ------------------------------
@router.get("/faculties")
def list_faculties():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM faculties ORDER BY short_name")
        return _rows(cur)


@router.post("/faculties", status_code=201)
def create_faculty(payload: FacultyCreate, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO faculties(short_name, full_name, dean_full_name) "
                "VALUES (?, ?, ?)",
                (payload.short_name, payload.full_name, payload.dean_full_name),
            )
            return {"faculty_id": cur.lastrowid}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.delete("/faculties/{faculty_id}", status_code=204)
def delete_faculty(faculty_id: int, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute("DELETE FROM faculties WHERE faculty_id = ?", (faculty_id,))
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Факультет нельзя удалить: на него ссылаются другие записи",
        )


# ------------------------------ Кафедры ------------------------------
@router.get("/departments")
def list_departments():
    with db_cursor() as cur:
        cur.execute(
            "SELECT d.*, f.short_name AS faculty_short_name "
            "FROM departments d JOIN faculties f ON f.faculty_id = d.faculty_id "
            "ORDER BY f.short_name, d.short_name"
        )
        return _rows(cur)


@router.post("/departments", status_code=201)
def create_department(payload: DepartmentCreate, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO departments(faculty_id, short_name, full_name, head_full_name) "
                "VALUES (?, ?, ?, ?)",
                (
                    payload.faculty_id,
                    payload.short_name,
                    payload.full_name,
                    payload.head_full_name,
                ),
            )
            return {"department_id": cur.lastrowid}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.delete("/departments/{department_id}", status_code=204)
def delete_department(department_id: int, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "DELETE FROM departments WHERE department_id = ?", (department_id,)
            )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Кафедру нельзя удалить")


# ------------------------------ Специальности ------------------------------
@router.get("/specialties")
def list_specialties():
    with db_cursor() as cur:
        cur.execute(
            "SELECT s.*, f.short_name AS faculty_short_name "
            "FROM specialties s JOIN faculties f ON f.faculty_id = s.faculty_id "
            "ORDER BY s.code"
        )
        return _rows(cur)


@router.post("/specialties", status_code=201)
def create_specialty(payload: SpecialtyCreate, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO specialties(faculty_id, code, name) VALUES (?, ?, ?)",
                (payload.faculty_id, payload.code, payload.name),
            )
            return {"specialty_id": cur.lastrowid}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


# ------------------------------ Группы ------------------------------
@router.get("/groups")
def list_groups():
    with db_cursor() as cur:
        cur.execute(
            "SELECT g.*, s.name AS specialty_name, s.code AS specialty_code, "
            "f.short_name AS faculty_short_name "
            "FROM groups g "
            "JOIN specialties s ON s.specialty_id = g.specialty_id "
            "JOIN faculties f ON f.faculty_id = s.faculty_id "
            "ORDER BY g.name"
        )
        return _rows(cur)


@router.post("/groups", status_code=201)
def create_group(payload: GroupCreate, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO groups(specialty_id, name, course_number, "
                "students_count, enrollment_year) VALUES (?, ?, ?, ?, ?)",
                (
                    payload.specialty_id,
                    payload.name,
                    payload.course_number,
                    payload.students_count,
                    payload.enrollment_year,
                ),
            )
            return {"group_id": cur.lastrowid}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.delete("/groups/{group_id}", status_code=204)
def delete_group(group_id: int, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute("DELETE FROM groups WHERE group_id = ?", (group_id,))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Группу нельзя удалить")


# ------------------------------ Корпуса ------------------------------
@router.get("/buildings")
def list_buildings():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM buildings ORDER BY name")
        return _rows(cur)


@router.post("/buildings", status_code=201)
def create_building(payload: BuildingCreate, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO buildings(name, address) VALUES (?, ?)",
                (payload.name, payload.address),
            )
            return {"building_id": cur.lastrowid}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


# ------------------------------ Аудитории ------------------------------
@router.get("/rooms")
def list_rooms():
    with db_cursor() as cur:
        cur.execute(
            "SELECT r.*, b.name AS building_name, rt.name AS room_type_name "
            "FROM rooms r "
            "JOIN buildings b ON b.building_id = r.building_id "
            "JOIN room_types rt ON rt.room_type_id = r.room_type_id "
            "ORDER BY b.name, r.room_number"
        )
        return _rows(cur)


@router.post("/rooms", status_code=201)
def create_room(payload: RoomCreate, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO rooms(building_id, room_type_id, room_number, "
                "capacity, has_projector) VALUES (?, ?, ?, ?, ?)",
                (
                    payload.building_id,
                    payload.room_type_id,
                    payload.room_number,
                    payload.capacity,
                    payload.has_projector,
                ),
            )
            return {"room_id": cur.lastrowid}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.delete("/rooms/{room_id}", status_code=204)
def delete_room(room_id: int, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute("DELETE FROM rooms WHERE room_id = ?", (room_id,))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Аудиторию нельзя удалить")


@router.get("/room-types")
def list_room_types():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM room_types ORDER BY name")
        return _rows(cur)


# ------------------------------ Преподаватели ------------------------------
@router.get("/teachers")
def list_teachers():
    with db_cursor() as cur:
        cur.execute(
            "SELECT t.*, d.short_name AS department_short_name, "
            "at.short_name AS title_short_name "
            "FROM teachers t "
            "JOIN departments d ON d.department_id = t.department_id "
            "JOIN academic_titles at ON at.title_id = t.title_id "
            "WHERE t.is_active = 1 "
            "ORDER BY t.last_name, t.first_name"
        )
        rows = _rows(cur)
    for row in rows:
        initials = (row["first_name"][:1] + ".") if row["first_name"] else ""
        if row.get("middle_name"):
            initials += " " + row["middle_name"][:1] + "."
        row["short_name"] = f"{row['last_name']} {initials}".strip()
    return rows


@router.post("/teachers", status_code=201)
def create_teacher(payload: TeacherCreate, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO teachers(department_id, title_id, last_name, "
                "first_name, middle_name, email, phone) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    payload.department_id,
                    payload.title_id,
                    payload.last_name,
                    payload.first_name,
                    payload.middle_name,
                    payload.email,
                    payload.phone,
                ),
            )
            return {"teacher_id": cur.lastrowid}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.delete("/teachers/{teacher_id}", status_code=204)
def delete_teacher(teacher_id: int, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "UPDATE teachers SET is_active = 0 WHERE teacher_id = ?",
                (teacher_id,),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Невозможно удалить преподавателя")


@router.get("/academic-titles")
def list_titles():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM academic_titles ORDER BY full_name")
        return _rows(cur)


# ------------------------------ Дисциплины ------------------------------
@router.get("/subjects")
def list_subjects():
    with db_cursor() as cur:
        cur.execute(
            "SELECT s.*, d.short_name AS department_short_name "
            "FROM subjects s JOIN departments d ON d.department_id = s.department_id "
            "ORDER BY s.name"
        )
        return _rows(cur)


@router.post("/subjects", status_code=201)
def create_subject(payload: SubjectCreate, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO subjects(department_id, code, name, total_hours, "
                "lecture_hours, practice_hours, lab_hours) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    payload.department_id,
                    payload.code,
                    payload.name,
                    payload.total_hours,
                    payload.lecture_hours,
                    payload.practice_hours,
                    payload.lab_hours,
                ),
            )
            return {"subject_id": cur.lastrowid}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.delete("/subjects/{subject_id}", status_code=204)
def delete_subject(subject_id: int, user: dict = Depends(require_admin)):
    try:
        with db_cursor() as cur:
            cur.execute("DELETE FROM subjects WHERE subject_id = ?", (subject_id,))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Дисциплину нельзя удалить")


# ------------------------------ Прочие справочники ------------------------------
@router.get("/lesson-types")
def list_lesson_types():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM lesson_types ORDER BY lesson_type_id")
        return _rows(cur)


@router.get("/weekdays")
def list_weekdays():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM weekdays ORDER BY sort_order")
        return _rows(cur)


@router.get("/time-slots")
def list_time_slots():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM time_slots ORDER BY slot_number")
        return _rows(cur)


@router.get("/week-parities")
def list_parities():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM week_parity ORDER BY parity_id")
        return _rows(cur)


@router.get("/semesters")
def list_semesters():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM semesters ORDER BY start_date DESC")
        return _rows(cur)
