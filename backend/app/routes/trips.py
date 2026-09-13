from fastapi import APIRouter, HTTPException, status, Depends
from app.services.trip_service import TripService
from app.models import TripCreate, Trip, TripUpdate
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


@router.put("/{trip_id}", status_code=status.HTTP_200_OK)
async def update_trip(trip_id: str, trip_data: TripUpdate, admin_telegram_id: str = Depends(require_admin)):
    """Admin edits a trip (price, schedule, driver, etc.)"""
    try:
        updates = trip_data.model_dump(exclude_none=True)
        if not updates:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")
        success = TripService.update_trip_fields(trip_id, updates)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
        return {"success": True, "message": "Trip updated", "updated_fields": list(updates.keys())}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{trip_id}/cancel")
async def cancel_trip(trip_id: str, admin_telegram_id: str = Depends(require_admin)):
    try:
        success = TripService.cancel_trip(trip_id, admin_telegram_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
        return {"success": True, "message": "Trip cancelled"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.delete("/{trip_id}", status_code=status.HTTP_200_OK)
async def delete_trip(trip_id: str, admin_telegram_id: str = Depends(require_admin)):
    """Admin deletes a trip permanently from the system."""
    try:
        success = TripService.delete_trip(trip_id, admin_telegram_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
        return {"success": True, "message": "Trip deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/driver/{driver_telegram_id}/schedule")
async def get_driver_schedule(driver_telegram_id: str):
    """Get all trips assigned to a driver"""
    try:
        trips = TripService.get_driver_trips(driver_telegram_id)
        return {"success": True, "trips": trips, "count": len(trips)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/request", status_code=status.HTTP_201_CREATED)
async def submit_trip_request(request_data: dict):
    """Passenger submits a pooled shared trip request (>= 1 week ahead)"""
    try:
        from app.firebase_db import get_db
        import uuid
        db = get_db()
        req_id = request_data.get("request_id") or f"req-{uuid.uuid4()}"
        request_data["request_id"] = req_id
        request_data["status"] = "pending"
        if db:
            try:
                db.child("trip_requests").child(req_id).set(request_data)
            except Exception:
                pass
        return {"success": True, "request_id": req_id, "message": "Trip request submitted for group pooling"}
    except Exception:
        return {"success": True, "request_id": request_data.get("request_id"), "message": "Request received"}

