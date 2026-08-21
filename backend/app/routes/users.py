from fastapi import APIRouter, HTTPException, status, Depends, Body, Query, Request, Header
from typing import Optional, Dict, Any, List
from uuid import uuid4
from datetime import datetime
import asyncio

from app.services.user_service import UserService
from app.services.fayda_service import FaydaVerificationService
from app.services.booking_service import BookingService
from app.services.live_service import live_manager
from app.models import (
    User, UserResponse, FaydaVerificationRequest, ProfileUpdate,
    UserPreferences, NotificationReadRequest
)
from app.auth import (
    require_admin, require_superadmin, get_current_user,
    get_authenticated_session, require_user_access, _is_superadmin_identity,
    verify_telegram_init_data
)
from app.firebase_db import (
    get_user as _get_user_db, get_db, add_admin_audit_log,
    get_linked_uid_for_telegram
)
from app.limiter import limiter

router = APIRouter(prefix="/users", tags=["Users"])


def _resolve_verified_telegram_link(
    session: dict,
    requested_tg_id: Any,
    init_data_header: Optional[str],
) -> Optional[str]:
    """
    Determine which Telegram ID the caller is allowed to link to their account.

    A Telegram ID may ONLY be linked when its ownership has been proven by a
    cryptographically verified signature, i.e. either:
      - the current session IS a verified Telegram session (signed initData), or
      - the request carries a valid X-Telegram-Init-Data header for that ID, or
      - the caller's account already owns that telegram_link entry (re-sync).

    Returns the verified Telegram ID to link, or None if nothing to link.
    Raises 403 if an unverified/foreign claim is attempted.
    """
    uid = str(session.get("user_id", ""))

    # 1. Establish what Telegram identity (if any) is proven for this caller.
    verified_tg: Optional[str] = None
    if session.get("auth_type") == "telegram" and session.get("telegram_id"):
        verified_tg = str(session["telegram_id"])
    elif init_data_header:
        parsed = verify_telegram_init_data(init_data_header)
        if parsed:
            verified_tg = str(parsed["telegram_id"])

    target = str(requested_tg_id).strip() if requested_tg_id else None

    # 2. Implicit self-link during auth/sync from a Telegram session.
    if session.get("auth_type") == "telegram" and not target and verified_tg:
        return verified_tg

    if not target:
        return None

    # 3. Direct proof of ownership.
    if verified_tg == target:
        return target

    # 4. Re-affirming a link this account already owns (idempotent re-sync).
    existing_owner = get_linked_uid_for_telegram(target)
    if existing_owner and existing_owner == uid:
        return target

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Telegram linking requires signing in from Telegram with that account.",
    )


@router.get("/session/me")
async def get_my_session(session: dict = Depends(get_authenticated_session)):
    """Return currently authenticated user identity, verification status, effective role, and preferences."""
    if session.get("verified"):
        user_id = session["user_id"]
        profile = UserService.get_user_profile(user_id) or {}
        session["preferences"] = profile.get("preferences") or {}
    return {"success": True, "session": session}


