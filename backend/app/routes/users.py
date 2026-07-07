from fastapi import APIRouter, HTTPException, status
from app.services.user_service import UserService
from app.models import User, UserResponse

router = APIRouter(prefix="/users", tags=["Users"])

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
        return {"success": True, "user": result}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/{telegram_id}/profile", response_model=UserResponse)
async def get_user_profile(telegram_id: str):
    try:
        profile = UserService.get_user_profile(telegram_id)
        if not profile:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        return profile
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.put("/{telegram_id}/phone")
async def update_phone(telegram_id: str, phone_number: str):
    try:
        success = UserService.update_phone_number(telegram_id, phone_number)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        return {"success": True, "message": "Phone number updated"}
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

from fastapi import Depends
from app.auth import require_superadmin

@router.post("/request_admin")
async def request_admin(telegram_id: str):
    try:
        user = UserService.get_user_profile(telegram_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        if user.role in ["admin", "superadmin"]:
            return {"success": True, "message": "Already an admin"}
            
        UserService.create_or_update_user(telegram_id, {"role": "admin_pending"})
        return {"success": True, "message": "Admin access requested successfully"}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/approve_admin/{target_telegram_id}")
async def approve_admin(target_telegram_id: str, admin_id: str = Depends(require_superadmin)):
    try:
        user = UserService.get_user_profile(target_telegram_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
            
        UserService.create_or_update_user(target_telegram_id, {"role": "admin"})
        return {"success": True, "message": f"User {target_telegram_id} is now an admin."}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

