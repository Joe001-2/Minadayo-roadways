from datetime import datetime
from uuid import uuid4
from app.firebase_db import (
    create_ride, update_ride, get_ride, create_user, get_user
)
from app.models import RideRequest, Ride
from app.utils.ride_matching import find_matching_rides, sort_rides_by_compatibility

class RideService:
    @staticmethod
    def create_new_ride(telegram_id: str, ride_request: RideRequest) -> dict:
        """Create a new ride"""
        ride_id = str(uuid4())
        
        ride_data = {
            "ride_id": ride_id,
            "creator_telegram_id": telegram_id,
            "origin": ride_request.origin,
            "destination": ride_request.destination,
            "departure_time": ride_request.departure_time.isoformat(),
            "passengers": [telegram_id],
            "max_passengers": 4,
            "available_seats": 3,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "notes": ride_request.notes or ""
        }
        
        create_ride(ride_id, ride_data)
        return ride_data
    
    @staticmethod
    def add_passenger_to_ride(ride_id: str, telegram_id: str) -> bool:
        """Add passenger to existing ride"""
        ride = get_ride(ride_id)
        
        if not ride:
            return False
        
        # Check if already joined
        if telegram_id in ride.get("passengers", []):
            return False
        
        # Check available seats
        if ride.get("available_seats", 0) <= 0:
            return False
        
        passengers = ride.get("passengers", [])
        passengers.append(telegram_id)
        
        update_data = {
            "passengers": passengers,
            "available_seats": ride.get("max_passengers", 4) - len(passengers),
            "status": "confirmed" if len(passengers) > 1 else "pending"
        }
        
        update_ride(ride_id, update_data)
        return True
    
    @staticmethod
    def find_compatible_rides(telegram_id: str, destination: str, departure_time: datetime) -> list:
        """Find rides compatible with user's preferences"""
        matching_rides = find_matching_rides(destination, departure_time)
        
        # Filter out rides created by the user
        filtered = [r for r in matching_rides if r.get("creator_telegram_id") != telegram_id]
        
        # Create reference ride for compatibility scoring
        ref_ride = {
            "destination": destination,
            "departure_time": departure_time.isoformat()
        }
        
        sorted_rides = sort_rides_by_compatibility(filtered, ref_ride)
        return [ride for ride, _ in sorted_rides]
    
    @staticmethod
    def cancel_ride(ride_id: str, canceller_telegram_id: str) -> bool:
        """Cancel a ride (only creator can cancel)"""
        ride = get_ride(ride_id)
        
        if not ride or ride.get("creator_telegram_id") != canceller_telegram_id:
            return False
        
        update_ride(ride_id, {"status": "cancelled"})
        return True
    
    @staticmethod
    def complete_ride(ride_id: str) -> bool:
        """Mark ride as completed"""
        ride = get_ride(ride_id)
        
        if not ride:
            return False
        
        update_ride(ride_id, {"status": "completed"})
        return True
