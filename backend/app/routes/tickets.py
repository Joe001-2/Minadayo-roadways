from fastapi import APIRouter, HTTPException, status
from app.services.booking_service import BookingService

router = APIRouter(prefix="/tickets", tags=["Tickets"])

@router.get("/my", status_code=status.HTTP_200_OK)
async def list_my_tickets(telegram_id: str):
    try:
        bookings = BookingService.get_user_bookings(telegram_id)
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
async def generate_ticket(booking_id: str):
    try:
        result = BookingService.generate_ticket(booking_id)
        if not result.get("success"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.get("error"))
        return {"success": True, "ticket": result["ticket"]}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
