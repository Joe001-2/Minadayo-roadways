from datetime import datetime
from app.firebase_db import create_user, get_user
from app.models import User

class UserService:
    @staticmethod
    def create_or_update_user(telegram_id: str, user_data: dict) -> dict:
        """Create new user or update existing user"""
        existing_user = get_user(telegram_id)
        
        user_record = {
            "telegram_id": telegram_id,
            "first_name": user_data.get("first_name", ""),
            "last_name": user_data.get("last_name", ""),
            "username": user_data.get("username", ""),
            "phone_number": user_data.get("phone_number", ""),
            "created_at": existing_user.get("created_at") if existing_user else datetime.now().isoformat(),
            "rides_created": existing_user.get("rides_created", 0) if existing_user else 0,
            "rides_joined": existing_user.get("rides_joined", 0) if existing_user else 0,
            "rides_completed": existing_user.get("rides_completed", 0) if existing_user else 0,
            "rating": existing_user.get("rating", 0) if existing_user else 0,
            "verified": existing_user.get("verified", False) if existing_user else False,
        }
        
        create_user(telegram_id, user_record)
        return user_record
    
    @staticmethod
    def get_user_profile(telegram_id: str) -> dict:
        """Get user profile information"""
        user = get_user(telegram_id)
        
        if not user:
            return None
        
        return {
            "telegram_id": telegram_id,
            "first_name": user.get("first_name"),
            "last_name": user.get("last_name"),
            "username": user.get("username"),
            "phone_number": user.get("phone_number"),
            "rides_completed": user.get("rides_completed", 0),
            "rating": user.get("rating", 0),
            "verified": user.get("verified", False),
            "member_since": user.get("created_at")
        }
    
    @staticmethod
    def update_phone_number(telegram_id: str, phone_number: str) -> bool:
        """Update user phone number"""
        user = get_user(telegram_id)
        
        if not user:
            return False
        
        from app.firebase_db import get_db
        ref = get_db()
        ref.child("users").child(telegram_id).update({"phone_number": phone_number})
        
        return True
    
    @staticmethod
    def increment_rides_completed(telegram_id: str) -> bool:
        """Increment completed rides counter"""
        user = get_user(telegram_id)
        
        if not user:
            return False
        
        from app.firebase_db import get_db
        ref = get_db()
        current = user.get("rides_completed", 0)
        ref.child("users").child(telegram_id).update({"rides_completed": current + 1})
        
        return True