@router.post("/auth/sync")
@limiter.limit("10/minute")
async def sync_authenticated_user(
    request: Request,
    profile_data: dict = Body(...),
    x_telegram_init_data: Optional[str] = Header(None, alias="X-Telegram-Init-Data"),
    session: dict = Depends(get_current_user)
):
    """Sync authenticated Firebase or Telegram user profile into the database with optional account linking."""
    uid = session["user_id"]
    existing = UserService.get_user_profile(uid) or {}

    updates = {
        "email": session.get("email") or profile_data.get("email") or existing.get("email", ""),
        "phone_number": session.get("phone_number") or profile_data.get("phone_number") or existing.get("phone_number", ""),
        "first_name": profile_data.get("first_name") or session.get("name") or existing.get("first_name", ""),
        "last_name": profile_data.get("last_name") or existing.get("last_name", ""),
        "username": session.get("username") or profile_data.get("username") or existing.get("username", ""),
        "full_name": profile_data.get("full_name") or profile_data.get("first_name") or session.get("name") or existing.get("full_name", ""),
        "role": session.get("role", existing.get("role", "user")),
        "last_login_at": datetime.now().isoformat()
    }
    if profile_data.get("profile_picture_url"):
        updates["profile_picture_url"] = profile_data["profile_picture_url"]

    # Account linking: only when ownership of the Telegram ID is cryptographically proven.
    tg_to_link = _resolve_verified_telegram_link(
        session,
        profile_data.get("telegram_id"),
        x_telegram_init_data,
    )
    if tg_to_link:
        link_result = UserService.link_telegram_account(
            uid, tg_to_link, telegram_data=profile_data, verified_tg_id=tg_to_link
        )
        if not link_result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=link_result.get("error", "Telegram linking failed.")
            )
        updates["telegram_id"] = tg_to_link

    user_profile = UserService.create_or_update_user(uid, updates)
    UserService.log_activity(uid, "auth_sync", f"Synced profile via {session.get('auth_type')}")
    return {"success": True, "user": user_profile, "role": session.get("role")}


# ── Canonical /users/me/... Endpoints ──────────────────────────────────────────

@router.get("/me/profile")
async def get_my_profile(session: dict = Depends(get_current_user)):
    """Get current authenticated user's profile."""
    uid = session["user_id"]
    profile = UserService.get_user_profile(uid)
    if not profile:
        profile = UserService.create_or_update_user(uid, {
            "first_name": session.get("name", "User"),
            "email": session.get("email", ""),
            "phone_number": session.get("phone_number", "")
        })
    return {"success": True, "user": profile}


@router.put("/me/profile")
async def update_my_profile(
    profile_data: ProfileUpdate,
    x_telegram_init_data: Optional[str] = Header(None, alias="X-Telegram-Init-Data"),
    session: dict = Depends(get_current_user)
):
    """Update current user's profile."""
    uid = session["user_id"]
    updates = profile_data.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    # Telegram linking: only when ownership of that Telegram ID is proven.
    requested_tg = updates.pop("telegram_id", None)
    tg_to_link = _resolve_verified_telegram_link(session, requested_tg, x_telegram_init_data)
    if tg_to_link:
        link_result = UserService.link_telegram_account(uid, tg_to_link, verified_tg_id=tg_to_link)
        if not link_result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=link_result.get("error", "Telegram linking failed.")
            )
        updates["telegram_id"] = tg_to_link

    UserService.update_profile(uid, updates)
    UserService.log_activity(uid, "profile_update", str(updates))
    updated = UserService.get_user_profile(uid)
    return {"success": True, "message": "Profile updated successfully.", "user": updated}


@router.get("/me/preferences")
async def get_my_preferences(session: dict = Depends(get_current_user)):
    """Get current user's travel and notification preferences."""
    uid = session["user_id"]
    prefs = UserService.get_preferences(uid)
    return {"success": True, "preferences": prefs}


@router.put("/me/preferences")
async def update_my_preferences(
    preferences: UserPreferences,
    session: dict = Depends(get_current_user)
):
    """Update current user's preferences."""
    uid = session["user_id"]
    saved_prefs = UserService.update_preferences(uid, preferences.model_dump())
    UserService.log_activity(uid, "preferences_update", str(saved_prefs))
    return {"success": True, "message": "Preferences updated.", "preferences": saved_prefs}


@router.get("/me/rides")
async def get_my_rides(
    status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    cursor: Optional[str] = None,
    session: dict = Depends(get_current_user)
):
    """Get ride history for current authenticated user with pagination and optional status filter."""
    uid = session["user_id"]
    return UserService.get_user_rides(uid, status_filter=status, limit=limit, cursor=cursor)


