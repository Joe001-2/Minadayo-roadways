from fastapi import HTTPException, Header, status
from app.firebase_db import get_user
import os
from typing import Optional

# For bootstrapping, you can set an environment variable for the initial superadmin
SUPERADMIN_TELEGRAM_ID = os.getenv("SUPERADMIN_TELEGRAM_ID", "123456789")


async def get_current_user_role(
    telegram_id: Optional[str] = Header(None, alias="X-Telegram-ID"),
    x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
) -> str:
    effective_id = telegram_id or x_user_id
    if not effective_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing auth header")

    if effective_id == SUPERADMIN_TELEGRAM_ID:
        return "superadmin"

    user = get_user(effective_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    if user.get("is_banned", False):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is banned")

    return user.get("role", "user")


async def require_admin(
    telegram_id: Optional[str] = Header(None, alias="X-Telegram-ID"),
    x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
):
    role = await get_current_user_role(telegram_id, x_user_id)
    if role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return telegram_id or x_user_id


async def require_superadmin(
    telegram_id: Optional[str] = Header(None, alias="X-Telegram-ID"),
    x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
):
    role = await get_current_user_role(telegram_id, x_user_id)
    if role != "superadmin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SuperAdmin access required")
    return telegram_id or x_user_id
