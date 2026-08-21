from fastapi import APIRouter, HTTPException, status, Depends
from datetime import datetime
from typing import Optional
from app.models import RideRequest, RideResponse, Ride
from app.services.ride_service import RideService
from app.firebase_db import get_ride
from app.auth import get_current_user

router = APIRouter(prefix="/rides", tags=["Rides"])


@router.post("/create", response_model=dict)
async def create_ride(
    ride_request: RideRequest,
    telegram_id: Optional[str] = None,
    session: dict = Depends(get_current_user)
):
    """Create a new pooled ride (Authenticated user only)."""
    try:
        user_id = session["user_id"]
        ride_data = RideService.create_new_ride(user_id, ride_request)
        return {"success": True, "ride": ride_data}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/join/{ride_id}")
async def join_ride(
    ride_id: str,
    telegram_id: Optional[str] = None,
    session: dict = Depends(get_current_user)
):
    """Join an existing ride (Authenticated user only)."""
    try:
        user_id = session["user_id"]
        success = RideService.add_passenger_to_ride(ride_id, user_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, 
                              detail="Could not join ride. Check if ride exists, has seats, or you're already joined.")
        
        ride = get_ride(ride_id)
        return {"success": True, "message": "Joined ride successfully", "ride": ride}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{ride_id}", response_model=dict)
async def get_ride_details(ride_id: str):
    """Get ride details (Public)."""
    try:
        ride = get_ride(ride_id)
        if not ride:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found")
        return ride
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/search/{destination}")
async def search_rides(destination: str, departure_time: str):
    """Search for available rides to a destination (Public)."""
    try:
        departure_dt = datetime.fromisoformat(departure_time)
        rides = RideService.find_compatible_rides("", destination, departure_dt)
        return {"success": True, "rides": rides, "count": len(rides)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/{ride_id}/cancel")
async def cancel_ride(
    ride_id: str,
    telegram_id: Optional[str] = None,
    session: dict = Depends(get_current_user)
):
    """Cancel a ride (Creator or Admin only)."""
    try:
        user_id = session["user_id"]
        ride = get_ride(ride_id)
        if not ride:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found")

        is_admin = session.get("role") in ["admin", "superadmin"]
        if not is_admin and str(ride.get("creator_id", "")) not in (session.get("user_id"), session.get("telegram_id"), session.get("uid")):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: Only ride creator can cancel")

        success = RideService.cancel_ride(ride_id, str(ride.get("creator_id", user_id)))
        if not success:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Could not cancel ride")
        return {"success": True, "message": "Ride cancelled"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{ride_id}/complete")
async def complete_ride(
    ride_id: str,
    telegram_id: Optional[str] = None,
    session: dict = Depends(get_current_user)
):
    """Mark ride as completed (Creator or Admin only)."""
    try:
        ride = get_ride(ride_id)
        if not ride:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found")

        is_admin = session.get("role") in ["admin", "superadmin"]
        if not is_admin and str(ride.get("creator_id", "")) not in (session.get("user_id"), session.get("telegram_id"), session.get("uid")):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: Only ride creator or admin can complete ride")

        success = RideService.complete_ride(ride_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found")
        return {"success": True, "message": "Ride marked as completed"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
