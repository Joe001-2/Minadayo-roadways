from datetime import datetime, timedelta
from uuid import uuid4
from app.firebase_db import (
    get_trip as fb_get_trip, update_trip as fb_update_trip,
    get_booking as fb_get_booking, update_booking as fb_update_booking,
    get_ticket as fb_get_ticket, create_ticket,
    get_user as fb_get_user, query_active_trips, query_trips_by_destination,
    bookings_ref
)
from app.services.telebirr_payment import TelebirrPaymentService
import random
import string

class BookingService:

    @staticmethod
    def _code(n=6):
        return ''.join(random.choices(string.ascii_uppercase + string.digits, k=n))

    @staticmethod
    def generate_ticket_code(booking_id: str) -> str:
        return f"MDR-{BookingService._code()}"

    @staticmethod
    def create_booking(user_telegram_id: str, data: dict) -> dict:
        trip_id = data["trip_id"]
        trip = fb_get_trip(trip_id)
        if not trip:
            return {"success": False, "error": "Trip not found"}

        available = trip.get("available_seats", 0)
        requested = int(data.get("seats_booked", 1))
        if available <= 0 or trip.get("status") == "fully_booked":
            return {"success": False, "error": "This car is FULLY BOOKED! No seats remaining."}

        if available < requested:
            return {"success": False, "error": f"Only {available} seats left on this car."}

        total_amount = float(trip["fare_price"]) * requested
        booking_id = str(uuid4())
        ticket_code = BookingService.generate_ticket_code(booking_id)
        now = datetime.now().isoformat()

        seat_number = data.get("seat_number", "")
        booking_record = {
            "booking_id": booking_id,
            "trip_id": trip_id,
            "user_telegram_id": user_telegram_id,
            "seats_booked": requested,
            "seat_number": seat_number,
            "total_amount": total_amount,
            "payment_method": data.get("payment_method", "telebirr"),
            "telebirr_phone": data.get("telebirr_phone", ""),
            "telebirr_transaction_id": data.get("telebirr_transaction_id", ""),
            "payment_status": "pending",
            "booking_status": "pending",
            "ticket_code": ticket_code,
            "ticket_url": f"https://minadayo.app/ticket/{ticket_code}",
            "created_at": now,
            "paid_at": "",
        }

        # Save booking record to database
        bookings_ref().child(booking_id).set(booking_record)

        # Index in user_rides
        try:
            from app.services.user_service import UserService
            UserService.record_user_ride(user_telegram_id, booking_id, booking_record)
        except Exception:
            pass

        # Update trip available seats, booked count, and seat list
        existing_seats_list = list(trip.get("booked_seats_list") or [])
        if seat_number:
            s_int = int(seat_number) if str(seat_number).isdigit() else None
            if s_int and s_int not in existing_seats_list:
                existing_seats_list.append(s_int)

        new_available = max(0, available - requested)
        new_booked = (trip.get("booked_seats") or 0) + requested
        is_full = (new_available == 0)
        new_status = "fully_booked" if is_full else trip.get("status", "active")

        fb_update_trip(trip_id, {
            "available_seats": new_available,
            "booked_seats": new_booked,
            "booked_seats_list": existing_seats_list,
            "status": new_status,
        })

        return {"success": True, "booking": booking_record, "is_fully_booked": is_full, "trip_info": trip}
  
    @staticmethod
    def confirm_payment(booking_id: str, telebirr_transaction_id: str) -> dict:
        booking = fb_get_booking(booking_id)
        if not booking:
            return {"success": False, "error": "Booking not found"}

        now_iso = datetime.now().isoformat()
        fb_update_booking(booking_id, {
            "payment_status": "paid",
            "booking_status": "confirmed",
            "telebirr_transaction_id": telebirr_transaction_id,
            "paid_at": now_iso,
        })

        updated = fb_get_booking(booking_id)
        user_id = updated.get("user_telegram_id")
        if user_id:
            try:
                from app.services.user_service import UserService
                UserService.record_user_ride(user_id, booking_id, updated)
                UserService.increment_rides_completed(user_id)
            except Exception:
                pass
        return {"success": True, "booking": updated}

    @staticmethod
    def get_booking(booking_id: str) -> dict | None:
        return fb_get_booking(booking_id)

    @staticmethod
    def get_trip_bookings(trip_id: str) -> list:
        items = bookings_ref().get().val() or {}
        results = []
        if isinstance(items, dict):
            for b in items.values():
                if not isinstance(b, dict):
                    continue
                if str(b.get("trip_id", "")) == str(trip_id) and b.get("booking_status") not in ("cancelled",):
                    results.append(b)
        
        # Include seats recorded on this specific trip record only
        trip = fb_get_trip(trip_id)
        if trip and isinstance(trip, dict) and trip.get("booked_seats_list"):
            existing = {str(b.get("seat_number")) for b in results if b.get("seat_number")}
            for s in trip["booked_seats_list"]:
                if str(s) not in existing and str(s).zfill(2) not in existing:
                    results.append({
                        "booking_id": f"trip_seat_{s}",
                        "trip_id": trip_id,
                        "seat_number": str(s),
                        "booking_status": "confirmed"
                    })
        return results

    @staticmethod
    def get_user_bookings(telegram_id: str) -> list:
        items = bookings_ref().get().val() or {}
        results = [b for b in items.values() if b.get("user_telegram_id") == telegram_id]
        results.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return results
  
    @staticmethod
    def parse_trip_departure(departure_date: str, departure_time: str) -> datetime | None:
        try:
            now = datetime.now()
            d_str = (departure_date or "").strip()
            if not d_str or d_str.lower() == "today":
                date_part = now.date()
            elif d_str.lower() == "tomorrow":
                date_part = (now + timedelta(days=1)).date()
            else:
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%b %d, %Y", "%b %d"):
                    try:
                        parsed = datetime.strptime(d_str, fmt)
                        date_part = parsed.date().replace(year=now.year) if "%Y" not in fmt else parsed.date()
                        break
                    except ValueError:
                        pass
                else:
                    date_part = now.date()

            t_str = (departure_time or "").strip()
            time_part = None
            for fmt in ("%H:%M", "%H:%M:%S", "%I:%M %p", "%I:%M%p", "%I %p"):
                try:
                    time_part = datetime.strptime(t_str, fmt).time()
                    break
                except ValueError:
                    pass
            if not time_part:
                time_part = now.time()

            return datetime.combine(date_part, time_part)
        except Exception:
            return None

    @staticmethod
    def cancel_booking(booking_id: str, user_telegram_id: str, is_admin: bool = False) -> dict:
        booking = fb_get_booking(booking_id)
        if not booking:
            return {"success": False, "error": "Booking not found"}
        if not is_admin and str(booking.get("user_telegram_id", "")) != str(user_telegram_id):
            return {"success": False, "error": "Not authorized to cancel this booking"}
        if booking.get("booking_status") == "cancelled":
            return {"success": False, "error": "Booking is already cancelled"}
        if booking.get("booking_status") == "completed":
            return {"success": False, "error": "Cannot cancel a completed trip booking"}

        now = datetime.now()
        trip_id = booking.get("trip_id")
        trip = fb_get_trip(trip_id) if trip_id else None

        # Check departure time & apply 10-minute 50% penalty policy
        fee_percentage = 0.0
        policy_reason = "Cancelled >10 min before departure (Full Refund / No Fee)"
        if trip:
            dep_dt = BookingService.parse_trip_departure(
                trip.get("departure_date", ""),
                trip.get("departure_time", "")
            )
            if dep_dt:
                minutes_until_dep = (dep_dt - now).total_seconds() / 60.0
                if minutes_until_dep <= 10.0:
                    fee_percentage = 0.50
                    policy_reason = f"Cancelled within 10 min of departure ({max(0, minutes_until_dep):.0f}m remaining). 50% cancellation fee applied."

        total_amount = float(booking.get("total_amount", 0))
        cancellation_fee = total_amount * fee_percentage
        refund_amount = max(0.0, total_amount - cancellation_fee)

        now_iso = now.isoformat()
        fb_update_booking(booking_id, {
            "booking_status": "cancelled",
            "cancelled_at": now_iso,
            "cancelled_by": "admin" if is_admin else "user",
            "cancellation_fee": cancellation_fee,
            "cancellation_fee_percentage": int(fee_percentage * 100),
            "refund_amount": refund_amount,
            "cancellation_policy_note": policy_reason,
        })

        # Update index in user_rides
        user_id = booking.get("user_telegram_id")
        if user_id:
            try:
                from app.services.user_service import UserService
                UserService.record_user_ride(user_id, booking_id, {
                    "trip_id": trip_id,
                    "status": "cancelled",
                    "seats": booking.get("seats_booked", 1),
                    "amount": total_amount,
                    "booked_at": booking.get("created_at", now_iso)
                })
            except Exception:
                pass

        # Free the seat on the trip record
        if trip and trip_id:
            seats_booked = int(booking.get("seats_booked", 1))
            current_avail = int(trip.get("available_seats", 0))
            current_booked = int(trip.get("booked_seats", 0))
            new_avail = min(int(trip.get("total_seats", 14)), current_avail + seats_booked)
            new_booked = max(0, current_booked - seats_booked)

            # Remove seat from booked_seats_list
            booked_list = list(trip.get("booked_seats_list") or [])
            seat_num = booking.get("seat_number")
            if seat_num:
                s_int = int(seat_num) if str(seat_num).isdigit() else None
                if s_int and s_int in booked_list:
                    booked_list.remove(s_int)
                elif str(seat_num) in booked_list:
                    booked_list.remove(str(seat_num))

            trip_updates = {
                "available_seats": new_avail,
                "booked_seats": new_booked,
                "booked_seats_list": booked_list,
                "status": "active" if new_avail > 0 else trip.get("status", "active")
            }
            fb_update_trip(trip_id, trip_updates)

        if booking.get("payment_status") == "paid" and refund_amount > 0:
            TelebirrPaymentService.initiate_refund(
                booking.get("telebirr_transaction_id", ""),
                refund_amount,
                f"Booking cancelled ({policy_reason})",
            )

        return {
            "success": True,
            "message": f"Booking cancelled. {policy_reason}",
            "cancellation_fee": cancellation_fee,
            "cancellation_fee_percentage": int(fee_percentage * 100),
            "fee_percentage": int(fee_percentage * 100),
            "refund_amount": refund_amount,
            "policy_reason": policy_reason
        }

    @staticmethod
    def generate_ticket(booking_id: str) -> dict:
        booking = fb_get_booking(booking_id)
        if not booking:
            return {"success": False, "error": "Booking not found"}

        trip = fb_get_trip(booking["trip_id"])
        if not trip:
            return {"success": False, "error": "Trip not found"}

        user = fb_get_user(booking["user_telegram_id"]) or {}
        passenger_name = user.get("full_name") or user.get("first_name", "Passenger") or "Passenger"
        passenger_phone = user.get("phone_number") or booking.get("telebirr_phone", "")

        ticket = {
            "ticket_id": f"ticket_{uuid4().hex[:8]}",
            "booking_id": booking_id,
            "trip_id": booking["trip_id"],
            "user_telegram_id": booking["user_telegram_id"],
            "ticket_code": booking["ticket_code"],
            "fare_price": trip.get("fare_price", 0),
            "seats_booked": booking.get("seats_booked", 1),
            "total_amount": booking.get("total_amount", 0),
            "origin": trip.get("origin", ""),
            "destination": trip.get("destination", ""),
            "departure_date": trip.get("departure_date", ""),
            "departure_time": trip.get("departure_time", ""),
            "arrival_time": trip.get("arrival_time", ""),
            "driver_name": trip.get("driver_name", ""),
            "driver_phone": trip.get("driver_phone", ""),
            "vehicle_info": trip.get("vehicle_info", ""),
            "payment_status": booking.get("payment_status", "pending"),
            "booking_status": booking.get("booking_status", "pending"),
            "created_at": booking.get("created_at", ""),
            "passenger_name": passenger_name,
            "passenger_phone": passenger_phone,
        }

        create_ticket(booking["ticket_code"], ticket)
        return {"success": True, "ticket": ticket}

    @staticmethod
    def get_ticket(ticket_code: str) -> dict | None:
        return fb_get_ticket(ticket_code)
