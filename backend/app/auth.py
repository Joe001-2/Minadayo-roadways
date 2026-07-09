from fastapi import HTTPException, Header, status
from app.firebase_db import get_user
import os
from typing import Optional

# For bootstrapping, you can set an environment variable for the initial superadmin
# This can be either a numeric Telegram ID or a Telegram username such as @truth_0314.
SUPERADMIN_TELEGRAM_ID = os.getenv("SUPERADMIN_TELEGRAM_ID", "123456789").strip()


def _is_superadmin_identity(telegram_id: str, user: dict | None):
    if telegram_id == SUPERADMIN_TELEGRAM_ID:
        return True
    if not user:
        return False
    target_username = SUPERADMIN_TELEGRAM_ID.lstrip("@").lower()
    user_username = str(user.get("username", "")).lstrip("@").lower()
    return bool(target_username and target_username == user_username)


async def get_current_user_role(
    telegram_id: Optional[str] = None,
    x_user_id: Optional[str] = None,
    header_telegram_id: Optional[str] = Header(None, alias="X-Telegram-ID"),
    header_x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
) -> str:
    effective_id = telegram_id or x_user_id or header_telegram_id or header_x_user_id
    if not effective_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing auth header")

    user = get_user(effective_id)
    if _is_superadmin_identity(effective_id, user):
        return "superadmin"

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    if user.get("is_banned", False):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is banned")

    return user.get("role", "user")


async def require_admin(
    telegram_id: Optional[str] = None,
    x_user_id: Optional[str] = None,
    header_telegram_id: Optional[str] = Header(None, alias="X-Telegram-ID"),
    header_x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
):
    role = await get_current_user_role(telegram_id, x_user_id, header_telegram_id, header_x_user_id)
    if role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return header_telegram_id or header_x_user_id


async def require_superadmin(
    telegram_id: Optional[str] = None,
    x_user_id: Optional[str] = None,
    header_telegram_id: Optional[str] = Header(None, alias="X-Telegram-ID"),
    header_x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
):
    role = await get_current_user_role(telegram_id, x_user_id, header_telegram_id, header_x_user_id)
    if role != "superadmin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SuperAdmin access required")
    return header_telegram_id or header_x_user_id
