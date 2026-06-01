"""Маршруты аутентификации пользователей."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import create_token, get_current_user, verify_password
from ..database import db_cursor
from ..schemas import LoginRequest, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    with db_cursor() as cur:
        cur.execute(
            "SELECT user_id, login, password_hash, full_name, role, is_active "
            "FROM users WHERE login = ?",
            (payload.login,),
        )
        row = cur.fetchone()

    if row is None or row["is_active"] == 0 or not verify_password(
        payload.password, row["password_hash"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
        )

    token = create_token(row["user_id"], row["login"], row["role"])
    return TokenResponse(
        access_token=token,
        user={
            "user_id": row["user_id"],
            "login": row["login"],
            "full_name": row["full_name"],
            "role": row["role"],
        },
    )


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return user
