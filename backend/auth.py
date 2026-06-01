"""ScheduleApp — модуль аутентификации.

Реализует хэширование паролей по алгоритму bcrypt и выдачу JWT-токенов
для авторизованных сеансов пользователей.
"""
from __future__ import annotations

import time
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from .database import db_cursor

SECRET_KEY = "schedule-app-demo-secret-change-me-in-production"
JWT_ALGORITHM = "HS256"
TOKEN_TTL_SECONDS = 60 * 60 * 8  # 8 часов

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception:
        return False


def create_token(user_id: int, login: str, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "login": login,
        "role": role,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    return jwt.decode(token, SECRET_KEY, algorithms=[JWT_ALGORITHM])


def get_current_user(token: Optional[str] = Depends(oauth2_scheme)) -> dict:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется аутентификация",
        )
    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Срок действия токена истёк",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недопустимый токен",
        )

    with db_cursor() as cur:
        cur.execute(
            "SELECT user_id, login, full_name, role, is_active "
            "FROM users WHERE user_id = ?",
            (int(payload["sub"]),),
        )
        row = cur.fetchone()
    if row is None or row["is_active"] == 0:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден или заблокирован",
        )
    return dict(row)


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """Только администратор: управление нормативно-справочной информацией."""
    if user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Операция доступна только администратору",
        )
    return user


def require_editor(user: dict = Depends(get_current_user)) -> dict:
    """Администратор или диспетчер: ведение расписания."""
    if user["role"] not in ("admin", "dispatcher"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для редактирования расписания",
        )
    return user
