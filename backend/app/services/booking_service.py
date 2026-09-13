from datetime import datetime, timedelta
from uuid import uuid4
from typing import Optional, Union, Dict, Any, List
import random
import string
import re
from app.firebase_db import (
    get_trip as fb_get_trip, update_trip as fb_update_trip,
    get_booking as fb_get_booking, update_booking as fb_update_booking,
    get_ticket as fb_get_ticket, create_ticket,
    get_user as fb_get_user, query_active_trips, query_trips_by_destination,
    bookings_ref
)
from app.services.telebirr_payment import TelebirrPaymentService


def parse_seat_numbers(seat_val) -> list[int]:
    """
    Parse seat number(s) from int, str, comma-separated str, or collection
    into a sorted list of unique integers.
    e.g. 3 -> [3]
         "03" -> [3]
         "3, 4" -> [3, 4]
         "03, 04" -> [3, 4]
         [3, "04"] -> [3, 4]
    """
    if seat_val is None:
        return []
    if isinstance(seat_val, int):
        return [seat_val]
    if isinstance(seat_val, (list, tuple, set)):
        result = []
        for item in seat_val:
            result.extend(parse_seat_numbers(item))
        return sorted(list(dict.fromkeys(result)))
    result = []
    for part in str(seat_val).replace(";", ",").split(","):
        cleaned = part.strip()
        digits = re.sub(r"\D", "", cleaned)
        if digits:
            try:
                result.append(int(digits))
            except ValueError:
                pass
    return sorted(list(dict.fromkeys(result)))


