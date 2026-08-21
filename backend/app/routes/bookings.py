from fastapi import APIRouter, HTTPException, status, Depends
from typing import Optional
import asyncio

from app.services.booking_service import BookingService
from app.services.telebirr_payment import TelebirrPaymentService
from app.services.user_service import UserService
from app.services.live_service import live_manager
from app.models import BookingCreate, TeleBirrPayRequest
from app.auth import get_current_user, require_admin
from app.config import settings

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_booking(
    booking_data: BookingCreate,
    user_telegram_id: Optional[str] = None,
    session: dict = Depends(get_current_user)
):
    """Create a new trip seat booking. Authenticated user only."""
    try:
        effective_user_id = session["user_id"]
        data = {
            "trip_id": booking_data.trip_id,
            "seats_booked": booking_data.seats_booked,
            "seat_number": booking_data.seat_number or "",
            "payment_method": booking_data.payment_method,
            "telebirr_phone": booking_data.telebirr_phone,
            "telebirr_transaction_id": booking_data.telebirr_transaction_id or "",
        }
        result = BookingService.create_booking(effective_user_id, data)
        if not result["success"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.get("error", "Booking failed"))
        
        UserService.log_activity(effective_user_id, "booking_created", f"Booked trip {booking_data.trip_id}, {booking_data.seats_booked} seat(s)")
        
        # Broadcast seat reservation update to all active clients
        asyncio.create_task(live_manager.broadcast("seat_reserved", {
            "trip_id": booking_data.trip_id,
            "seat_number": booking_data.seat_number or "",
            "seats_booked": booking_data.seats_booked,
            "user_telegram_id": effective_user_id
        }))
        
        # Check if car is fully booked
        if result.get("is_fully_booked"):
            trip_info = result.get("trip_info", {})
            driver_name = trip_info.get("driver_name", "Assigned Driver")
            driver_phone = trip_info.get("driver_phone", "N/A")
            origin = trip_info.get("origin", "")
            destination = trip_info.get("destination", "")

            # Log driver & admin notifications
            UserService.log_activity(effective_user_id, "car_fully_booked", f"🚗 CAR FULLY BOOKED! Trip {booking_data.trip_id} ({origin} → {destination}) is full. Driver notified: {driver_name} ({driver_phone})")
            
            # Broadcast car_fully_booked event to active devices and admin dashboards
            asyncio.create_task(live_manager.broadcast("car_fully_booked", {
                "trip_id": booking_data.trip_id,
                "origin": origin,
                "destination": destination,
                "driver_name": driver_name,
                "driver_phone": driver_phone,
                "message": f"Car for trip {booking_data.trip_id} ({origin} → {destination}) is fully booked! Driver {driver_name} ({driver_phone}) and Admin-in-Duty notified."
            }))

        return {"success": True, "booking": result["booking"], "is_fully_booked": result.get("is_fully_booked", False)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{booking_id}/pay")
async def initiate_payment(
    booking_id: str,
    pay_request: TeleBirrPayRequest,
    session: dict = Depends(get_current_user)
):
    try:
        booking = BookingService.get_booking(booking_id)
        if not booking:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
        
        # IDOR protection
        is_admin = session.get("role") in ["admin", "superadmin"]
        if not is_admin and str(booking.get("user_telegram_id", "")) not in (session.get("user_id"), session.get("telegram_id"), session.get("uid")):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: You do not own this booking.")

        if booking.get("payment_status") == "paid":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already paid")
        
        result = TelebirrPaymentService.initiate_payment(
            booking_id=booking_id,
            amount=pay_request.amount,
            telebirr_phone=pay_request.telebirr_phone,
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{booking_id}/confirm")
async def confirm_booking_payment(
    booking_id: str,
    telebirr_transaction_id: str,
    session: dict = Depends(get_current_user)
):
    try:
        booking = BookingService.get_booking(booking_id)
        if not booking:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

        is_admin = session.get("role") in ["admin", "superadmin"]
        if not is_admin and str(booking.get("user_telegram_id", "")) not in (session.get("user_id"), session.get("telegram_id"), session.get("uid")):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: You do not own this booking.")

        result = BookingService.confirm_payment(booking_id, telebirr_transaction_id)
        if not result["success"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.get("error", "Confirmation failed"))
        return {"success": True, "booking": result["booking"]}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/trip/{trip_id}")
async def get_trip_bookings(trip_id: str):
    """Public/passenger visibility for seat availability map on a specific trip.
    Returns ONLY non-identifying fields (no passenger names, IDs, or payment data)."""
    try:
        bookings = BookingService.get_trip_bookings(trip_id)
        safe_bookings = [
            {
                "booking_id": b.get("booking_id", ""),
                "seat_number": b.get("seat_number", ""),
                "booking_status": b.get("booking_status", ""),
            }
            for b in bookings
            if isinstance(b, dict)
        ]
        return {"success": True, "bookings": safe_bookings}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{booking_id}")
async def get_booking(booking_id: str, session: dict = Depends(get_current_user)):
    """Get single booking details (Guarded against IDOR)."""
    try:
        booking = BookingService.get_booking(booking_id)
        if not booking:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
        
        is_admin = session.get("role") in ["admin", "superadmin"]
        if not is_admin and str(booking.get("user_telegram_id", "")) not in (session.get("user_id"), session.get("telegram_id"), session.get("uid")):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: You do not own this booking.")

        return {"success": True, "booking": booking}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{booking_id}/cancel")
async def cancel_booking(
    booking_id: str,
    user_telegram_id: Optional[str] = None,
    session: dict = Depends(get_current_user)
):
    """Cancel booking (Owner or Admin only)."""
    try:
        is_admin = session.get("role") in ["admin", "superadmin"]
        effective_id = session["user_id"]
        
        result = BookingService.cancel_booking(booking_id, effective_id, is_admin=is_admin)
        if not result["success"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.get("error"))
            
        UserService.log_activity(
            effective_id,
            "booking_cancelled",
            f"Cancelled booking {booking_id}. Policy: {result.get('policy_reason')}"
        )
        asyncio.create_task(live_manager.broadcast("seat_cancelled", {
            "booking_id": booking_id,
            "user_telegram_id": effective_id,
            "cancellation_fee": result.get("cancellation_fee", 0),
            "refund_amount": result.get("refund_amount", 0),
            "is_admin": is_admin
        }))
        return {
            "success": True,
            "message": result["message"],
            "cancellation_fee": result.get("cancellation_fee", 0),
            "cancellation_fee_percentage": result.get("cancellation_fee_percentage", 0),
            "refund_amount": result.get("refund_amount", 0),
            "policy_reason": result.get("policy_reason", "")
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{booking_id}/verify")
async def verify_booking_payment(
    booking_id: str,
    admin_id: str = Depends(require_admin)
):
    """Admin verifies booking payment manually."""
    try:
        booking = BookingService.get_booking(booking_id)
        if not booking:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
        from app.firebase_db import get_db
        get_db().child("bookings").child(booking_id).update({"payment_status": "confirmed", "verified_by": admin_id})
        UserService.log_activity(admin_id, "booking_verified", f"Verified booking {booking_id} for user {booking.get('user_telegram_id', 'unknown')}")
        return {"success": True, "message": "Booking verified"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
