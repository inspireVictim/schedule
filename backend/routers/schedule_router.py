"""Маршруты ведения сетки расписания и автоматическая проверка конфликтов.

Ключевая бизнес-логика приложения: при добавлении новой записи расписания
выполняется тройная проверка — на конфликт группы, преподавателя и
аудитории. Проверка реализована в два этажа:

    1. Прикладной слой (этот модуль) выполняет SELECT-запросы по справочным
       таблицам и возвращает пользователю осмысленное сообщение об ошибке
       с указанием конфликтующей записи (HTTP 409).
    2. Слой СУБД дополнительно гарантирует целостность тремя ограничениями
       UNIQUE на таблице schedule_entries (см. init_db.sql) — это исключает
       race condition между параллельными запросами.
"""
from __future__ import annotations

import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..auth import require_editor
from ..database import db_cursor
from ..schemas import ScheduleEntryCreate

router = APIRouter(prefix="/api/schedule", tags=["schedule"])


def _parity_overlaps(new_parity_code: str, existing_parity_code: str) -> bool:
    """Возвращает True, если две записи действуют в одни и те же недели.

    'any' (еженедельно) перекрывается с любой чётностью. Если же обе
    конкретные (odd/even) — конфликт возникает только при совпадении.
    """
    if new_parity_code == "any" or existing_parity_code == "any":
        return True
    return new_parity_code == existing_parity_code


def _find_conflicts(cur, payload: ScheduleEntryCreate) -> list[dict]:
    """Возвращает список конфликтных записей с типом конфликта."""
    cur.execute(
        "SELECT code FROM week_parity WHERE parity_id = ?",
        (payload.parity_id,),
    )
    row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=400, detail="Недопустимая чётность недели")
    new_parity = row["code"]

    cur.execute(
        "SELECT se.*, wp.code AS parity_code, "
        "       g.name AS group_name, "
        "       (t.last_name || ' ' || substr(t.first_name,1,1) || '.') AS teacher_name, "
        "       r.room_number, b.name AS building_name, "
        "       sub.name AS subject_name, "
        "       ts.start_time, ts.end_time, "
        "       wd.short_name AS weekday_short "
        "FROM schedule_entries se "
        "JOIN week_parity wp ON wp.parity_id = se.parity_id "
        "JOIN groups g ON g.group_id = se.group_id "
        "JOIN teachers t ON t.teacher_id = se.teacher_id "
        "JOIN rooms r ON r.room_id = se.room_id "
        "JOIN buildings b ON b.building_id = r.building_id "
        "JOIN subjects sub ON sub.subject_id = se.subject_id "
        "JOIN time_slots ts ON ts.slot_id = se.slot_id "
        "JOIN weekdays wd ON wd.weekday_id = se.weekday_id "
        "WHERE se.semester_id = ? AND se.weekday_id = ? AND se.slot_id = ?",
        (payload.semester_id, payload.weekday_id, payload.slot_id),
    )
    candidates = [dict(r) for r in cur.fetchall()]

    conflicts: list[dict] = []
    for c in candidates:
        if not _parity_overlaps(new_parity, c["parity_code"]):
            continue

        # Конфликт группы (учитываем подгруппу: 0 = вся группа)
        if c["group_id"] == payload.group_id:
            same_subgroup = (
                payload.subgroup == 0
                or c["subgroup"] == 0
                or payload.subgroup == c["subgroup"]
            )
            if same_subgroup:
                conflicts.append({
                    "type": "group",
                    "message": (
                        f"Группа {c['group_name']} уже занята в "
                        f"{c['weekday_short']} {c['start_time']}: "
                        f"{c['subject_name']} (ауд. {c['room_number']})"
                    ),
                    "entry": c,
                })
                continue

        # Конфликт преподавателя
        if c["teacher_id"] == payload.teacher_id:
            conflicts.append({
                "type": "teacher",
                "message": (
                    f"Преподаватель {c['teacher_name']} уже ведёт занятие в "
                    f"{c['weekday_short']} {c['start_time']}: "
                    f"{c['subject_name']} (гр. {c['group_name']})"
                ),
                "entry": c,
            })
            continue

        # Конфликт аудитории
        if c["room_id"] == payload.room_id:
            conflicts.append({
                "type": "room",
                "message": (
                    f"Аудитория {c['room_number']} ({c['building_name']}) "
                    f"уже занята в {c['weekday_short']} {c['start_time']}: "
                    f"{c['subject_name']} (гр. {c['group_name']})"
                ),
                "entry": c,
            })

    return conflicts


