from fastapi import APIRouter, HTTPException, status, Depends, Body, Query
from app.services.user_service import UserService
from app.services.fayda_service import FaydaVerificationService
from app.models import User, UserResponse, FaydaVerificationRequest
from app.auth import require_admin, require_superadmin, get_current_user_role, get_authenticated_session, _is_superadmin_identity
from app.firebase_db import get_user as _get_user_db, get_db
from app.services.live_service import live_manager
from uuid import uuid4
from datetime import datetime
import asyncio

# `ProfileUpdate` was previously imported directly. In some deployments
# it may be missing due to sync/branch mismatches; attempt a safe import
# and fall back to a minimal Pydantic model so the module import won't fail
try:
    from app.models import ProfileUpdate  # type: ignore
except Exception:
    from pydantic import BaseModel

    class ProfileUpdate(BaseModel):
        first_name: str | None = None
        last_name: str | None = None
        full_name: str | None = None
        profile_picture_url: str | None = None
        home_location: str | None = None
        work_location: str | None = None
        phone_number: str | None = None
from typing import Optional

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/session/me")
async def get_my_session(session: dict = Depends(get_authenticated_session)):
    """Return currently authenticated user identity, verification status, and effective role."""
    return {"success": True, "session": session}


@router.post("/auth/sync")
async def sync_authenticated_user(
    profile_data: dict = Body(...),
    session: dict = Depends(get_authenticated_session)
):
    """Sync authenticated Firebase or Telegram user profile into the database."""
    if not session.get("verified", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in via Google, Phone, or Telegram."
        )

    uid = session["user_id"]
    existing = UserService.get_user_profile(uid) or {}
    updates = {
        "email": session.get("email") or profile_data.get("email") or existing.get("email", ""),
        "phone_number": session.get("phone_number") or profile_data.get("phone_number") or existing.get("phone_number", ""),
        "first_name": profile_data.get("first_name") or session.get("name") or existing.get("first_name", ""),
        "last_name": profile_data.get("last_name") or existing.get("last_name", ""),
        "username": session.get("username") or profile_data.get("username") or existing.get("username", ""),
        "full_name": profile_data.get("full_name") or profile_data.get("first_name") or session.get("name") or existing.get("full_name", ""),
        "role": session.get("role", "user")
    }
    if profile_data.get("profile_picture_url"):
        updates["profile_picture_url"] = profile_data["profile_picture_url"]

    user_profile = UserService.create_or_update_user(uid, updates)
    UserService.log_activity(uid, "auth_sync", f"Synced profile via {session.get('auth_type')}")
    return {"success": True, "user": user_profile, "role": session.get("role")}


@router.post("/register", status_code=status.HTTP_200_OK)
async def register_user(user: User):
    try:
        user_data = {
            "first_name": user.first_name,
            "last_name": user.last_name or "",
            "username": user.username or "",
            "phone_number": user.phone_number or "",
            "full_name": user.full_name or user.first_name,
        }
        result = UserService.create_or_update_user(user.telegram_id, user_data)
        UserService.log_activity(user.telegram_id, "register", "User registered")
        return {"success": True, "user": result}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{telegram_id}/profile")
async def get_user_profile(telegram_id: str):
    try:
        profile = UserService.get_user_profile(telegram_id)
        if not profile:
            profile = UserService.create_or_update_user(telegram_id, {
                "first_name": "",
                "last_name": "",
                "username": "",
                "phone_number": "",
                "full_name": "",
            })
            UserService.log_activity(telegram_id, "auto_register", "Auto-created profile on first profile access")
        return {"success": True, "user": profile}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.put("/{telegram_id}/profile")
