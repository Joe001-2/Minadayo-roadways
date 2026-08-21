import hmac
import hashlib
import urllib.parse
import json
import time
from datetime import datetime
from typing import Optional, Dict, Any
from fastapi import HTTPException, Header, Depends, status
import firebase_admin
from firebase_admin import auth as fb_auth

from app.firebase_db import get_user, get_db, get_linked_uid_for_telegram
from app.config import settings

SUPERADMIN_TELEGRAM_ID = settings.SUPERADMIN_TELEGRAM_ID.strip().lstrip("@").lower()
SUPERADMIN_EMAIL = settings.SUPERADMIN_EMAIL.strip().lower()
SUPERADMIN_PHONE = settings.SUPERADMIN_PHONE.strip()
BOT_TOKEN = settings.TELEGRAM_BOT_TOKEN.strip()


def verify_telegram_init_data(init_data_raw: str) -> Optional[Dict[str, Any]]:
    """
    Cryptographically verify Telegram WebApp initData string using HMAC-SHA256.
    Ensures that user info cannot be forged by malicious clients.
    Rejects replayed initData older than 24 hours.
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

        # Validate auth_date against replay attacks (within 24 hours = 86400s)
        auth_date_raw = parsed.get("auth_date", [None])[0]
        if not auth_date_raw:
            return None
        auth_date = int(auth_date_raw)
        current_time = int(time.time())
        if auth_date <= 0 or (current_time - auth_date > 86400) or (auth_date - current_time > 300):
            print(f"Telegram initData rejected: auth_date expired or invalid ({auth_date} vs {current_time})")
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
            "auth_date": auth_date,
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
) -> Dict[str, Any]:
    """
    Authenticate the current request.
    Verifies ONLY either:
      (a) Firebase Bearer token (Authorization: Bearer <token>)
      (b) Telegram WebApp signed initData (X-Telegram-Init-Data: <data>)
    Bare unverified headers (X-Telegram-ID / X-User-ID) are strictly ignored.
    """
    auth_str = _clean_param(authorization)
    tg_init_str = _clean_param(x_telegram_init_data)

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

            # Update last_login_at
            try:
                now_iso = datetime.now().isoformat()
                get_db().child("users").child(uid).update({"last_login_at": now_iso})
            except Exception:
                pass

            return {
                "user_id": uid,
                "uid": uid,
                "telegram_id": db_user.get("telegram_id"),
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
            tg_id = tg_user["telegram_id"]
            # Check if this telegram_id is linked to a canonical Firebase UID
            linked_uid = get_linked_uid_for_telegram(tg_id)
            effective_user_id = linked_uid if linked_uid else tg_id
            db_user = get_user(effective_user_id) or {}
            
            is_super = (
                (tg_user["username"] and tg_user["username"] == SUPERADMIN_TELEGRAM_ID) or
                (tg_user["telegram_id"] == SUPERADMIN_TELEGRAM_ID) or
                _is_superadmin_identity(effective_user_id, db_user) or
                db_user.get("role") == "superadmin"
            )
            
            role = "superadmin" if is_super else db_user.get("role", "user")

            # Update last_login_at
            try:
                now_iso = datetime.now().isoformat()
                get_db().child("users").child(effective_user_id).update({"last_login_at": now_iso})
            except Exception:
                pass

            return {
                "user_id": effective_user_id,
                "uid": linked_uid,
                "telegram_id": tg_id,
                "username": tg_user.get("username"),
                "role": role,
                "name": (tg_user.get("first_name", "") + " " + tg_user.get("last_name", "")).strip(),
                "auth_type": "telegram",
                "verified": True,
                "user": db_user
            }

    # 3. Unauthenticated / Guest request
    return {
        "user_id": "anonymous",
        "role": "guest",
        "auth_type": "none",
        "verified": False,
        "user": None
    }


async def get_current_user(
    session: dict = Depends(get_authenticated_session)
) -> dict:
    """
    FastAPI dependency that enforces authentication.
    Raises 401 UNAUTHORIZED if request does not have a verified Firebase or Telegram session.
    Raises 403 FORBIDDEN if user is banned.
    """
    if not session.get("verified", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in via Google, Phone, or Telegram."
        )

    user_obj = session.get("user") or {}
    if user_obj.get("is_banned") or user_obj.get("banned"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Account is banned. Please contact support."
        )

    return session


from fastapi import Request

async def require_user_access(
    request: Request,
    session: dict = Depends(get_current_user)
) -> dict:
    """
    Check if the authenticated user has authorization to access/modify resources for path_user_id.
    Prevents Insecure Direct Object References (IDOR).
    Allowed if session user_id or linked telegram_id/uid matches path_user_id, OR if user is admin/superadmin.
    """
    path_user_id = (
        request.path_params.get("telegram_id")
        or request.path_params.get("user_id")
        or request.path_params.get("uid")
        or request.path_params.get("id")
    )
    if not path_user_id:
        return session

    role = session.get("role", "user")
    if role in ["admin", "superadmin"]:
        return session

    current_user_id = session.get("user_id")
    telegram_id = session.get("telegram_id")
    uid = session.get("uid")

    if str(path_user_id) in (str(current_user_id), str(telegram_id), str(uid)):
        return session

    # Check reverse link in database
    linked_uid = get_linked_uid_for_telegram(str(path_user_id))
    if linked_uid and linked_uid in (str(current_user_id), str(uid)):
        return session

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Forbidden: You do not have permission to access this resource."
    )



async def get_current_user_role(
    session: dict = Depends(get_authenticated_session)
) -> str:
    return session.get("role", "user")


async def require_admin(
    session: dict = Depends(get_current_user)
) -> str:
    role = session.get("role")
    if role not in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Admin privileges required."
        )
    return session["user_id"]


async def require_superadmin(
    session: dict = Depends(get_current_user)
) -> str:
    role = session.get("role")
    if role != "superadmin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: SuperAdmin privileges required."
        )
    return session["user_id"]
