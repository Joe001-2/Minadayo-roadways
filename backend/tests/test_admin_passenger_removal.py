import pytest
import asyncio
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from main import app
from app.firebase_db import (
    get_db, bookings_ref, get_trip, create_trip, update_trip
)
from app.services.booking_service import BookingService
from app.services.trip_service import TripService
from app.services.user_service import UserService
from app.admin_telegram_bot import process_admin_update

client = TestClient(app)

MOCK_ADMIN_SESSION = {
    "uid": "admin_uid_99",
    "email": "admin@minadayo.com",
    "user_id": "admin_uid_99",
    "role": "admin"
}


def test_admin_removes_passenger_from_trip_acceptance_scenario():
    """
    Acceptance test scenario:
    * User A books Seat 3 on Trip A.
    * User A also has bookings on other trips (Trip B).
    * Other passengers (User B) have bookings on Trip A (Seat 4).
    * Admin removes User A from Trip A.
    * User A's Trip A booking becomes cancelled.
    * Seat 3 becomes available on Trip A.
    * User A receives a notification about the cancellation.
    * User A's bookings on every other trip remain unchanged.
    * Other passengers and their seats remain unchanged.
    * Removing a passenger from one trip does not accidentally modify any other trip.
    """
    trip_a_id = "test_trip_a_001"
    trip_b_id = "test_trip_b_002"
    user_a_id = "user_a_telegram_101"
    user_b_id = "user_b_telegram_202"

    # 1. Create Trip A and Trip B
    trip_a = {
        "trip_id": trip_a_id,
        "origin": "Addis Ababa (Bole)",
        "destination": "Hawassa",
        "departure_date": "2026-10-15",
        "departure_time": "08:00 AM",
        "fare_price": 500.0,
        "total_seats": 14,
        "available_seats": 12,
        "booked_seats": 2,
        "booked_seats_list": [3, 4],
        "status": "active",
        "passengers": [user_a_id, user_b_id]
    }
    create_trip(trip_a_id, trip_a)

    trip_b = {
        "trip_id": trip_b_id,
        "origin": "Addis Ababa (Mexico)",
        "destination": "Adama",
        "departure_date": "2026-10-20",
        "departure_time": "02:00 PM",
        "fare_price": 300.0,
        "total_seats": 14,
        "available_seats": 13,
        "booked_seats": 1,
        "booked_seats_list": [7],
        "status": "active",
        "passengers": [user_a_id]
    }
    create_trip(trip_b_id, trip_b)

    # 2. Create Bookings:
    # Booking 1: User A on Trip A, Seat 3
    bk_a_user_a = {
        "booking_id": "bk_user_a_trip_a",
        "trip_id": trip_a_id,
        "user_telegram_id": user_a_id,
        "seat_number": "3",
        "seats_booked": 1,
        "total_amount": 500.0,
        "payment_status": "confirmed",
        "booking_status": "confirmed",
        "ticket_code": "TKT-A101"
    }
    bookings_ref().child("bk_user_a_trip_a").set(bk_a_user_a)

    # Booking 2: User B on Trip A, Seat 4
    bk_a_user_b = {
        "booking_id": "bk_user_b_trip_a",
        "trip_id": trip_a_id,
        "user_telegram_id": user_b_id,
        "seat_number": "4",
        "seats_booked": 1,
        "total_amount": 500.0,
        "payment_status": "confirmed",
        "booking_status": "confirmed",
        "ticket_code": "TKT-B202"
    }
    bookings_ref().child("bk_user_b_trip_a").set(bk_a_user_b)

    # Booking 3: User A on Trip B, Seat 7 (unrelated trip)
    bk_b_user_a = {
        "booking_id": "bk_user_a_trip_b",
        "trip_id": trip_b_id,
        "user_telegram_id": user_a_id,
        "seat_number": "7",
        "seats_booked": 1,
        "total_amount": 300.0,
        "payment_status": "confirmed",
        "booking_status": "confirmed",
        "ticket_code": "TKT-A999"
    }
    bookings_ref().child("bk_user_a_trip_b").set(bk_b_user_a)

    # Index User A rides
    UserService.record_user_ride(user_a_id, "bk_user_a_trip_a", bk_a_user_a)
    UserService.record_user_ride(user_a_id, "bk_user_a_trip_b", bk_b_user_a)

    # 3. Admin removes User A from Trip A
    reason = "Fleet vehicle size adjustment"
    result = BookingService.remove_passenger_from_trip(
        trip_id=trip_a_id,
        seat_number=3,
        user_id=user_a_id,
        reason=reason,
        admin_id="admin_test_chief"
    )

    assert result["success"] is True
    assert result["notification_sent"] is True

    # 4. Verify User A's Trip A booking is cancelled
    updated_bk_a = bookings_ref().child("bk_user_a_trip_a").get().val()
    assert updated_bk_a["booking_status"] == "cancelled"
    assert updated_bk_a["cancelled_by"] == "admin_test_chief"
    assert updated_bk_a["cancellation_reason"] == reason
    assert "cancelled_at" in updated_bk_a

    # 5. Verify Seat 3 is available on Trip A
    updated_trip_a = get_trip(trip_a_id)
    assert 3 not in updated_trip_a["booked_seats_list"]
    assert "3" not in updated_trip_a["booked_seats_list"]
    assert updated_trip_a["available_seats"] == 13  # 12 + 1
    assert updated_trip_a["booked_seats"] == 1      # 2 - 1

    # 6. Verify User A no longer appears in Trip A bookings
    trip_a_bookings = BookingService.get_trip_bookings(trip_a_id)
    assert not any(b.get("booking_id") == "bk_user_a_trip_a" for b in trip_a_bookings)
    assert not any(str(b.get("seat_number")) == "3" for b in trip_a_bookings)

    # 7. Verify User A received a clear notification
    notifs = UserService.get_user_notifications(user_a_id)
    assert len(notifs) >= 1
    cancellation_notif = next((n for n in notifs if n.get("type") == "booking_cancelled_by_admin"), None)
    assert cancellation_notif is not None
    msg = cancellation_notif["message"]
    # Check required information in notification:
    # destination/route, date, departure time, seat number, reason
    assert "Hawassa" in msg or "Addis Ababa (Bole)" in msg
    assert "2026-10-15" in msg
    assert "08:00 AM" in msg
    assert "Seat #3" in msg or "#3" in msg
    assert reason in msg

    # 8. Verify User A's bookings on unrelated trips (Trip B) remain UNCHANGED
    bk_b = bookings_ref().child("bk_user_a_trip_b").get().val()
    assert bk_b["booking_status"] == "confirmed"
    assert bk_b["seat_number"] == "7"

    # 9. Verify other passengers on Trip A remain UNCHANGED
    bk_user_b = bookings_ref().child("bk_user_b_trip_a").get().val()
    assert bk_user_b["booking_status"] == "confirmed"
    assert bk_user_b["seat_number"] == "4"
    assert 4 in updated_trip_a["booked_seats_list"] or "4" in updated_trip_a["booked_seats_list"]

    # 10. Verify Trip B is completely UNMODIFIED
    unmodified_trip_b = get_trip(trip_b_id)
    assert unmodified_trip_b["available_seats"] == 13
    assert unmodified_trip_b["booked_seats"] == 1
    assert 7 in unmodified_trip_b["booked_seats_list"] or "7" in unmodified_trip_b["booked_seats_list"]