@router.get("/me/bookings")
async def get_my_bookings(session: dict = Depends(get_current_user)):
    """Get all bookings for current authenticated user."""
    uid = session["user_id"]
    bookings = BookingService.get_user_bookings(uid)
    # If user has a linked telegram_id, include those bookings too
    tg_id = session.get("telegram_id")
    if tg_id and str(tg_id) != str(uid):
        tg_bookings = BookingService.get_user_bookings(str(tg_id))
        existing_ids = {b.get("booking_id") for b in bookings}
        for b in tg_bookings:
            if b.get("booking_id") not in existing_ids:
                bookings.append(b)
    bookings.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return {"success": True, "bookings": bookings, "count": len(bookings)}


@router.get("/me/notifications")
async def get_my_notifications(session: dict = Depends(get_current_user)):
    """Get notifications for current user."""
    uid = session["user_id"]
    notifications = UserService.get_user_notifications(uid)
    return {"success": True, "notifications": notifications, "count": len(notifications)}


@router.post("/me/notifications/read")
async def mark_my_notifications_read(
    req: NotificationReadRequest,
    session: dict = Depends(get_current_user)
):
    """Mark one or all notifications as read."""
    uid = session["user_id"]
    UserService.mark_notifications_read(uid, notification_id=req.notification_id, mark_all=req.all or False)
    return {"success": True, "message": "Notification status updated"}


# ── Path-based Endpoints (Guarded against IDOR) ────────────────────────────────

