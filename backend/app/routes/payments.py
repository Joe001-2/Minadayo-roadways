from fastapi import APIRouter, HTTPException, status, Depends
from app.models import PaymentMethodCreate, PaymentMethod, ReceiptSubmission
from app.auth import require_admin, get_current_user
from app.firebase_db import get_db
import uuid

router = APIRouter(prefix="/payments", tags=["Payments"])

@router.get("/methods", status_code=status.HTTP_200_OK)
async def list_payment_methods():
    methods = get_db().child("payment_methods").get().val()
    if not methods:
        return {"success": True, "methods": []}
    return {"success": True, "methods": [m for m in methods.values() if m.get("is_active")]}

@router.post("/methods", status_code=status.HTTP_201_CREATED)
async def create_payment_method(method: PaymentMethodCreate, admin_id: str = Depends(require_admin)):
    method_id = f"pm_{uuid.uuid4().hex[:8]}"
    new_method = {
        "method_id": method_id,
        "name": method.name,
        "provider": method.provider,
        "is_automated": method.is_automated,
        "instructions": method.instructions,
        "account_number": method.account_number,
        "account_name": method.account_name,
        "is_active": True
    }
    get_db().child("payment_methods").child(method_id).set(new_method)
    return {"success": True, "method": new_method}

@router.delete("/methods/{method_id}", status_code=status.HTTP_200_OK)
async def delete_payment_method(method_id: str, admin_id: str = Depends(require_admin)):
    get_db().child("payment_methods").child(method_id).update({"is_active": False})
    return {"success": True, "message": "Payment method deactivated"}

@router.post("/bookings/{booking_id}/receipt", status_code=status.HTTP_200_OK)
async def submit_receipt(
    booking_id: str,
    receipt: ReceiptSubmission,
    session: dict = Depends(get_current_user)
):
    # Retrieve booking
    booking = get_db().child("bookings").child(booking_id).get().val()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
        
    is_admin = session.get("role") in ["admin", "superadmin"]
    if not is_admin and str(booking.get("user_telegram_id", "")) not in (session.get("user_id"), session.get("telegram_id"), session.get("uid")):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: You do not own this booking.")

    # Update booking with transaction ID
    get_db().child("bookings").child(booking_id).update({
        "payment_status": "pending_verification",
        "telebirr_transaction_id": receipt.transaction_id,
        "receipt_submitted": True
    })
    
    return {"success": True, "message": "Receipt submitted for verification"}

@router.post("/bookings/{booking_id}/verify", status_code=status.HTTP_200_OK)
async def verify_receipt(booking_id: str, admin_id: str = Depends(require_admin)):
    booking = get_db().child("bookings").child(booking_id).get().val()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
        
    # Confirm booking
    from app.services.booking_service import BookingService
    try:
        BookingService.confirm_payment(booking_id, booking.get("telebirr_transaction_id", "manual_verification"))
        return {"success": True, "message": "Booking verified and confirmed"}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
