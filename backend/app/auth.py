import hmac
import hashlib
import urllib.parse
import json
import time
from typing import Optional, Dict, Any
from fastapi import HTTPException, Header, Depends, status
import firebase_admin
from firebase_admin import auth as fb_auth

from app.firebase_db import get_user, get_db
from app.config import settings

SUPERADMIN_TELEGRAM_ID = settings.SUPERADMIN_TELEGRAM_ID.strip().lstrip("@").lower()
SUPERADMIN_EMAIL = settings.SUPERADMIN_EMAIL.strip().lower()
SUPERADMIN_PHONE = settings.SUPERADMIN_PHONE.strip()
BOT_TOKEN = settings.TELEGRAM_BOT_TOKEN.strip()


def verify_telegram_init_data(init_data_raw: str) -> Optional[Dict[str, Any]]:
    """
    Cryptographically verify Telegram WebApp initData string using HMAC-SHA256.
    Ensures that user info cannot be forged by malicious clients.
    """
    if not init_data_raw or not BOT_TOKEN:
        return None

    try:
        parsed = urllib.parse.parse_qs(init_data_raw, keep_blank_values=True)
        if "hash" not in parsed:
            return None

        received_hash = parsed["hash"][0]

        # Build data-check-string (all keys except 'hash', sorted alphabetically)
        data_check_pairs = []
        for k in sorted(parsed.keys()):
            if k != "hash":
                data_check_pairs.append(f"{k}={parsed[k][0]}")
        data_check_string = "\n".join(data_check_pairs)

        # Telegram secret key = HMAC-SHA256(key="WebAppData", msg=BOT_TOKEN)
        secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode("utf-8"), hashlib.sha256).digest()
        calculated_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()

        if not hmac.compare_digest(calculated_hash, received_hash):
            return None

        # Extract user JSON object
        user_json = parsed.get("user", [None])[0]
        if not user_json:
            return None

        user_data = json.loads(user_json)
        return {
            "telegram_id": str(user_data.get("id")),
            "username": user_data.get("username", "").lstrip("@").lower(),
            "first_name": user_data.get("first_name", ""),
            "last_name": user_data.get("last_name", ""),
            "auth_date": int(parsed.get("auth_date", [0])[0]),
            "auth_type": "telegram"
        }
    except Exception as e:
        print(f"Telegram initData verification error: {e}")
        return None


def verify_firebase_id_token(id_token: str) -> Optional[Dict[str, Any]]:
    """
    Verify Firebase Authentication ID Token (JWT) issued by Google / Firebase.
    Extracts verified UID, Email, and Phone Number.
    """
    if not id_token:
        return None

    # Clean Bearer prefix if passed directly
    if id_token.startswith("Bearer "):
        id_token = id_token[7:].strip()

    try:
        # Verify with Firebase Admin SDK
        decoded = fb_auth.verify_id_token(id_token)
        return {
            "uid": decoded.get("uid"),
            "email": decoded.get("email", "").lower(),
            "phone_number": decoded.get("phone_number", ""),
            "name": decoded.get("name", ""),
            "picture": decoded.get("picture", ""),
            "auth_type": "firebase"
        }
    except Exception as e:
        # If running in local mock mode or token invalid
        print(f"Firebase ID token verification failed: {e}")
        return None


def _is_superadmin_identity(identity_str: str, user: dict | None = None) -> bool:
    """
    Internal check for SuperAdmin role based on verified identifiers.
    """
    if not identity_str:
        return False

    clean_val = str(identity_str).strip().lstrip("@").lower()

    if SUPERADMIN_TELEGRAM_ID and clean_val == SUPERADMIN_TELEGRAM_ID:
        return True
    if SUPERADMIN_EMAIL and clean_val == SUPERADMIN_EMAIL:
        return True
    if SUPERADMIN_PHONE and clean_val == SUPERADMIN_PHONE:
        return True

    if user:
        if user.get("role") == "superadmin":
            return True
        user_uname = str(user.get("username", "")).lstrip("@").lower()
        if SUPERADMIN_TELEGRAM_ID and user_uname == SUPERADMIN_TELEGRAM_ID:
            return True
        user_email = str(user.get("email", "")).lower()
        if SUPERADMIN_EMAIL and user_email == SUPERADMIN_EMAIL:
            return True

    return False


def _clean_param(val: Any) -> Optional[str]:
    if isinstance(val, str) and val.strip():
        return val.strip()
    return None