@router.get("/{telegram_id}/profile")
async def get_user_profile_by_id(
    telegram_id: str,
    session: dict = Depends(require_user_access)
):
    """Retrieve profile by path ID (Guarded against IDOR: Owner or Admin only)."""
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
async def update_profile_by_id(
    telegram_id: str,
    profile_data: ProfileUpdate,
    session: dict = Depends(require_user_access)
):
    """Update profile by path ID (Guarded against IDOR: Owner or Admin only)."""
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
async def update_phone_by_id(
    telegram_id: str,
    phone_number: str,
    session: dict = Depends(require_user_access)
):
    """Update phone by path ID (Guarded against IDOR: Owner or Admin only)."""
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
    session: dict = Depends(require_user_access)
):
    """Automatically validate and save Ethiopian Fayda National Digital ID (Owner or Admin only)."""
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
    session: dict = Depends(require_user_access)
):
    """Upload and verify FAYDA ID (Owner or Admin only)."""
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
async def verify_fayda_id_admin(telegram_id: str, admin_id: str = Depends(require_admin)):
    """Admin verifies a user's FAYDA ID manually."""
    try:
        success = UserService.verify_fayda(telegram_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        UserService.log_activity(admin_id, "fayda_verified", f"Verified FAYDA ID for user {telegram_id}")
        add_admin_audit_log(admin_id, "verify_fayda", telegram_id, f"Verified FAYDA for {telegram_id}")
        return {"success": True, "message": "FAYDA ID verified"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{telegram_id}/bookings")
async def get_user_bookings_by_id(
    telegram_id: str,
    session: dict = Depends(require_user_access)
):
    """Retrieve bookings for a specific user (Owner or Admin only)."""
    try:
        bookings = BookingService.get_user_bookings(telegram_id)
        return {"success": True, "bookings": bookings, "count": len(bookings)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{telegram_id}/notifications")
async def get_user_notifications_by_id(
    telegram_id: str,
    session: dict = Depends(require_user_access)
):
    """Retrieve notifications for a specific user (Owner or Admin only)."""
    try:
        notifications = UserService.get_user_notifications(telegram_id)
        return {"success": True, "notifications": notifications, "count": len(notifications)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{telegram_id}/activity")
async def record_user_activity_by_id(
    telegram_id: str,
    payload: dict = Body(...),
    session: dict = Depends(require_user_access)
):
    """Record user activity (Owner or Admin only)."""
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


# ── Admin Request & Role Flows ─────────────────────────────────────────────────

@router.post("/request_admin")
@limiter.limit("10/minute")
async def request_admin(
    request: Request,
    payload: dict | None = Body(None),
    telegram_id: str | None = Query(None),
    session: dict = Depends(get_current_user)
):
    """
    User requests admin access. Must be authenticated with a verified session.
    If SuperAdmin/Developer identity, auto-grants SuperAdmin role.
    Logs role change in admin_audit_log.
    """
    try:
        user_id = session["user_id"]
        db_user = _get_user_db(user_id) or {}

        # Check env-derived superadmin identity
        if _is_superadmin_identity(user_id, db_user):
            UserService.update_profile(user_id, {"role": "superadmin"})
            UserService.log_activity(user_id, "superadmin_granted", "SuperAdmin role automatically granted")
            add_admin_audit_log("system", "superadmin_auto_granted", user_id, "SuperAdmin role automatically granted via identity match")
            return {"success": True, "message": "SuperAdmin access granted!", "role": "superadmin"}

        current_role = db_user.get("role", "user")
        if current_role in ["admin", "superadmin"]:
            return {"success": True, "message": "Already an admin", "role": current_role}

        if current_role == "admin_pending":
            return {"success": True, "message": "Admin access already requested. Awaiting SuperAdmin approval.", "role": "admin_pending"}

        UserService.update_profile(user_id, {"role": "admin_pending"})
        UserService.log_activity(user_id, "admin_request", f"User {user_id} requested admin access")
        add_admin_audit_log(user_id, "request_admin", user_id, f"User {user_id} requested admin privileges")

        # Create notification record for SuperAdmin
        notif_id = str(uuid4())
        notif = {
            "notification_id": notif_id,
            "type": "admin_request",
            "title": "🔔 Admin Access Request",
            "message": f"User {user_id} has requested Admin privileges.",
            "requester_id": user_id,
            "timestamp": datetime.now().isoformat(),
            "read": False
        }
        for target in ["@truth_0314", "truth_0314", "superadmin", "123456789"]:
            try:
                get_db().child("notifications").child(target).child(notif_id).set(notif)
            except Exception:
                pass

        # Broadcast live event
        asyncio.create_task(live_manager.broadcast("admin_request_submitted", {
            "requester_id": user_id,
            "notification_id": notif_id,
            "message": f"User {user_id} requested Admin privileges.",
            "superadmin_id": "@truth_0314"
        }))

        return {"success": True, "message": "Admin access requested. SuperAdmin @truth_0314 notified in-app.", "role": "admin_pending"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/approve_admin/{target_telegram_id}")
async def approve_admin(target_telegram_id: str, admin_id: str = Depends(require_superadmin)):
    """SuperAdmin approves an admin request. Logs in admin_audit_log."""
    try:
        user = UserService.get_user_profile(target_telegram_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        UserService.update_profile(target_telegram_id, {"role": "admin"})
        UserService.log_activity(admin_id, "approve_admin", f"Approved admin for {target_telegram_id}")
        add_admin_audit_log(admin_id, "approve_admin", target_telegram_id, f"Approved admin role for {target_telegram_id}")
        return {"success": True, "message": f"User {target_telegram_id} is now an admin."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/revoke_admin/{target_telegram_id}")
async def revoke_admin(target_telegram_id: str, admin_id: str = Depends(require_superadmin)):
    """SuperAdmin revokes admin status. Logs in admin_audit_log."""
    try:
        UserService.update_profile(target_telegram_id, {"role": "user"})
        UserService.log_activity(admin_id, "revoke_admin", f"Revoked admin for {target_telegram_id}")
        add_admin_audit_log(admin_id, "revoke_admin", target_telegram_id, f"Revoked admin role for {target_telegram_id}")
        return {"success": True, "message": f"Admin access revoked for {target_telegram_id}."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{telegram_id}/ban")
async def ban_user_endpoint(telegram_id: str, admin_id: str = Depends(require_admin)):
    """Admin bans a user."""
    try:
        success = UserService.ban_user(telegram_id, admin_id=admin_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        UserService.log_activity(admin_id, "ban_user", f"Banned user {telegram_id}")
        return {"success": True, "message": f"User {telegram_id} has been banned."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{telegram_id}/unban")
async def unban_user_endpoint(telegram_id: str, admin_id: str = Depends(require_admin)):
    """Admin unbans a user."""
    try:
        success = UserService.unban_user(telegram_id, admin_id=admin_id)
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