def _match_seat(s1, s2) -> bool:
    if s1 is None or s2 is None:
        return False
    seats1 = parse_seat_numbers(s1)
    seats2 = parse_seat_numbers(s2)
    if not seats1 or not seats2:
        return str(s1).strip() == str(s2).strip()
    return any(s in seats2 for s in seats1)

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

        trip_status = trip.get("status", "active")
        if trip_status in ("cancelled", "deleted"):
            return {"success": False, "error": f"This trip has been {trip_status} and is no longer available."}
        if trip_status == "expired":
            return {"success": False, "error": "This trip has expired and is no longer accepting bookings."}
        if trip_status not in ("active", "scheduled"):
            return {"success": False, "error": "This trip is not active."}

        available = trip.get("available_seats", 0)
        requested = int(data.get("seats_booked", 1))
        if available <= 0 or trip_status == "fully_booked":
            return {"success": False, "error": "This car is FULLY BOOKED! No seats remaining."}

        if available < requested:
            return {"success": False, "error": f"Only {available} seats left on this car."}

        seat_number = data.get("seat_number", "")
        requested_seat_ints = parse_seat_numbers(seat_number)
        existing_seats_list = parse_seat_numbers(trip.get("booked_seats_list") or [])

        # Check seat availability on THIS specific trip against both trip record and active bookings
        items = bookings_ref().get().val() or {}
        if isinstance(items, dict):
            for b in items.values():
                if not isinstance(b, dict):
                    continue
                if str(b.get("trip_id", "")) == str(trip_id) and b.get("booking_status") not in ("cancelled",):
                    for booked_s in parse_seat_numbers(b.get("seat_number")):
                        if booked_s not in existing_seats_list:
                            existing_seats_list.append(booked_s)

        for s in requested_seat_ints:
            if s in existing_seats_list:
                return {"success": False, "error": f"Seat {s} is already booked on this trip."}

        total_amount = float(trip["fare_price"]) * requested
        booking_id = str(uuid4())
        ticket_code = BookingService.generate_ticket_code(booking_id)
        now = datetime.now().isoformat()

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

        # Update trip available seats, booked count, and seat list for THIS trip
        for s in requested_seat_ints:
            if s not in existing_seats_list:
                existing_seats_list.append(s)
        existing_seats_list.sort()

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
        if not trip_id:
            return []
        items = bookings_ref().get().val() or {}
        results = []
        booked_seats_seen = set()
        if isinstance(items, dict):
            for b in items.values():
                if not isinstance(b, dict):
                    continue
                if str(b.get("trip_id", "")) == str(trip_id) and b.get("booking_status") not in ("cancelled",):
                    results.append(b)
                    for s in parse_seat_numbers(b.get("seat_number")):
                        booked_seats_seen.add(s)
        
        # Include seats recorded on this specific trip record only
        trip = fb_get_trip(trip_id)
        if trip and isinstance(trip, dict) and trip.get("booked_seats_list"):
            for s in parse_seat_numbers(trip["booked_seats_list"]):
                if s not in booked_seats_seen:
                    results.append({
                        "booking_id": f"trip_seat_{s}",
                        "trip_id": str(trip_id),
                        "seat_number": str(s),
                        "booking_status": "confirmed"
                    })
                    booked_seats_seen.add(s)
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

            # Remove seat(s) from booked_seats_list
            booked_list = parse_seat_numbers(trip.get("booked_seats_list") or [])
            seats_to_free = parse_seat_numbers(booking.get("seat_number"))
            for s in seats_to_free:
                if s in booked_list:
                    booked_list.remove(s)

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
    def remove_passenger_from_trip(
        trip_id: str,
        seat_number: Optional[Union[str, int]] = None,
        user_id: Optional[str] = None,
        booking_id: Optional[str] = None,
        reason: Optional[str] = None,
        admin_id: str = "admin"
    ) -> dict:
        """
        Safely remove a passenger from a specific trip, cancel their booking
        for that trip only, free the seat, and notify the user.
        """
        trip = fb_get_trip(trip_id)
        if not trip:
            return {"success": False, "error": f"Trip {trip_id} not found"}

        now = datetime.now()
        now_iso = now.isoformat()

        # Retrieve all active bookings for this specific trip
        items = bookings_ref().get().val() or {}
        trip_active_bookings = []
        if isinstance(items, dict):
            for bid, b in items.items():
                if not isinstance(b, dict):
                    continue
                if str(b.get("trip_id", "")) == str(trip_id) and b.get("booking_status") != "cancelled":
                    b_copy = dict(b)
                    if "booking_id" not in b_copy:
                        b_copy["booking_id"] = bid
                    trip_active_bookings.append(b_copy)

        target_booking = None

        # 1. Match by booking_id if provided
        if booking_id:
            for b in trip_active_bookings:
                if str(b.get("booking_id", "")) == str(booking_id):
                    target_booking = b
                    break

        # 2. Match by both user_id AND seat_number if both provided
        if not target_booking and user_id and seat_number is not None:
            for b in trip_active_bookings:
                b_user = str(b.get("user_telegram_id", "") or b.get("uid", ""))
                if b_user == str(user_id) and _match_seat(b.get("seat_number"), seat_number):
                    target_booking = b
                    break

        # 3. Match by seat_number if provided
        if not target_booking and seat_number is not None:
            for b in trip_active_bookings:
                if _match_seat(b.get("seat_number"), seat_number):
                    target_booking = b
                    break

        # 4. Match by user_id if provided
        if not target_booking and user_id:
            for b in trip_active_bookings:
                b_user = str(b.get("user_telegram_id", "") or b.get("uid", ""))
                if b_user == str(user_id):
                    target_booking = b
                    break

        target_bid = target_booking.get("booking_id") if target_booking else None
        target_user = (
            target_booking.get("user_telegram_id")
            or target_booking.get("uid")
            or user_id
        ) if target_booking else user_id
        target_seat = (
            target_booking.get("seat_number")
            if (target_booking and target_booking.get("seat_number"))
            else seat_number
        )

        seats_booked = int(target_booking.get("seats_booked", 1)) if target_booking else 1

        # Cancel the specific booking record if found (preserving historical data)
        if target_bid:
            cancellation_note = f"Cancelled by administrator. Reason: {reason}" if reason else "Cancelled by administrator"
            fb_update_booking(target_bid, {
                "booking_status": "cancelled",
                "cancelled_at": now_iso,
                "cancelled_by": admin_id,
                "cancellation_reason": reason or "Removed by administrator",
                "cancellation_policy_note": cancellation_note,
            })

            if target_user:
                try:
                    from app.services.user_service import UserService
                    UserService.record_user_ride(str(target_user), target_bid, {
                        **target_booking,
                        "trip_id": trip_id,
                        "status": "cancelled",
                        "booking_status": "cancelled",
                        "cancelled_at": now_iso,
                        "cancelled_by": admin_id,
                        "cancellation_reason": reason or "Removed by administrator",
                    })
                except Exception:
                    pass

            # If booking was paid, handle refund initiation
            if target_booking.get("payment_status") == "paid":
                total_amt = float(target_booking.get("total_amount", 0))
                tx_id = target_booking.get("telebirr_transaction_id", "")
                if total_amt > 0 and tx_id:
                    try:
                        TelebirrPaymentService.initiate_refund(
                            tx_id,
                            total_amt,
                            f"Booking cancelled by administrator: {reason or 'Admin removal'}"
                        )
                    except Exception:
                        pass

        # Free the seat on the specific trip record
        current_avail = int(trip.get("available_seats", 0))
        current_booked = int(trip.get("booked_seats", 0))
        total_seats = int(trip.get("total_seats", 14))
        new_avail = min(total_seats, current_avail + seats_booked)
        new_booked = max(0, current_booked - seats_booked)

        booked_list = parse_seat_numbers(trip.get("booked_seats_list") or [])
        if target_seat is not None:
            seats_to_remove = parse_seat_numbers(target_seat)
            booked_list = [s for s in booked_list if s not in seats_to_remove]

        trip_updates = {
            "available_seats": new_avail,
            "booked_seats": new_booked,
            "booked_seats_list": booked_list,
            "status": "active" if new_avail > 0 and trip.get("status") == "fully_booked" else trip.get("status", "active"),
        }

        # If trip has a passengers list, remove user from passengers
        if "passengers" in trip and isinstance(trip["passengers"], list) and target_user:
            trip_updates["passengers"] = [
                p for p in trip["passengers"] if str(p) != str(target_user)
            ]

        fb_update_trip(trip_id, trip_updates)

        # Build informative notification message
        origin = trip.get("origin", "")
        destination = trip.get("destination", "")
        route_str = f"{origin} → {destination}" if (origin and destination) else (destination or origin or "Trip")
        dep_date = trip.get("departure_date", "")
        dep_time = trip.get("departure_time", "")
        seat_display = f"Seat #{target_seat}" if target_seat is not None else "your booked seat"

        notif_message = (
            f"Your booking for {route_str} on {dep_date} at {dep_time} ({seat_display}) "
            f"has been cancelled by the administrator."
        )
        if reason:
            notif_message += f"\nReason: {reason}"

        notification_record = None
        if target_user:
            try:
                from app.services.user_service import UserService
                notification_record = UserService.add_notification(str(target_user), {
                    "type": "booking_cancelled_by_admin",
                    "title": "Trip Booking Cancelled by Administrator",
                    "message": notif_message,
                    "trip_id": trip_id,
                    "seat_number": str(target_seat) if target_seat is not None else "",
                    "origin": origin,
                    "destination": destination,
                    "departure_date": dep_date,
                    "departure_time": dep_time,
                    "reason": reason or "",
                    "sender": admin_id,
                    "created_at": now_iso,
                })
            except Exception:
                pass

            # Best-effort Telegram notification push
            try:
                from app.routes.admin import send_telegram_push
                import asyncio
                tg_id = str(target_user)
                loop = None
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    pass
                if loop and loop.is_running():
                    asyncio.create_task(send_telegram_push(
                        tg_id,
                        "Trip Booking Cancelled",
                        notif_message
                    ))
            except Exception:
                pass

        # Broadcast live SSE update
        try:
            from app.services.live_service import live_manager
            import asyncio
            loop = None
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                pass
            if loop and loop.is_running():
                asyncio.create_task(live_manager.broadcast("seat_cancelled", {
                    "trip_id": trip_id,
                    "seat_number": str(target_seat) if target_seat is not None else "",
                    "booking_id": target_bid or "",
                    "user_telegram_id": str(target_user or ""),
                    "removed_by_admin": True,
                    "reason": reason or "",
                }))
        except Exception:
            pass

        # Admin audit log
        try:
            from app.firebase_db import add_admin_audit_log
            add_admin_audit_log(
                admin_id=admin_id,
                action="remove_passenger_from_trip",
                target_id=trip_id,
                details={
                    "booking_id": target_bid,
                    "seat_number": target_seat,
                    "user_id": target_user,
                    "reason": reason,
                }
            )
        except Exception:
            pass

        return {
            "success": True,
            "message": f"Passenger removed from trip {trip_id}. Booking cancelled and seat freed.",
            "trip_id": trip_id,
            "booking_id": target_bid,
            "seat_number": target_seat,
            "user_telegram_id": target_user,
            "notification": notification_record,
            "notification_sent": bool(target_user),
            "notification_message": notif_message,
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
