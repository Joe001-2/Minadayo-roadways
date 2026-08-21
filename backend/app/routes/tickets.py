from fastapi import APIRouter, HTTPException, status, Depends
from typing import Optional
from app.services.booking_service import BookingService
from app.auth import get_current_user

router = APIRouter(prefix="/tickets", tags=["Tickets"])


@router.get("/my", status_code=status.HTTP_200_OK)
async def list_my_tickets(
    telegram_id: Optional[str] = None,
    session: dict = Depends(get_current_user)
):
    """List confirmed/completed tickets for current user."""
    try:
        user_id = session["user_id"]
        bookings = BookingService.get_user_bookings(user_id)
        tg_id = session.get("telegram_id")
        if tg_id and str(tg_id) != str(user_id):
            tg_bookings = BookingService.get_user_bookings(str(tg_id))
            existing_ids = {b.get("booking_id") for b in bookings}
            for b in tg_bookings:
                if b.get("booking_id") not in existing_ids:
                    bookings.append(b)

        tickets = []
        for b in bookings:
            if b.get("booking_status") in ("confirmed", "completed"):
                result = BookingService.generate_ticket(b["booking_id"])
                if result.get("success"):
                    tickets.append(result["ticket"])
        return {"success": True, "tickets": tickets, "count": len(tickets)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{ticket_code}", status_code=status.HTTP_200_OK)
async def get_ticket(ticket_code: str):
    """Retrieve ticket details for driver scanning / verification."""
    try:
        ticket = BookingService.get_ticket(ticket_code)
        if not ticket:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
        return {"success": True, "ticket": ticket}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{booking_id}/generate", status_code=status.HTTP_200_OK)
async def generate_ticket(
    booking_id: str,
    session: dict = Depends(get_current_user)
):
    """Generate a passenger ticket for a confirmed booking (Owner or Admin only)."""
    try:
        booking = BookingService.get_booking(booking_id)
        if not booking:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

        is_admin = session.get("role") in ["admin", "superadmin"]
        if not is_admin and str(booking.get("user_telegram_id", "")) not in (session.get("user_id"), session.get("telegram_id"), session.get("uid")):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: You do not own this booking.")

        result = BookingService.generate_ticket(booking_id)
        if not result.get("success"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.get("error"))
        return {"success": True, "ticket": result["ticket"]}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