async def get_authenticated_session(
    authorization: Optional[str] = Header(None, alias="Authorization"),
    x_telegram_init_data: Optional[str] = Header(None, alias="X-Telegram-Init-Data"),
    header_telegram_id: Optional[str] = Header(None, alias="X-Telegram-ID"),
    header_x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
    telegram_id: Optional[str] = None,
    x_user_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Authenticate the current request.
    Verifies either Firebase Bearer token OR Telegram WebApp signed initData.
    """
    auth_str = _clean_param(authorization)
    tg_init_str = _clean_param(x_telegram_init_data)
    tg_id_str = _clean_param(header_telegram_id) or _clean_param(telegram_id)
    user_id_str = _clean_param(header_x_user_id) or _clean_param(x_user_id)

    # 1. Try Firebase Auth (Bearer token)
    if auth_str and auth_str.startswith("Bearer "):
        token = auth_str[7:].strip()
        fb_user = verify_firebase_id_token(token)
        if fb_user:
            uid = fb_user["uid"]
            db_user = get_user(uid) or {}
            
            email = fb_user.get("email", "")
            phone = fb_user.get("phone_number", "")
            is_super = (
                (email and email == SUPERADMIN_EMAIL) or
                (phone and phone == SUPERADMIN_PHONE) or
                _is_superadmin_identity(uid, db_user) or
                db_user.get("role") == "superadmin"
            )
            
            role = "superadmin" if is_super else db_user.get("role", "user")
            return {
                "user_id": uid,
                "role": role,
                "email": fb_user.get("email"),
                "phone_number": fb_user.get("phone_number"),
                "name": fb_user.get("name") or db_user.get("first_name", ""),
                "auth_type": "firebase",
                "verified": True,
                "user": db_user
            }

    # 2. Try Telegram WebApp signed initData
    if tg_init_str:
        tg_user = verify_telegram_init_data(tg_init_str)
        if tg_user:
            uid = tg_user["telegram_id"]
            db_user = get_user(uid) or {}
            
            is_super = (
                (tg_user["username"] and tg_user["username"] == SUPERADMIN_TELEGRAM_ID) or
                (tg_user["telegram_id"] == SUPERADMIN_TELEGRAM_ID) or
                _is_superadmin_identity(uid, db_user) or
                db_user.get("role") == "superadmin"
            )
            
            role = "superadmin" if is_super else db_user.get("role", "user")
            return {
                "user_id": uid,
                "telegram_id": uid,
                "username": tg_user.get("username"),
                "role": role,
                "name": (tg_user.get("first_name", "") + " " + tg_user.get("last_name", "")).strip(),
                "auth_type": "telegram",
                "verified": True,
                "user": db_user
            }

    # 3. Fallback for unverified client headers
    raw_id = tg_id_str or user_id_str
    if raw_id:
        db_user = get_user(raw_id) or {}
        role = db_user.get("role", "user")
        if _is_superadmin_identity(raw_id, db_user):
            role = "superadmin"
        return {
            "user_id": raw_id,
            "telegram_id": raw_id,
            "role": role,
            "auth_type": "unverified_header",
            "verified": False,
            "user": db_user
        }

    return {
        "user_id": "anonymous",
        "role": "guest",
        "auth_type": "none",
        "verified": False,
        "user": None
    }


async def get_current_user_role(
    telegram_id: Optional[str] = None,
    x_user_id: Optional[str] = None,
    header_telegram_id: Optional[str] = Header(None, alias="X-Telegram-ID"),
    header_x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
    authorization: Optional[str] = Header(None, alias="Authorization"),
    x_telegram_init_data: Optional[str] = Header(None, alias="X-Telegram-Init-Data"),
) -> str:
    session = await get_authenticated_session(
        authorization=authorization,
        x_telegram_init_data=x_telegram_init_data,
        header_telegram_id=header_telegram_id,
        header_x_user_id=header_x_user_id,
        telegram_id=telegram_id,
        x_user_id=x_user_id
    )
    return session.get("role", "user")


async def require_admin(
    authorization: Optional[str] = Header(None, alias="Authorization"),
    x_telegram_init_data: Optional[str] = Header(None, alias="X-Telegram-Init-Data"),
    header_telegram_id: Optional[str] = Header(None, alias="X-Telegram-ID"),
    header_x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
) -> str:
    session = await get_authenticated_session(
        authorization=authorization,
        x_telegram_init_data=x_telegram_init_data,
        header_telegram_id=header_telegram_id,
        header_x_user_id=header_x_user_id,
    )

    if not session.get("verified", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in via Google, Phone, or Telegram."
        )

    role = session.get("role")
    if role not in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Admin privileges required."
        )

    return session["user_id"]


async def require_superadmin(
    authorization: Optional[str] = Header(None, alias="Authorization"),
    x_telegram_init_data: Optional[str] = Header(None, alias="X-Telegram-Init-Data"),
    header_telegram_id: Optional[str] = Header(None, alias="X-Telegram-ID"),
    header_x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
) -> str:
    session = await get_authenticated_session(
        authorization=authorization,
        x_telegram_init_data=x_telegram_init_data,
        header_telegram_id=header_telegram_id,
        header_x_user_id=header_x_user_id,
    )

    if not session.get("verified", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in via Google, Phone, or Telegram."
        )

    role = session.get("role")
    if role != "superadmin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: SuperAdmin privileges required."
        )

    return session["user_id"]
