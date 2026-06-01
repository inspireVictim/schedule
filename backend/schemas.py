"""ScheduleApp — Pydantic-схемы запросов и ответов API."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    login: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class FacultyCreate(BaseModel):
    short_name: str
    full_name: str
    dean_full_name: Optional[str] = None


class DepartmentCreate(BaseModel):
    faculty_id: int
    short_name: str
    full_name: str
    head_full_name: Optional[str] = None


class SpecialtyCreate(BaseModel):
    faculty_id: int
    code: str
    name: str


class GroupCreate(BaseModel):
    specialty_id: int
    name: str
    course_number: int = Field(ge=1, le=6)
    students_count: int = Field(ge=0, default=0)
    enrollment_year: int = Field(ge=2000)


class BuildingCreate(BaseModel):
    name: str
    address: Optional[str] = None


class RoomCreate(BaseModel):
    building_id: int
    room_type_id: int
    room_number: str
    capacity: int = Field(gt=0)
    has_projector: int = Field(ge=0, le=1, default=0)


class TeacherCreate(BaseModel):
    department_id: int
    title_id: int
    last_name: str
    first_name: str
    middle_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class SubjectCreate(BaseModel):
    department_id: int
    code: str
    name: str
    total_hours: int = Field(ge=0, default=0)
    lecture_hours: int = Field(ge=0, default=0)
    practice_hours: int = Field(ge=0, default=0)
    lab_hours: int = Field(ge=0, default=0)


class ScheduleEntryCreate(BaseModel):
    semester_id: int
    group_id: int
    subject_id: int
    teacher_id: int
    room_id: int
    lesson_type_id: int
    weekday_id: int
    slot_id: int
    parity_id: int
    subgroup: int = Field(ge=0, le=2, default=0)
    comment: Optional[str] = None
