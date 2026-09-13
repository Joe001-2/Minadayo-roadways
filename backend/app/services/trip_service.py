from datetime import datetime
from uuid import uuid4
from app.firebase_db import (
    get_trip, create_trip, update_trip, query_active_trips,
    query_trips_by_destination, get_user, create_user, get_db
)
from app.models import TripCreate


def _parse_departure_datetime(departure_date: str, departure_time: str) -> datetime | None:
    """Try to parse departure_date + departure_time into a datetime."""
    if not departure_date or not departure_time:
        return None
    for fmt in ("%Y-%m-%d %I:%M %p", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            combined = f"{departure_date} {departure_time}"
            return datetime.strptime(combined, fmt)
        except ValueError:
            continue
    try:
        return datetime.strptime(departure_date, "%Y-%m-%d")
    except ValueError:
        return None


def expire_past_trips():
    """Mark all active trips whose departure time has passed as 'expired'."""
    all_trips = get_db().child("trips").get().val()
    if not all_trips:
        return 0
    now = datetime.now()
    expired_count = 0
    for trip_id, trip in all_trips.items():
        if trip.get("status") != "active":
            continue
        dep_dt = _parse_departure_datetime(
            trip.get("departure_date", ""), trip.get("departure_time", "")
        )
        if dep_dt and now > dep_dt:
            update_trip(trip_id, {"status": "expired", "expired_at": now.isoformat()})
            expired_count += 1
    return expired_count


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
            "booked_seats_list": [],
            "confirmed_seats": 0,
            "vehicle_info": trip_data.vehicle_info or "",
            "driver_name": trip_data.driver_name,
            "driver_phone": trip_data.driver_phone,
            "driver_telegram_id": trip_data.driver_telegram_id or "",
            "notes": trip_data.notes or "",
            "status": "active",
            "created_at": datetime.now().isoformat(),
            "admin_telegram_id": admin_telegram_id,
        }

        create_trip(trip_id, trip_record)

        # Notify driver if they have a telegram_id
        if trip_data.driver_telegram_id:
            TripService._notify_driver_new_trip(trip_data.driver_telegram_id, trip_record)

        return trip_record

    @staticmethod
    def get_all_active_trips() -> list:
        expire_past_trips()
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
        
        now_iso = datetime.now().isoformat()
        update_trip(trip_id, {
            "status": "cancelled",
            "cancelled_at": now_iso,
            "cancelled_by": admin_telegram_id,
            "available_seats": 0
        })

        # Cancel all active bookings on this trip and notify passengers
        try:
            from app.firebase_db import bookings_ref
            bks = bookings_ref().get().val() or {}
            if isinstance(bks, dict):
                for bid, b in bks.items():
                    if isinstance(b, dict) and str(b.get("trip_id", "")) == str(trip_id):
                        if b.get("booking_status") not in ("cancelled", "refunded"):
                            bookings_ref().child(bid).update({
                                "booking_status": "cancelled",
                                "cancelled_by": "admin",
                                "cancelled_at": now_iso,
                                "cancellation_reason": "Trip cancelled by operator."
                            })
        except Exception as e:
            print(f"Error cancelling trip bookings: {e}")

        # Notify passengers
        try:
            TripService.notify_trip_cancellation(trip_id)
        except Exception:
            pass

        # Broadcast SSE live event
        try:
            import asyncio
            from app.services.live_service import live_manager
            asyncio.create_task(live_manager.broadcast("trip_cancelled", {
                "trip_id": trip_id,
                "admin_id": admin_telegram_id
            }))
        except Exception:
            pass

        return True

    @staticmethod
    def delete_trip(trip_id: str, admin_telegram_id: str = "admin") -> bool:
        trip = get_trip(trip_id)
        if not trip:
            return False

        # Cancel active bookings and notify passengers first
        try:
            TripService.cancel_trip(trip_id, admin_telegram_id)
        except Exception:
            pass

        # Delete from Firebase RTDB
        try:
            get_db().child("trips").child(trip_id).delete()
        except Exception as e:
            print(f"Failed to delete trip from RTDB: {e}")

        # Broadcast SSE live event
        try:
            import asyncio
            from app.services.live_service import live_manager
            asyncio.create_task(live_manager.broadcast("trip_deleted", {
                "trip_id": trip_id,
                "admin_id": admin_telegram_id
            }))
        except Exception:
            pass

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

    @staticmethod
    def update_trip_fields(trip_id: str, updates: dict) -> bool:
        """Admin updates arbitrary trip fields (price, schedule, driver, etc.)"""
        trip = get_trip(trip_id)
        if not trip:
            return False
        update_trip(trip_id, updates)

        # Notify the driver if their assignment changed or schedule changed
        driver_id = updates.get("driver_telegram_id") or trip.get("driver_telegram_id", "")
        schedule_changed = any(k in updates for k in ["departure_date", "departure_time", "arrival_time", "origin", "destination"])
        if driver_id and schedule_changed:
            updated_trip = get_trip(trip_id)
            TripService._notify_driver_update(driver_id, updated_trip)

        return True

    @staticmethod
    def get_driver_trips(driver_telegram_id: str) -> list:
        """Get all active trips assigned to a specific driver"""
        all_trips = get_db().child("trips").get().val()
        if not all_trips:
            return []
        return [
            t for t in all_trips.values()
            if t.get("driver_telegram_id") == driver_telegram_id
            and t.get("status") in ["active", "scheduled"]
        ]

    @staticmethod
    def get_all_trips() -> list:
        """Get all trips regardless of status (for admin reports)"""
        all_trips = get_db().child("trips").get().val()
        if not all_trips:
            return []
        return list(all_trips.values())

    @staticmethod
    def _notify_driver_new_trip(driver_telegram_id: str, trip: dict):
        """Send Telegram notification to driver about new trip assignment"""
        try:
            import asyncio
            from app.config import settings
            if not settings.TELEGRAM_BOT_TOKEN:
                return
            import aiohttp
            msg = (
                f"🚐 *New Trip Assigned*\n\n"
                f"📍 {trip['origin']} → {trip['destination']}\n"
                f"📅 {trip['departure_date']} ⏰ {trip['departure_time']}\n"
                f"💺 {trip['total_seats']} seats\n"
                f"💰 {trip['fare_price']} ETB per seat"
            )
            url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
            payload = {"chat_id": driver_telegram_id, "text": msg, "parse_mode": "Markdown"}

            async def _send():
                async with aiohttp.ClientSession() as session:
                    await session.post(url, json=payload)
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.ensure_future(_send())
                else:
                    loop.run_until_complete(_send())
            except RuntimeError:
                asyncio.run(_send())
        except Exception as e:
            print(f"Driver notification failed: {e}")

    @staticmethod
    def _notify_driver_update(driver_telegram_id: str, trip: dict):
        """Send Telegram notification to driver about trip changes"""
        try:
            import asyncio
            from app.config import settings
            if not settings.TELEGRAM_BOT_TOKEN:
                return
            import aiohttp
            msg = (
                f"⚠️ *Trip Schedule Updated*\n\n"
                f"📍 {trip.get('origin', '?')} → {trip.get('destination', '?')}\n"
                f"📅 {trip.get('departure_date', '?')} ⏰ {trip.get('departure_time', '?')}\n"
                f"Please check your schedule for changes."
            )
            url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
            payload = {"chat_id": driver_telegram_id, "text": msg, "parse_mode": "Markdown"}

            async def _send():
                async with aiohttp.ClientSession() as session:
                    await session.post(url, json=payload)
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.ensure_future(_send())
                else:
                    loop.run_until_complete(_send())
            except RuntimeError:
                asyncio.run(_send())
        except Exception as e:
            print(f"Driver update notification failed: {e}")

    @staticmethod
    def remove_passenger_from_trip(
        trip_id: str,
        seat_number=None,
        user_id=None,
        booking_id=None,
        reason=None,
        admin_id="admin"
    ) -> dict:
        """Remove a passenger from trip, cancel their booking on that trip only, and notify passenger."""
        from app.services.booking_service import BookingService
        return BookingService.remove_passenger_from_trip(
            trip_id=trip_id,
            seat_number=seat_number,
            user_id=user_id,
            booking_id=booking_id,
            reason=reason,
            admin_id=admin_id
        )

    @staticmethod
    def get_trip_by_id(trip_id: str) -> dict | None:
        return TripService.get_trip(trip_id)

    @staticmethod
    def update_trip(trip_id: str, updates: dict) -> bool:
        return TripService.update_trip_fields(trip_id, updates)

    @staticmethod
    def notify_trip_delay(trip_id: str, minutes: int):
        from app.services.booking_service import BookingService
        from app.services.user_service import UserService
        bookings = BookingService.get_trip_bookings(trip_id)
        trip = TripService.get_trip(trip_id) or {}
        msg = f"Trip #{trip_id[:8]} ({trip.get('origin', '')} → {trip.get('destination', '')}) has been delayed by {minutes} minutes."
        for b in bookings:
            uid = b.get("user_telegram_id")
            if uid:
                try:
                    UserService.add_notification(str(uid), {
                        "type": "trip_delay",
                        "title": "Trip Departure Delayed",
                        "message": msg,
                        "trip_id": trip_id,
                        "delay_minutes": minutes
                    })
                except Exception:
                    pass

    @staticmethod
    def notify_trip_cancellation(trip_id: str):
        from app.services.booking_service import BookingService
        from app.services.user_service import UserService
        bookings = BookingService.get_trip_bookings(trip_id)
        trip = TripService.get_trip(trip_id) or {}
        msg = f"Trip #{trip_id[:8]} ({trip.get('origin', '')} → {trip.get('destination', '')}) has been cancelled by the administrator."
        for b in bookings:
            uid = b.get("user_telegram_id")
            if uid:
                try:
                    UserService.add_notification(str(uid), {
                        "type": "trip_cancelled",
                        "title": "Trip Cancelled",
                        "message": msg,
                        "trip_id": trip_id
                    })
                except Exception:
                    pass