def test_admin_api_endpoint_remove_passenger():
    trip_id = "test_trip_api_endpoint"
    user_id = "user_api_123"

    trip = {
        "trip_id": trip_id,
        "origin": "Addis Ababa",
        "destination": "Bahir Dar",
        "departure_date": "2026-11-01",
        "departure_time": "06:00 AM",
        "fare_price": 600.0,
        "total_seats": 14,
        "available_seats": 13,
        "booked_seats": 1,
        "booked_seats_list": [5],
        "status": "active"
    }
    create_trip(trip_id, trip)

    bk = {
        "booking_id": "bk_api_endpoint_1",
        "trip_id": trip_id,
        "user_telegram_id": user_id,
        "seat_number": "5",
        "seats_booked": 1,
        "total_amount": 600.0,
        "payment_status": "confirmed",
        "booking_status": "confirmed",
        "ticket_code": "TKT-API-5"
    }
    bookings_ref().child("bk_api_endpoint_1").set(bk)

    # Call admin API endpoint with mocked admin auth
    with patch("app.auth.fb_auth.verify_id_token", return_value=MOCK_ADMIN_SESSION), \
         patch("app.auth.get_user", return_value={"role": "admin", "is_banned": False}):
        response = client.post(
            f"/api/v1/admin/trips/{trip_id}/remove-passenger",
            json={"seat_number": 5, "reason": "Passenger requested telephone cancellation"},
            headers={"Authorization": "Bearer mock_admin_token"}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["booking_id"] == "bk_api_endpoint_1"

    # Verify booking status
    updated_bk = bookings_ref().child("bk_api_endpoint_1").get().val()
    assert updated_bk["booking_status"] == "cancelled"

    # Verify seat is freed
    updated_trip = get_trip(trip_id)
    assert 5 not in updated_trip.get("booked_seats_list", [])
    assert updated_trip["available_seats"] == 14


def test_admin_telegram_bot_remove_passenger_command():
    trip_id = "test_trip_bot_cmd"
    user_id = "user_tg_bot_456"

    trip = {
        "trip_id": trip_id,
        "origin": "Addis Ababa",
        "destination": "Dire Dawa",
        "departure_date": "2026-12-05",
        "departure_time": "07:30 AM",
        "fare_price": 550.0,
        "total_seats": 14,
        "available_seats": 13,
        "booked_seats": 1,
        "booked_seats_list": [2],
        "status": "active"
    }
    create_trip(trip_id, trip)

    bk = {
        "booking_id": "bk_tg_bot_2",
        "trip_id": trip_id,
        "user_telegram_id": user_id,
        "seat_number": "2",
        "seats_booked": 1,
        "total_amount": 550.0,
        "payment_status": "confirmed",
        "booking_status": "confirmed",
        "ticket_code": "TKT-TG-2"
    }
    bookings_ref().child("bk_tg_bot_2").set(bk)

    # Simulate Telegram message from SuperAdmin
    from app.config import settings
    super_admin = (settings.SUPERADMIN_TELEGRAM_ID or "@truth_0314").lstrip("@")
    update = {
        "message": {
            "message_id": 999,
            "from": {"id": 123456, "username": super_admin, "first_name": "Admin"},
            "chat": {"id": 123456},
            "text": f"/removepassenger {trip_id} 2 Seat booked by mistake"
        }
    }

    with patch("app.admin_telegram_bot.send_admin_message", new_callable=AsyncMock) as mock_send:
        mock_send.return_value = {"ok": True}
        handled = asyncio.run(process_admin_update(update))

    assert handled is True
    assert mock_send.called
    args, _ = mock_send.call_args
    assert "PASSENGER REMOVED & BOOKING CANCELLED" in args[1]
    assert "Seat: *#2*" in args[1]

    # Verify DB was updated
    updated_bk = bookings_ref().child("bk_tg_bot_2").get().val()
    assert updated_bk["booking_status"] == "cancelled"
    assert 2 not in get_trip(trip_id).get("booked_seats_list", [])