async def update_profile(
    telegram_id: str,
    profile_data: ProfileUpdate,
    session: dict = Depends(get_authenticated_session)
):
    """Update user name and/or profile picture. Names should match their FAYDA ID."""
    if not session.get("verified", False) and not session.get("role") in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in with Google or your phone to edit your profile."
        )
    try:
        updates = profile_data.model_dump(exclude_none=True)
        if not updates:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")
        success = UserService.update_profile(telegram_id, updates)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        UserService.log_activity(telegram_id, "profile_update", str(updates))
        return {
            "success": True,
            "message": "Profile updated. Please ensure your name matches your FAYDA ID.",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.put("/{telegram_id}/phone")
async def update_phone(
    telegram_id: str,
    phone_number: str,
    session: dict = Depends(get_authenticated_session)
):
    if not session.get("verified", False) and not session.get("role") in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in with Google or your phone to update your phone number."
        )
    try:
        success = UserService.update_phone_number(telegram_id, phone_number)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        return {"success": True, "message": "Phone number updated"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{telegram_id}/fayda/verify_and_save")
async def verify_and_save_fayda(
    telegram_id: str,
    req: FaydaVerificationRequest,
    session: dict = Depends(get_authenticated_session)
):
    """
    Automatically validate and save a user's Ethiopian Fayda National Digital ID (FIN).
    Checks FIN format, checksum, uniqueness, and marks user as FAYDA Verified immediately upon passing.
    """
    try:
        image_data = req.fayda_image or req.fayda_id_url or ""
        res = FaydaVerificationService.verify_and_save_fayda(
            telegram_id=telegram_id,
            fayda_number=req.fayda_id_number,
            fayda_image=image_data,
            full_name=req.full_name,
            qr_data=req.qr_data
        )
        if not res.get("success"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=res.get("error", "Fayda ID verification failed.")
            )
        return res
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{telegram_id}/fayda_id")
async def submit_fayda_id(
    telegram_id: str,
    payload: dict = Body(...),
    session: dict = Depends(get_authenticated_session)
):
    """
    Upload and verify FAYDA ID.
    If fayda_id_number is provided, executes automatic validity verification.
    """
    try:
        fayda_id_url = payload.get("fayda_id_url") or payload.get("fayda_image") or ""
        fayda_number = payload.get("fayda_id_number") or payload.get("fayda_number") or ""
        full_name = payload.get("full_name") or ""
        qr_data = payload.get("qr_data") or ""

        if fayda_number:
            res = FaydaVerificationService.verify_and_save_fayda(
                telegram_id=telegram_id,
                fayda_number=fayda_number,
                fayda_image=fayda_id_url,
                full_name=full_name,
                qr_data=qr_data
            )
            if not res.get("success"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=res.get("error", "Fayda ID verification failed.")
                )
            return res

        success = UserService.submit_fayda_id(telegram_id, fayda_id_url)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        UserService.log_activity(telegram_id, "fayda_id_submitted", "FAYDA ID uploaded for verification")
        return {
            "success": True,
            "message": "FAYDA ID submitted for verification."
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{telegram_id}/fayda_id/verify")
async def verify_fayda_id(telegram_id: str, admin_id: str = Depends(require_admin)):
    """Admin verifies a user's FAYDA ID manually if needed"""
    try:
        success = UserService.verify_fayda(telegram_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        UserService.log_activity(admin_id, "fayda_verified", f"Verified FAYDA ID for user {telegram_id}")
        return {"success": True, "message": "FAYDA ID verified"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{telegram_id}/bookings", tags=["Users"])
async def get_user_bookings(telegram_id: str):
    try:
        from app.services.booking_service import BookingService
        bookings = BookingService.get_user_bookings(telegram_id)
        return {"success": True, "bookings": bookings, "count": len(bookings)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# ---- Admin endpoints ----

@router.post("/request_admin")
async def request_admin(payload: dict | None = Body(None), telegram_id: str | None = Query(None)):
    """User requests admin access. If SuperAdmin/Developer identity, auto-grants SuperAdmin role."""
    try:
        resolved_telegram_id = (payload.get("telegram_id") if payload else None) or telegram_id
        if not resolved_telegram_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="telegram_id is required")

        # Auto-create user if they don't exist yet
        user = UserService.get_user_profile(resolved_telegram_id)
        if not user:
            UserService.create_or_update_user(resolved_telegram_id, {
                "first_name": "", "last_name": "", "username": "",
                "phone_number": "", "full_name": "",
            })
            UserService.log_activity(resolved_telegram_id, "auto_register", "Auto-created profile on admin request")
            user = UserService.get_user_profile(resolved_telegram_id)

        # Check env-derived superadmin identity
        db_user = _get_user_db(resolved_telegram_id)
        if _is_superadmin_identity(resolved_telegram_id, db_user):
            UserService.update_profile(resolved_telegram_id, {"role": "superadmin"})
            UserService.log_activity(resolved_telegram_id, "superadmin_granted", "SuperAdmin role automatically granted")
            return {"success": True, "message": "SuperAdmin access granted!", "role": "superadmin"}

        if user.get("role") in ["admin", "superadmin"]:
            return {"success": True, "message": "Already an admin", "role": user.get("role")}

        if user.get("role") == "admin_pending":
            return {"success": True, "message": "Admin access already requested. Awaiting SuperAdmin approval.", "role": "admin_pending"}

        UserService.update_profile(resolved_telegram_id, {"role": "admin_pending"})
        UserService.log_activity(resolved_telegram_id, "admin_request", f"User {resolved_telegram_id} requested admin access")

        # Create notification record for SuperAdmin (@truth_0314)
        notif_id = str(uuid4())
        notif = {
            "notification_id": notif_id,
            "type": "admin_request",
            "title": "🔔 Admin Access Request",
            "message": f"User {resolved_telegram_id} has requested Admin privileges.",
            "requester_id": resolved_telegram_id,
            "timestamp": datetime.now().isoformat(),
            "read": False
        }
        for target in ["@truth_0314", "truth_0314", "superadmin", "123456789"]:
            try:
                get_db().child("notifications").child(target).child(notif_id).set(notif)
            except Exception:
                pass

        # Broadcast live event to active SuperAdmin devices
        asyncio.create_task(live_manager.broadcast("admin_request_submitted", {
            "requester_id": resolved_telegram_id,
            "notification_id": notif_id,
            "message": f"User {resolved_telegram_id} requested Admin privileges.",
            "superadmin_id": "@truth_0314"
        }))

        return {"success": True, "message": "Admin access requested. SuperAdmin @truth_0314 notified in-app.", "role": "admin_pending"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{telegram_id}/notifications")
async def get_user_notifications(telegram_id: str):
    """Retrieve notifications for a specific user or SuperAdmin"""
    try:
        data = get_db().child("notifications").child(telegram_id).get().val() or {}
        if not data and (telegram_id.lower().replace("@", "") in ["truth_0314", "123456789"]):
            data = get_db().child("notifications").child("superadmin").get().val() or {}
        items = list(data.values()) if isinstance(data, dict) else []
        items.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return {"success": True, "notifications": items}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/approve_admin/{target_telegram_id}")
async def approve_admin(target_telegram_id: str, admin_id: str = Depends(require_superadmin)):
    """SuperAdmin approves an admin request"""
    try:
        user = UserService.get_user_profile(target_telegram_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        UserService.update_profile(target_telegram_id, {"role": "admin"})
        UserService.log_activity(admin_id, "approve_admin", f"Approved admin for {target_telegram_id}")
        return {"success": True, "message": f"User {target_telegram_id} is now an admin."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/revoke_admin/{target_telegram_id}")
async def revoke_admin(target_telegram_id: str, admin_id: str = Depends(require_superadmin)):
    """SuperAdmin revokes admin status"""
    try:
        UserService.update_profile(target_telegram_id, {"role": "user"})
        UserService.log_activity(admin_id, "revoke_admin", f"Revoked admin for {target_telegram_id}")
        return {"success": True, "message": f"Admin access revoked for {target_telegram_id}."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{telegram_id}/ban")
async def ban_user(telegram_id: str, admin_id: str = Depends(require_admin)):
    """Admin bans a user"""
    try:
        success = UserService.ban_user(telegram_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        UserService.log_activity(admin_id, "ban_user", f"Banned user {telegram_id}")
        return {"success": True, "message": f"User {telegram_id} has been banned."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{telegram_id}/unban")
async def unban_user(telegram_id: str, admin_id: str = Depends(require_admin)):
    """Admin unbans a user"""
    try:
        success = UserService.unban_user(telegram_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        UserService.log_activity(admin_id, "unban_user", f"Unbanned user {telegram_id}")
        return {"success": True, "message": f"User {telegram_id} has been unbanned."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/all/list")
async def list_all_users(admin_id: str = Depends(require_admin)):
    """Admin gets a list of all users"""
    try:
        users = UserService.get_all_users()
        return {"success": True, "users": users, "count": len(users)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{telegram_id}/activity")
async def record_user_activity(telegram_id: str, payload: dict = Body(...)):
    """Record custom user activity and live memory state"""
    try:
        action = payload.get("action", "user_action")
        details = payload.get("details", "")
        if isinstance(details, (dict, list)):
            import json
            details = json.dumps(details)
        UserService.log_activity(telegram_id, action, str(details))
        return {"success": True, "message": "Activity recorded"}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