@router.get("/entries")
def list_entries(
    semester_id: int,
    group_id: Optional[int] = None,
    teacher_id: Optional[int] = None,
    room_id: Optional[int] = None,
):
    """Получение списка записей расписания с фильтрацией.

    Поддерживается три режима представления (по группе, по преподавателю,
    по аудитории) — это покрывает все рассмотренные в ПЗ сценарии.
    """
    where = ["se.semester_id = ?"]
    params: list = [semester_id]

    if group_id is not None:
        where.append("se.group_id = ?")
        params.append(group_id)
    if teacher_id is not None:
        where.append("se.teacher_id = ?")
        params.append(teacher_id)
    if room_id is not None:
        where.append("se.room_id = ?")
        params.append(room_id)

    sql = (
        "SELECT se.entry_id, se.semester_id, se.group_id, se.subject_id, "
        "       se.teacher_id, se.room_id, se.lesson_type_id, "
        "       se.weekday_id, se.slot_id, se.parity_id, se.subgroup, "
        "       se.comment, "
        "       g.name AS group_name, "
        "       sub.name AS subject_name, sub.code AS subject_code, "
        "       (t.last_name || ' ' || substr(t.first_name,1,1) || '.' || "
        "         CASE WHEN t.middle_name IS NOT NULL "
        "              THEN ' ' || substr(t.middle_name,1,1) || '.' "
        "              ELSE '' END) AS teacher_name, "
        "       r.room_number, b.name AS building_name, "
        "       lt.code AS lesson_type_code, lt.name AS lesson_type_name, "
        "       lt.color_hex, "
        "       wd.sort_order AS weekday_order, wd.short_name AS weekday_short, "
        "       ts.slot_number, ts.start_time, ts.end_time, "
        "       wp.code AS parity_code, wp.name AS parity_name "
        "FROM schedule_entries se "
        "JOIN groups g ON g.group_id = se.group_id "
        "JOIN subjects sub ON sub.subject_id = se.subject_id "
        "JOIN teachers t ON t.teacher_id = se.teacher_id "
        "JOIN rooms r ON r.room_id = se.room_id "
        "JOIN buildings b ON b.building_id = r.building_id "
        "JOIN lesson_types lt ON lt.lesson_type_id = se.lesson_type_id "
        "JOIN weekdays wd ON wd.weekday_id = se.weekday_id "
        "JOIN time_slots ts ON ts.slot_id = se.slot_id "
        "JOIN week_parity wp ON wp.parity_id = se.parity_id "
        "WHERE " + " AND ".join(where) + " "
        "ORDER BY wd.sort_order, ts.slot_number"
    )

    with db_cursor() as cur:
        cur.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]


@router.post("/check-conflicts")
def check_conflicts(
    payload: ScheduleEntryCreate, user: dict = Depends(require_editor)
):
    """Предварительная проверка конфликтов без сохранения."""
    with db_cursor() as cur:
        conflicts = _find_conflicts(cur, payload)
    return {"conflicts": conflicts}


@router.post("/entries", status_code=201)
def create_entry(
    payload: ScheduleEntryCreate, user: dict = Depends(require_editor)
):
    """Сохранение новой записи расписания с автоматической проверкой накладок."""
    with db_cursor() as cur:
        conflicts = _find_conflicts(cur, payload)
        if conflicts:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": "Обнаружен конфликт расписания",
                    "conflicts": conflicts,
                },
            )

        try:
            cur.execute(
                "INSERT INTO schedule_entries(semester_id, group_id, subject_id, "
                "teacher_id, room_id, lesson_type_id, weekday_id, slot_id, "
                "parity_id, subgroup, comment) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    payload.semester_id,
                    payload.group_id,
                    payload.subject_id,
                    payload.teacher_id,
                    payload.room_id,
                    payload.lesson_type_id,
                    payload.weekday_id,
                    payload.slot_id,
                    payload.parity_id,
                    payload.subgroup,
                    payload.comment,
                ),
            )
            entry_id = cur.lastrowid
        except sqlite3.IntegrityError as exc:
            # Сработало декларативное ограничение UNIQUE на уровне СУБД
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Нарушение целостности данных: {exc}",
            )

    return {"entry_id": entry_id}


@router.delete("/entries/{entry_id}", status_code=204)
def delete_entry(entry_id: int, user: dict = Depends(require_editor)):
    with db_cursor() as cur:
        cur.execute("DELETE FROM schedule_entries WHERE entry_id = ?", (entry_id,))
