from fastapi import APIRouter, HTTPException, status
from datetime import datetime
from app.models import RideRequest, RideResponse, Ride
from app.services.ride_service import RideService
from app.firebase_db import get_ride

router = APIRouter(prefix="/rides", tags=["Rides"])

@router.post("/create", response_model=dict)
async def create_ride(telegram_id: str, ride_request: RideRequest):
    """Create a new ride"""
    try:
        ride_data = RideService.create_new_ride(telegram_id, ride_request)
        return {"success": True, "ride": ride_data}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/join/{ride_id}")
async def join_ride(ride_id: str, telegram_id: str):
    """Join an existing ride"""
    try:
        success = RideService.add_passenger_to_ride(ride_id, telegram_id)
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
    """Get ride details"""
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
    """Search for available rides to a destination"""
    try:
        departure_dt = datetime.fromisoformat(departure_time)
        # Create a temporary ride object for compatibility matching
        temp_ride = {
            "destination": destination,
            "departure_time": departure_dt.isoformat()
        }
        rides = RideService.find_compatible_rides("", destination, departure_dt)
        return {"success": True, "rides": rides, "count": len(rides)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/{ride_id}/cancel")
async def cancel_ride(ride_id: str, telegram_id: str):
    """Cancel a ride (creator only)"""
    try:
        success = RideService.cancel_ride(ride_id, telegram_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, 
                              detail="Only ride creator can cancel")
        return {"success": True, "message": "Ride cancelled"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/{ride_id}/complete")
async def complete_ride(ride_id: str, telegram_id: str):
    """Mark ride as completed"""
    try:
        success = RideService.complete_ride(ride_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found")
        return {"success": True, "message": "Ride marked as completed"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
