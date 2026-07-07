from fastapi import APIRouter, HTTPException, status, Depends
from app.services.trip_service import TripService
from app.models import TripCreate, Trip
from app.auth import require_admin

router = APIRouter(prefix="/trips", tags=["Trips"])

@router.get("", status_code=status.HTTP_200_OK)
async def list_active_trips():
    try:
        trips = TripService.get_all_active_trips()
        return {"success": True, "trips": trips, "count": len(trips)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/search/{destination}", status_code=status.HTTP_200_OK)
async def search_trips(destination: str):
    try:
        trips = TripService.search_trips(destination)
        return {"success": True, "trips": trips, "count": len(trips)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/{trip_id}", status_code=status.HTTP_200_OK)
async def get_trip(trip_id: str):
    try:
        trip = TripService.get_trip(trip_id)
        if not trip:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
        return {"success": True, "trip": trip}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_trip(trip_data: TripCreate, admin_telegram_id: str = Depends(require_admin)):
    try:
        trip = TripService.create_trip(admin_telegram_id, trip_data)
        return {"success": True, "trip": trip}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/{trip_id}/cancel")
async def cancel_trip(trip_id: str, admin_telegram_id: str = Depends(require_admin)):
    try:
        success = TripService.cancel_trip(trip_id, admin_telegram_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot cancel trip")
        return {"success": True, "message": "Trip cancelled"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
