from datetime import datetime
from uuid import uuid4
from typing import Optional, Dict, Any, List
from app.firebase_db import (
    create_user, get_user, get_db,
    get_linked_uid_for_telegram, set_telegram_link,
    user_rides_ref, notifications_ref, add_admin_audit_log
)
from app.services.excel_service import ExcelService
from app.services.live_service import live_manager
import asyncio

class UserService:
    @staticmethod
    def _sync_user(user_record: dict):
        try:
            ExcelService.sync_user_to_excel(user_record)
            # Schedule live event broadcast if event loop is running
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(live_manager.broadcast("profile_updated", user_record))
            except RuntimeError:
                pass
        except Exception as e:
            print(f"Excel / Live sync warning: {e}")

    @staticmethod
    def create_or_update_user(user_id: str, user_data: dict) -> dict:
        """Create new canonical user or update existing user record."""
        existing_user = get_user(user_id) or {}

        # Merge preferences
        existing_prefs = existing_user.get("preferences") or {}
        new_prefs = user_data.get("preferences") or {}
        merged_prefs = {
            "home_location": new_prefs.get("home_location", existing_prefs.get("home_location", "")),
            "work_location": new_prefs.get("work_location", existing_prefs.get("work_location", "")),
            "preferred_payment_method": new_prefs.get("preferred_payment_method", existing_prefs.get("preferred_payment_method", "telebirr")),
            "notify_new_rides": new_prefs.get("notify_new_rides", existing_prefs.get("notify_new_rides", True)),
            "notify_promotions": new_prefs.get("notify_promotions", existing_prefs.get("notify_promotions", True)),
            "preferred_departure_window": new_prefs.get("preferred_departure_window", existing_prefs.get("preferred_departure_window", "any")),
        }

        user_record = {
            "uid": user_data.get("uid") or existing_user.get("uid") or user_id,
            "telegram_id": user_data.get("telegram_id") or existing_user.get("telegram_id", "") or (user_id if str(user_id).startswith("test_") or str(user_id).isdigit() else ""),
            "email": user_data.get("email") or existing_user.get("email", ""),
            "first_name": user_data.get("first_name", existing_user.get("first_name", "")),
            "last_name": user_data.get("last_name", existing_user.get("last_name", "")),
            "username": user_data.get("username", existing_user.get("username", "")),
            "phone_number": user_data.get("phone_number", existing_user.get("phone_number", "")),
            "full_name": user_data.get("full_name", existing_user.get("full_name", "")),
            "created_at": existing_user.get("created_at") or datetime.now().isoformat(),
            "last_login_at": user_data.get("last_login_at") or existing_user.get("last_login_at") or datetime.now().isoformat(),
            "rides_completed": user_data.get("rides_completed", existing_user.get("rides_completed", 0)),
            "rating": user_data.get("rating", existing_user.get("rating", 0)),
            "role": user_data.get("role", existing_user.get("role", "user")),
            "profile_picture_url": user_data.get("profile_picture_url", existing_user.get("profile_picture_url", "")),
            "fayda_id_url": user_data.get("fayda_id_url", existing_user.get("fayda_id_url", "")),
            "fayda_id_number": user_data.get("fayda_id_number", existing_user.get("fayda_id_number", "")),
            "fayda_id_formatted": user_data.get("fayda_id_formatted", existing_user.get("fayda_id_formatted", "")),
            "fayda_verified": user_data.get("fayda_verified", existing_user.get("fayda_verified", False)),
            "fayda_verified_at": user_data.get("fayda_verified_at", existing_user.get("fayda_verified_at", "")),
            "fayda_verification_method": user_data.get("fayda_verification_method", existing_user.get("fayda_verification_method", "")),
            "is_banned": user_data.get("is_banned", existing_user.get("is_banned", False)),
            "banned": user_data.get("is_banned", existing_user.get("is_banned", False)),
            "preferences": merged_prefs,
        }

        create_user(user_id, user_record)

        # If telegram_id is provided and user_id is a Firebase UID, maintain reverse link
        tg_id = user_record.get("telegram_id")
        if tg_id and str(tg_id) != str(user_id):
            set_telegram_link(str(tg_id), str(user_id))

        UserService._sync_user(user_record)
        return user_record

    @staticmethod
    def get_user_profile(user_id: str) -> dict | None:
        """Get canonical user profile information by UID or Telegram ID."""
        user = get_user(user_id)
        if not user:
            return None

        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        prefs = user.get("preferences") or {}

        return {
            "uid": canonical_id,
            "user_id": canonical_id,
            "telegram_id": user.get("telegram_id", ""),
            "email": user.get("email", ""),
            "first_name": user.get("first_name", ""),
            "last_name": user.get("last_name", ""),
            "username": user.get("username", ""),
            "phone_number": user.get("phone_number", ""),
            "full_name": user.get("full_name", "") or f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
            "rides_completed": user.get("rides_completed", 0),
            "rating": user.get("rating", 0),
            "verified": user.get("fayda_verified", False),
            "member_since": user.get("created_at", ""),
            "created_at": user.get("created_at", ""),
            "last_login_at": user.get("last_login_at", ""),
            "role": user.get("role", "user"),
            "profile_picture_url": user.get("profile_picture_url", ""),
            "fayda_id_url": user.get("fayda_id_url", ""),
            "fayda_id_number": user.get("fayda_id_number", ""),
            "fayda_id_formatted": user.get("fayda_id_formatted", ""),
            "fayda_verified": user.get("fayda_verified", False),
            "fayda_verified_at": user.get("fayda_verified_at", ""),
            "fayda_verification_method": user.get("fayda_verification_method", ""),
            "is_banned": user.get("is_banned", False) or user.get("banned", False),
            "banned": user.get("is_banned", False) or user.get("banned", False),
            "preferences": {
                "home_location": prefs.get("home_location", ""),
                "work_location": prefs.get("work_location", ""),
                "preferred_payment_method": prefs.get("preferred_payment_method", "telebirr"),
                "notify_new_rides": prefs.get("notify_new_rides", True),
                "notify_promotions": prefs.get("notify_promotions", True),
                "preferred_departure_window": prefs.get("preferred_departure_window", "any"),
            }
        }

    @staticmethod
    def update_profile(user_id: str, updates: dict) -> bool:
        """Update user profile fields (name, picture, preferences, etc.)"""
        user = get_user(user_id)
        if not user:
            user = UserService.create_or_update_user(user_id, {"first_name": "User"})

        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        clean_updates = {k: v for k, v in updates.items() if v is not None}
        if clean_updates:
            # Handle preferences update if passed
            if "preferences" in clean_updates and isinstance(clean_updates["preferences"], dict):
                current_prefs = user.get("preferences") or {}
                current_prefs.update(clean_updates["preferences"])
                clean_updates["preferences"] = current_prefs

            get_db().child("users").child(canonical_id).update(clean_updates)
            updated_user = get_user(canonical_id)
            UserService._sync_user(updated_user)
        return True

    @staticmethod
    def update_phone_number(user_id: str, phone_number: str) -> bool:
        """Update user phone number"""
        user = get_user(user_id)
        if not user:
            return False
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        get_db().child("users").child(canonical_id).update({"phone_number": phone_number})
        updated_user = get_user(canonical_id)
        UserService._sync_user(updated_user)
        return True

    @staticmethod
    def ban_user(user_id: str, admin_id: str = "system") -> bool:
        """Ban a user and log in audit log"""
        user = get_user(user_id)
        if not user:
            return False
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        get_db().child("users").child(canonical_id).update({"is_banned": True, "banned": True})
        add_admin_audit_log(admin_id, "ban_user", canonical_id, f"Banned user {canonical_id}")
        updated_user = get_user(canonical_id)
        UserService._sync_user(updated_user)
        return True

    @staticmethod
    def unban_user(user_id: str, admin_id: str = "system") -> bool:
        """Unban a user and log in audit log"""
        user = get_user(user_id)
        if not user:
            return False
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        get_db().child("users").child(canonical_id).update({"is_banned": False, "banned": False})
        add_admin_audit_log(admin_id, "unban_user", canonical_id, f"Unbanned user {canonical_id}")
        updated_user = get_user(canonical_id)
        UserService._sync_user(updated_user)
        return True

    @staticmethod
    def link_telegram_account(
        uid: str,
        telegram_id: str,
        telegram_data: dict | None = None,
        verified_tg_id: str | None = None,
    ) -> dict:
        """
        Link a Telegram account to a canonical Firebase UID.
        Merges existing standalone records without losing bookings or ride history.

        SECURITY: verified_tg_id must equal telegram_id and must originate from a
        cryptographically verified Telegram session (signed initData). This prevents
        an attacker from claiming someone else's Telegram identity by simply
        submitting their ID in a profile update.
        """
        if not uid or not telegram_id:
            return {"success": False, "error": "Both uid and telegram_id are required"}

        str_tg_id = str(telegram_id)
        str_uid = str(uid)

        if not verified_tg_id or str(verified_tg_id) != str_tg_id:
            return {
                "success": False,
                "error": "Telegram linking requires a verified Telegram session for that account.",
            }

        # 1. Update reverse index
        set_telegram_link(str_tg_id, str_uid)

        # 2. Check if a standalone record existed under users/{telegram_id}
        standalone = get_db().child("users").child(str_tg_id).get().val()
        target_user = get_db().child("users").child(str_uid).get().val() or {}

        merged_updates = {
            "telegram_id": str_tg_id,
            "uid": str_uid
        }

        if standalone and isinstance(standalone, dict) and str_tg_id != str_uid:
            if not target_user.get("fayda_verified") and standalone.get("fayda_verified"):
                merged_updates["fayda_verified"] = True
                merged_updates["fayda_id_number"] = standalone.get("fayda_id_number", "")
                merged_updates["fayda_id_formatted"] = standalone.get("fayda_id_formatted", "")
                merged_updates["fayda_verified_at"] = standalone.get("fayda_verified_at", "")
            
            merged_updates["rides_completed"] = max(
                target_user.get("rides_completed", 0),
                standalone.get("rides_completed", 0)
            )

            # Copy user_rides from standalone to canonical UID
            old_rides = get_db().child("user_rides").child(str_tg_id).get().val() or {}
            if isinstance(old_rides, dict):
                for r_id, r_data in old_rides.items():
                    get_db().child("user_rides").child(str_uid).child(r_id).set(r_data)

            # Copy notifications
            old_notifs = get_db().child("notifications").child(str_tg_id).get().val() or {}
            if isinstance(old_notifs, dict):
                for n_id, n_data in old_notifs.items():
                    get_db().child("notifications").child(str_uid).child(n_id).set(n_data)

        if telegram_data:
            if "username" in telegram_data and not target_user.get("username"):
                merged_updates["username"] = telegram_data["username"]
            if "first_name" in telegram_data and not target_user.get("first_name"):
                merged_updates["first_name"] = telegram_data["first_name"]
            if "last_name" in telegram_data and not target_user.get("last_name"):
                merged_updates["last_name"] = telegram_data["last_name"]

        get_db().child("users").child(str_uid).update(merged_updates)
        UserService.log_activity(str_uid, "account_linked", f"Linked Telegram ID {str_tg_id}")
        return {"success": True, "uid": str_uid, "telegram_id": str_tg_id}

    @staticmethod
    def get_preferences(user_id: str) -> dict:
        """Get user preferences"""
        user = get_user(user_id) or {}
        prefs = user.get("preferences") or {}
        return {
            "home_location": prefs.get("home_location", ""),
            "work_location": prefs.get("work_location", ""),
            "preferred_payment_method": prefs.get("preferred_payment_method", "telebirr"),
            "notify_new_rides": prefs.get("notify_new_rides", True),
            "notify_promotions": prefs.get("notify_promotions", True),
            "preferred_departure_window": prefs.get("preferred_departure_window", "any"),
        }

    @staticmethod
    def update_preferences(user_id: str, prefs_dict: dict) -> dict:
        """Persist user preferences under users/{uid}.preferences"""
        user = get_user(user_id)
        if not user:
            user = UserService.create_or_update_user(user_id, {"first_name": "User"})
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id

        current = user.get("preferences") or {}
        current.update(prefs_dict)
        get_db().child("users").child(canonical_id).child("preferences").set(current)
        return current

    @staticmethod
    def record_user_ride(user_id: str, ride_id: str, ride_entry: dict):
        """Index a ride under user_rides/{uid}/{ride_id}"""
        if not user_id or not ride_id:
            return
        user = get_user(user_id) or {}
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        entry = {
            "ride_id": ride_id,
            "trip_id": ride_entry.get("trip_id", ""),
            "booking_id": ride_entry.get("booking_id", ride_id),
            "status": ride_entry.get("status") or ride_entry.get("booking_status", "pending"),
            "seats": ride_entry.get("seats") or ride_entry.get("seats_booked", 1),
            "amount": float(ride_entry.get("amount") or ride_entry.get("total_amount", 0)),
            "booked_at": ride_entry.get("booked_at") or ride_entry.get("created_at", datetime.now().isoformat()),
        }
        get_db().child("user_rides").child(canonical_id).child(ride_id).set(entry)

    @staticmethod
    def get_user_rides(user_id: str, status_filter: Optional[str] = None, limit: int = 50, cursor: Optional[str] = None) -> dict:
        """Fetch indexed ride history from user_rides/{uid}, joined with trip details."""
        user = get_user(user_id) or {}
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        telegram_id = user.get("telegram_id", "")

        # Read user_rides for canonical_id and telegram_id if separate
        rides_dict = get_db().child("user_rides").child(canonical_id).get().val() or {}
        if telegram_id and telegram_id != canonical_id:
            tg_rides = get_db().child("user_rides").child(telegram_id).get().val() or {}
            if isinstance(tg_rides, dict):
                for k, v in tg_rides.items():
                    if k not in rides_dict:
                        rides_dict[k] = v

        # Also fallback to bookings if user_rides is empty
        if not rides_dict:
            all_bookings = get_db().child("bookings").get().val() or {}
            if isinstance(all_bookings, dict):
                for bid, b in all_bookings.items():
                    if str(b.get("user_telegram_id", "")) in (canonical_id, telegram_id, user_id):
                        rides_dict[bid] = {
                            "ride_id": bid,
                            "booking_id": bid,
                            "trip_id": b.get("trip_id", ""),
                            "status": b.get("booking_status", "pending"),
                            "seats": b.get("seats_booked", 1),
                            "amount": float(b.get("total_amount", 0)),
                            "booked_at": b.get("created_at", ""),
                        }

        # Join with trip data
        trips_data = get_db().child("trips").get().val() or {}
        items = []
        for r_id, r in rides_dict.items():
            if not isinstance(r, dict):
                continue
            t = trips_data.get(r.get("trip_id", ""), {})
            item = {
                "ride_id": r_id,
                "booking_id": r.get("booking_id", r_id),
                "trip_id": r.get("trip_id", ""),
                "status": r.get("status", "pending"),
                "seats": r.get("seats", 1),
                "amount": r.get("amount", 0.0),
                "booked_at": r.get("booked_at", ""),
                "origin": t.get("origin", ""),
                "destination": t.get("destination", ""),
                "departure_date": t.get("departure_date", ""),
                "departure_time": t.get("departure_time", ""),
                "arrival_time": t.get("arrival_time", ""),
                "driver_name": t.get("driver_name", ""),
                "driver_phone": t.get("driver_phone", ""),
                "vehicle_info": t.get("vehicle_info", ""),
            }
            if status_filter and item["status"].lower() != status_filter.lower():
                continue
            items.append(item)

        items.sort(key=lambda x: x.get("booked_at", ""), reverse=True)

        # Pagination with cursor (offset or booked_at)
        start_idx = 0
        if cursor:
            try:
                start_idx = int(cursor)
            except ValueError:
                for idx, it in enumerate(items):
                    if it["ride_id"] == cursor or it["booked_at"] == cursor:
                        start_idx = idx + 1
                        break

        paginated = items[start_idx:start_idx + limit]
        next_cursor = str(start_idx + len(paginated)) if (start_idx + len(paginated) < len(items)) else None

        return {
            "success": True,
            "rides": paginated,
            "total_count": len(items),
            "limit": limit,
            "next_cursor": next_cursor
        }

    @staticmethod
    def add_notification(user_id: str, notif_data: dict) -> dict:
        """Write notification row under notifications/{uid}/{notification_id}"""
        user = get_user(user_id) or {}
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        notif_id = notif_data.get("notification_id") or f"notif_{uuid4().hex[:10]}"
        record = {
            "notification_id": notif_id,
            "type": notif_data.get("type", "general"),
            "title": notif_data.get("title", ""),
            "message": notif_data.get("message", ""),
            "read": notif_data.get("read", False),
            "created_at": notif_data.get("created_at") or datetime.now().isoformat(),
            "timestamp": notif_data.get("created_at") or datetime.now().isoformat(),
            "sender": notif_data.get("sender", "system"),
        }
        get_db().child("notifications").child(canonical_id).child(notif_id).set(record)
        return record

    @staticmethod
    def get_user_notifications(user_id: str) -> list:
        """Retrieve notifications for user"""
        user = get_user(user_id) or {}
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        telegram_id = user.get("telegram_id", "")

        data = get_db().child("notifications").child(canonical_id).get().val() or {}
        if not data and telegram_id:
            data = get_db().child("notifications").child(telegram_id).get().val() or {}
        if not data and (canonical_id.lower().replace("@", "") in ["truth_0314", "123456789"]):
            data = get_db().child("notifications").child("superadmin").get().val() or {}

        items = list(data.values()) if isinstance(data, dict) else []
        items.sort(key=lambda x: x.get("created_at") or x.get("timestamp", ""), reverse=True)
        return items

    @staticmethod
    def mark_notifications_read(user_id: str, notification_id: Optional[str] = None, mark_all: bool = False) -> bool:
        """Mark one or all notifications as read"""
        user = get_user(user_id) or {}
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        
        if mark_all:
            data = get_db().child("notifications").child(canonical_id).get().val() or {}
            if isinstance(data, dict):
                for nid in data.keys():
                    get_db().child("notifications").child(canonical_id).child(nid).update({"read": True})
            return True
        elif notification_id:
            get_db().child("notifications").child(canonical_id).child(notification_id).update({"read": True})
            return True
        return False

    @staticmethod
    def submit_fayda_id(user_id: str, fayda_id_url: str) -> bool:
        """Store FAYDA ID image URL for a user"""
        user = get_user(user_id)
        if not user:
            return False
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        get_db().child("users").child(canonical_id).update({
            "fayda_id_url": fayda_id_url,
            "fayda_verified": False,
        })
        updated_user = get_user(canonical_id)
        UserService._sync_user(updated_user)
        return True

    @staticmethod
    def verify_fayda(user_id: str) -> bool:
        """Admin verifies a user's FAYDA ID"""
        user = get_user(user_id)
        if not user:
            return False
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        now_iso = datetime.now().isoformat()
        get_db().child("users").child(canonical_id).update({
            "fayda_verified": True,
            "fayda_verified_at": now_iso
        })
        updated_user = get_user(canonical_id)
        UserService._sync_user(updated_user)
        return True

    @staticmethod
    def get_all_users() -> list:
        """Get all users for admin panel"""
        users = get_db().child("users").get().val()
        if not users:
            return []
        return list(users.values())

    @staticmethod
    def increment_rides_completed(user_id: str) -> bool:
        """Increment completed rides counter"""
        user = get_user(user_id)
        if not user:
            return False
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        current = user.get("rides_completed", 0)
        get_db().child("users").child(canonical_id).update({"rides_completed": current + 1})
        return True

    @staticmethod
    def log_activity(user_id: str, action: str, details: str = ""):
        """Log user activity"""
        user = get_user(user_id) or {}
        canonical_id = user.get("uid") or user.get("telegram_id") or user_id
        log_id = f"log_{datetime.now().strftime('%Y%m%d%H%M%S')}_{canonical_id}"
        log_entry = {
            "user_telegram_id": canonical_id,
            "user_id": canonical_id,
            "action": action,
            "details": details,
            "timestamp": datetime.now().isoformat(),
        }
        get_db().child("activity_logs").child(log_id).set(log_entry)
        return log_entry
