from datetime import datetime
from uuid import uuid4
from app.firebase_db import (
    get_trip, create_trip, update_trip, query_active_trips,
    query_trips_by_destination, get_user, create_user
)
from app.models import TripCreate

class TripService:

    @staticmethod
    def create_trip(admin_telegram_id: str, trip_data: TripCreate) -> dict:
        trip_id = str(uuid4())
        fare = float(trip_data.fare_price)
        total = int(trip_data.total_seats)

        trip_record = {
            "trip_id": trip_id,
            "origin": trip_data.origin,
            "destination": trip_data.destination,
            "departure_date": trip_data.departure_date,
            "departure_time": trip_data.departure_time,
            "arrival_time": trip_data.arrival_time or "",
            "fare_price": fare,
            "total_seats": total,
            "available_seats": total,
            "booked_seats": 0,
            "confirmed_seats": 0,
            "vehicle_info": trip_data.vehicle_info or "",
            "driver_name": trip_data.driver_name,
            "driver_phone": trip_data.driver_phone,
            "notes": trip_data.notes or "",
            "status": "active",
            "created_at": datetime.now().isoformat(),
            "admin_telegram_id": admin_telegram_id,
        }

        create_trip(trip_id, trip_record)
        return trip_record

    @staticmethod
    def get_all_active_trips() -> list:
        return query_active_trips()

    @staticmethod
    def get_trip(trip_id: str) -> dict | None:
        return get_trip(trip_id)

    @staticmethod
    def search_trips(destination: str) -> list:
        return query_trips_by_destination(destination)

    @staticmethod
    def cancel_trip(trip_id: str, admin_telegram_id: str) -> bool:
        trip = get_trip(trip_id)
        if not trip:
            return False
        if trip.get("admin_telegram_id") != admin_telegram_id:
            return False
        update_trip(trip_id, {"status": "cancelled"})
        return True

    @staticmethod
    def update_trip_seats(trip_id: str, booked_amount: int) -> bool:
        trip = get_trip(trip_id)
        if not trip:
            return False
        new_available = trip.get("available_seats", 0) - booked_amount
        if new_available < 0:
            return False
        update_trip(trip_id, {"available_seats": new_available})
        return True
