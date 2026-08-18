from datetime import datetime
from app.firebase_db import create_user, get_user, get_db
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
    def create_or_update_user(telegram_id: str, user_data: dict) -> dict:
        """Create new user or update existing user"""
        existing_user = get_user(telegram_id)

        user_record = {
            "telegram_id": telegram_id,
            "first_name": user_data.get("first_name", existing_user.get("first_name", "") if existing_user else ""),
            "last_name": user_data.get("last_name", existing_user.get("last_name", "") if existing_user else ""),
            "username": user_data.get("username", existing_user.get("username", "") if existing_user else ""),
            "phone_number": user_data.get("phone_number", existing_user.get("phone_number", "") if existing_user else ""),
            "created_at": existing_user.get("created_at") if existing_user else datetime.now().isoformat(),
            "rides_created": existing_user.get("rides_created", 0) if existing_user else 0,
            "rides_joined": existing_user.get("rides_joined", 0) if existing_user else 0,
            "rides_completed": existing_user.get("rides_completed", 0) if existing_user else 0,
            "rating": existing_user.get("rating", 0) if existing_user else 0,
            "verified": existing_user.get("verified", False) if existing_user else False,
            "role": user_data.get("role", existing_user.get("role", "user") if existing_user else "user"),
            "profile_picture_url": user_data.get("profile_picture_url", existing_user.get("profile_picture_url", "") if existing_user else ""),
            "fayda_id_url": user_data.get("fayda_id_url", existing_user.get("fayda_id_url", "") if existing_user else ""),
            "fayda_id_number": user_data.get("fayda_id_number", existing_user.get("fayda_id_number", "") if existing_user else ""),
            "fayda_id_formatted": user_data.get("fayda_id_formatted", existing_user.get("fayda_id_formatted", "") if existing_user else ""),
            "fayda_verified": user_data.get("fayda_verified", existing_user.get("fayda_verified", False) if existing_user else False),
            "fayda_verified_at": user_data.get("fayda_verified_at", existing_user.get("fayda_verified_at", "") if existing_user else ""),
            "fayda_verification_method": user_data.get("fayda_verification_method", existing_user.get("fayda_verification_method", "") if existing_user else ""),
            "is_banned": user_data.get("is_banned", existing_user.get("is_banned", False) if existing_user else False),
            "full_name": user_data.get("full_name", existing_user.get("full_name", "") if existing_user else ""),
        }

        create_user(telegram_id, user_record)
        UserService._sync_user(user_record)
        return user_record

    @staticmethod
    def get_user_profile(telegram_id: str) -> dict:
        """Get user profile information"""
        user = get_user(telegram_id)

        if not user:
            return None

        return {
            "telegram_id": telegram_id,
            "first_name": user.get("first_name", ""),
            "last_name": user.get("last_name", ""),
            "username": user.get("username", ""),
            "phone_number": user.get("phone_number", ""),
            "full_name": user.get("full_name", ""),
            "rides_completed": user.get("rides_completed", 0),
            "rating": user.get("rating", 0),
            "verified": user.get("verified", False),
            "member_since": user.get("created_at", ""),
            "role": user.get("role", "user"),
            "profile_picture_url": user.get("profile_picture_url", ""),
            "fayda_id_url": user.get("fayda_id_url", ""),
            "fayda_id_number": user.get("fayda_id_number", ""),
            "fayda_id_formatted": user.get("fayda_id_formatted", ""),
            "fayda_verified": user.get("fayda_verified", False),
            "fayda_verified_at": user.get("fayda_verified_at", ""),
            "fayda_verification_method": user.get("fayda_verification_method", ""),
            "is_banned": user.get("is_banned", False),
        }

    @staticmethod
    def update_profile(telegram_id: str, updates: dict) -> bool:
        """Update user profile fields (name, picture, etc.)"""
        user = get_user(telegram_id)
        if not user:
            user = UserService.create_or_update_user(telegram_id, {"first_name": "User"})
        clean_updates = {k: v for k, v in updates.items() if v is not None}
        if clean_updates:
            get_db().child("users").child(telegram_id).update(clean_updates)
            updated_user = get_user(telegram_id)
            UserService._sync_user(updated_user)
        return True

    @staticmethod
    def update_phone_number(telegram_id: str, phone_number: str) -> bool:
        """Update user phone number"""
        user = get_user(telegram_id)
        if not user:
            return False
        get_db().child("users").child(telegram_id).update({"phone_number": phone_number})
        updated_user = get_user(telegram_id)
        UserService._sync_user(updated_user)
        return True

    @staticmethod
    def ban_user(telegram_id: str) -> bool:
        """Ban a user"""
        user = get_user(telegram_id)
        if not user:
            return False
        get_db().child("users").child(telegram_id).update({"is_banned": True})
        updated_user = get_user(telegram_id)
        UserService._sync_user(updated_user)
        return True

    @staticmethod
    def unban_user(telegram_id: str) -> bool:
        """Unban a user"""
        user = get_user(telegram_id)
        if not user:
            return False
        get_db().child("users").child(telegram_id).update({"is_banned": False})
        updated_user = get_user(telegram_id)
        UserService._sync_user(updated_user)
        return True

    @staticmethod
    def submit_fayda_id(telegram_id: str, fayda_id_url: str) -> bool:
        """Store FAYDA ID image URL for a user"""
        user = get_user(telegram_id)
        if not user:
            return False
        get_db().child("users").child(telegram_id).update({
            "fayda_id_url": fayda_id_url,
            "fayda_verified": False,  # Pending admin review
        })
        updated_user = get_user(telegram_id)
        UserService._sync_user(updated_user)
        return True

    @staticmethod
    def verify_fayda(telegram_id: str) -> bool:
        """Admin verifies a user's FAYDA ID"""
        user = get_user(telegram_id)
        if not user:
            return False
        get_db().child("users").child(telegram_id).update({"fayda_verified": True})
        updated_user = get_user(telegram_id)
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
    def increment_rides_completed(telegram_id: str) -> bool:
        """Increment completed rides counter"""
        user = get_user(telegram_id)
        if not user:
            return False
        current = user.get("rides_completed", 0)
        get_db().child("users").child(telegram_id).update({"rides_completed": current + 1})
        return True

    @staticmethod
    def log_activity(telegram_id: str, action: str, details: str = ""):
        """Log user activity"""
        log_id = f"log_{datetime.now().strftime('%Y%m%d%H%M%S')}_{telegram_id}"
        log_entry = {
            "user_telegram_id": telegram_id,
            "action": action,
            "details": details,
            "timestamp": datetime.now().isoformat(),
        }
        get_db().child("activity_logs").child(log_id).set(log_entry)
        return log_entry
