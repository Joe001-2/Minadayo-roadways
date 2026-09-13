import pytest
import uuid
from fastapi.testclient import TestClient
from main import app
from app.firebase_db import (
    create_trip, get_trip, bookings_ref
)
from app.services.booking_service import BookingService, parse_seat_numbers
from app.services.trip_service import TripService
from app.models import TripCreate
from app.auth import get_current_user

client = TestClient(app)

MOCK_USER_1 = "user_iso_111"
MOCK_USER_2 = "user_iso_222"
MOCK_USER_3 = "user_iso_333"


def test_seat_numbers_parser_utility():
    """Verify parse_seat_numbers handles ints, strings, zero-padding, lists, and commas."""
    assert parse_seat_numbers(3) == [3]
    assert parse_seat_numbers("03") == [3]
    assert parse_seat_numbers("3, 4") == [3, 4]
    assert parse_seat_numbers("03, 04") == [3, 4]
    assert parse_seat_numbers(["03", 5]) == [3, 5]
    assert parse_seat_numbers("3; 4, 05") == [3, 4, 5]
    assert parse_seat_numbers(None) == []
    assert parse_seat_numbers("") == []


def test_trip_seat_isolation_acceptance_steps_1_to_9():
    """
    Acceptance test verifying the exact 9 steps:
    1. Create Trip A and Trip B.
    2. Book Seat 3 on Trip A.
    3. Verify Seat 3 is occupied on Trip A.
    4. Verify Seat 3 is AVAILABLE on Trip B.
    5. Book Seat 3 on Trip B with another user.
    6. Verify Seat 3 is now occupied on both Trip A and Trip B independently.
    7. Cancel the booking on Trip A.
    8. Verify Seat 3 becomes available on Trip A.
    9. Verify Seat 3 remains occupied on Trip B.
    """
    test_uid = uuid.uuid4().hex[:8]
    trip_a_id = f"iso_trip_A_{test_uid}"
    trip_b_id = f"iso_trip_B_{test_uid}"

    # Step 1: Create Trip A and Trip B
    trip_a_data = {
        "trip_id": trip_a_id,
        "origin": "Bole Terminal",
        "destination": "Piazza Hub",
        "departure_date": "2026-11-20",
        "departure_time": "08:30 AM",
        "fare_price": 35.0,
        "total_seats": 14,
        "available_seats": 14,
        "booked_seats": 0,
        "booked_seats_list": [],
        "status": "active"
    }
    create_trip(trip_a_id, trip_a_data)

    trip_b_data = {
        "trip_id": trip_b_id,
        "origin": "Piazza Hub",
        "destination": "Bole Terminal",
        "departure_date": "2026-11-20",
        "departure_time": "09:30 AM",
        "fare_price": 35.0,
        "total_seats": 14,
        "available_seats": 14,
        "booked_seats": 0,
        "booked_seats_list": [],
        "status": "active"
    }
    create_trip(trip_b_id, trip_b_data)

    # Step 2: Book Seat 3 on Trip A
    res_a = BookingService.create_booking(MOCK_USER_1, {
        "trip_id": trip_a_id,
        "seats_booked": 1,
        "seat_number": "03",
        "payment_method": "telebirr"
    })
    assert res_a["success"] is True, f"Failed to book Seat 3 on Trip A: {res_a}"
    booking_a_id = res_a["booking"]["booking_id"]

    # Step 3: Verify Seat 3 is occupied on Trip A
    trip_a_refreshed = get_trip(trip_a_id)
    assert 3 in trip_a_refreshed.get("booked_seats_list", []), "Seat 3 should be in Trip A booked_seats_list"
    assert trip_a_refreshed["available_seats"] == 13
    assert trip_a_refreshed["booked_seats"] == 1

    bookings_a = BookingService.get_trip_bookings(trip_a_id)
    seat_nums_a = [b.get("seat_number") for b in bookings_a]
    assert any(parse_seat_numbers(s) == [3] for s in seat_nums_a), "Seat 3 should be occupied on Trip A"

    # Verify attempting to book Seat 3 on Trip A again fails with collision error
    collision_res = BookingService.create_booking(MOCK_USER_2, {
        "trip_id": trip_a_id,
        "seats_booked": 1,
        "seat_number": "3",
        "payment_method": "telebirr"
    })
    assert collision_res["success"] is False
    assert "already booked on this trip" in collision_res["error"]

    # Step 4: Verify Seat 3 is AVAILABLE on Trip B
    trip_b_check = get_trip(trip_b_id)
    assert 3 not in trip_b_check.get("booked_seats_list", []), "Seat 3 must NOT be in Trip B booked_seats_list"
    assert trip_b_check["available_seats"] == 14
    assert trip_b_check["booked_seats"] == 0

    bookings_b = BookingService.get_trip_bookings(trip_b_id)
    assert len(bookings_b) == 0, "Trip B must have zero bookings"

    # Step 5: Book Seat 3 on Trip B with another user
    res_b = BookingService.create_booking(MOCK_USER_2, {
        "trip_id": trip_b_id,
        "seats_booked": 1,
        "seat_number": "03",
        "payment_method": "telebirr"
    })
    assert res_b["success"] is True, f"Failed to book Seat 3 on Trip B: {res_b}"
    booking_b_id = res_b["booking"]["booking_id"]

    # Step 6: Verify Seat 3 is now occupied on both Trip A and Trip B independently
    trip_a_step6 = get_trip(trip_a_id)
    trip_b_step6 = get_trip(trip_b_id)
    assert 3 in trip_a_step6.get("booked_seats_list", []), "Trip A must have Seat 3 booked"
    assert 3 in trip_b_step6.get("booked_seats_list", []), "Trip B must have Seat 3 booked"
    assert trip_a_step6["available_seats"] == 13
    assert trip_b_step6["available_seats"] == 13

    # Step 7: Cancel the booking on Trip A
    cancel_a = BookingService.cancel_booking(booking_a_id, user_telegram_id=MOCK_USER_1)
    assert cancel_a["success"] is True, f"Failed to cancel Trip A booking: {cancel_a}"

    # Step 8: Verify Seat 3 becomes available on Trip A
    trip_a_step8 = get_trip(trip_a_id)
    assert 3 not in trip_a_step8.get("booked_seats_list", []), "Seat 3 must be freed on Trip A"
    assert trip_a_step8["available_seats"] == 14
    assert trip_a_step8["booked_seats"] == 0

    bookings_a_step8 = BookingService.get_trip_bookings(trip_a_id)
    assert len(bookings_a_step8) == 0, "Trip A bookings should have no active seats"

    # Verify Seat 3 can now be re-booked on Trip A
    rebook_a = BookingService.create_booking(MOCK_USER_3, {
        "trip_id": trip_a_id,
        "seats_booked": 1,
        "seat_number": "3",
        "payment_method": "telebirr"
    })
    assert rebook_a["success"] is True, "Seat 3 should be re-bookable on Trip A"

    # Step 9: Verify Seat 3 remains occupied on Trip B
    trip_b_step9 = get_trip(trip_b_id)
    assert 3 in trip_b_step9.get("booked_seats_list", []), "Seat 3 must remain occupied on Trip B"
    assert trip_b_step9["available_seats"] == 13
    assert trip_b_step9["booked_seats"] == 1

    bookings_b_step9 = BookingService.get_trip_bookings(trip_b_id)
    assert any(parse_seat_numbers(b.get("seat_number")) == [3] for b in bookings_b_step9), "Seat 3 must remain occupied on Trip B"

    # Verify booking Seat 3 on Trip B still fails because it's occupied on Trip B
    collision_b = BookingService.create_booking(MOCK_USER_1, {
        "trip_id": trip_b_id,
        "seats_booked": 1,
        "seat_number": "3",
        "payment_method": "telebirr"
    })
    assert collision_b["success"] is False
    assert "already booked on this trip" in collision_b["error"]


def test_multi_trip_multi_seat_cross_leakage_isolation():
    """
    Test 3 trips with multiple seats to ensure zero cross-trip state leakage:
    - Trip 1, Trip 2, Trip 3
    - User books multiple seats (4, 5) on Trip 1
    - User books seat 4 on Trip 2
    - Verify Trip 3 has all seats available
    - Verify Trip 1 seats 4, 5 occupied; Trip 2 seat 4 occupied; Trip 2 seat 5 available
    - Cancel Trip 2 seat 4; Trip 1 seats 4, 5 remain occupied
    """
    test_uid = uuid.uuid4().hex[:8]
    t1_id = f"leak_test_trip_1_{test_uid}"
    t2_id = f"leak_test_trip_2_{test_uid}"
    t3_id = f"leak_test_trip_3_{test_uid}"

    for tid in (t1_id, t2_id, t3_id):
        create_trip(tid, {
            "trip_id": tid,
            "origin": "Station A",
            "destination": "Station B",
            "departure_date": "2026-11-25",
            "departure_time": "10:00 AM",
            "fare_price": 40.0,
            "total_seats": 14,
            "available_seats": 14,
            "booked_seats": 0,
            "booked_seats_list": [],
            "status": "active"
        })

    # Book seats 4, 5 on Trip 1
    res_t1 = BookingService.create_booking(MOCK_USER_1, {
        "trip_id": t1_id,
        "seats_booked": 2,
        "seat_number": "04, 05",
        "payment_method": "telebirr"
    })
    assert res_t1["success"] is True

    # Book seat 4 on Trip 2
    res_t2 = BookingService.create_booking(MOCK_USER_2, {
        "trip_id": t2_id,
        "seats_booked": 1,
        "seat_number": "4",
        "payment_method": "telebirr"
    })
    assert res_t2["success"] is True
    bk_t2_id = res_t2["booking"]["booking_id"]

    # Verify Trip 3 has zero seats booked
    bookings_t3 = BookingService.get_trip_bookings(t3_id)
    assert len(bookings_t3) == 0
    assert get_trip(t3_id)["available_seats"] == 14

    # Verify Trip 2 has seat 4 booked but seat 5 is available
    t2_trip = get_trip(t2_id)
    assert 4 in t2_trip["booked_seats_list"]
    assert 5 not in t2_trip["booked_seats_list"]
    assert t2_trip["available_seats"] == 13

    # Book seat 5 on Trip 2 -> should succeed even though seat 5 is booked on Trip 1
    res_t2_seat5 = BookingService.create_booking(MOCK_USER_3, {
        "trip_id": t2_id,
        "seats_booked": 1,
        "seat_number": "5",
        "payment_method": "telebirr"
    })
    assert res_t2_seat5["success"] is True

    # Cancel seat 4 on Trip 2
    cancel_t2 = BookingService.cancel_booking(bk_t2_id, user_telegram_id=MOCK_USER_2)
    assert cancel_t2["success"] is True

    # Trip 1 seats 4 and 5 must still be occupied
    t1_trip = get_trip(t1_id)
    assert 4 in t1_trip["booked_seats_list"]
    assert 5 in t1_trip["booked_seats_list"]
    assert t1_trip["available_seats"] == 12

    # Trip 2 seat 4 is now free, but seat 5 is still occupied
    t2_trip_after = get_trip(t2_id)
    assert 4 not in t2_trip_after["booked_seats_list"]
    assert 5 in t2_trip_after["booked_seats_list"]
    assert t2_trip_after["available_seats"] == 13

    # Trip 3 still completely untouched
    t3_trip = get_trip(t3_id)
    assert t3_trip["available_seats"] == 14
    assert t3_trip["booked_seats"] == 0
    assert len(t3_trip["booked_seats_list"]) == 0


def test_api_trip_seat_isolation_endpoints():
    """
    Test through FastAPI HTTP endpoints:
    - POST /api/v1/bookings (on Trip A)
    - GET /api/v1/bookings/trip/{trip_id} (Trip A vs Trip B)
    - Duplicate seat booking on Trip A returns 400 Bad Request
    - Booking same seat on Trip B returns 201 Created
    - Cancellation on Trip A frees seat on Trip A only
    """
    test_uid = uuid.uuid4().hex[:8]
    trip_http_a = f"http_trip_A_{test_uid}"
    trip_http_b = f"http_trip_B_{test_uid}"

    for tid in (trip_http_a, trip_http_b):
        create_trip(tid, {
            "trip_id": tid,
            "origin": "Origin Terminal",
            "destination": "Dest Hub",
            "departure_date": "2026-12-01",
            "departure_time": "11:00 AM",
            "fare_price": 50.0,
            "total_seats": 14,
            "available_seats": 14,
            "booked_seats": 0,
            "booked_seats_list": [],
            "status": "active"
        })

    session_user = {"user_id": MOCK_USER_1, "role": "passenger", "verified": True}
    app.dependency_overrides[get_current_user] = lambda: session_user

    try:
        # 1. Book seat 7 on Trip A via API
        resp = client.post("/api/v1/bookings", json={
            "trip_id": trip_http_a,
            "seats_booked": 1,
            "seat_number": "07",
            "fare_price": 50.0,
            "total_amount": 50.0,
            "payment_method": "telebirr"
        })
        assert resp.status_code == 201, resp.text
        data_a = resp.json()
        assert data_a["success"] is True
        booking_id = data_a["booking"]["booking_id"]

        # 2. Check GET /api/v1/bookings/trip/{trip_id} for Trip A
        resp_get_a = client.get(f"/api/v1/bookings/trip/{trip_http_a}")
        assert resp_get_a.status_code == 200
        booked_a = resp_get_a.json().get("bookings", [])
        assert any(parse_seat_numbers(b.get("seat_number")) == [7] for b in booked_a)

        # 3. Check GET /api/v1/bookings/trip/{trip_id} for Trip B
        resp_get_b = client.get(f"/api/v1/bookings/trip/{trip_http_b}")
        assert resp_get_b.status_code == 200
        booked_b = resp_get_b.json().get("bookings", [])
        assert len(booked_b) == 0, "Trip B must have no bookings"

        # 4. Attempt to book seat 7 on Trip A again -> 400 Bad Request
        session_user["user_id"] = MOCK_USER_2
        resp_dup = client.post("/api/v1/bookings", json={
            "trip_id": trip_http_a,
            "seats_booked": 1,
            "seat_number": "7",
            "fare_price": 50.0,
            "total_amount": 50.0,
            "payment_method": "telebirr"
        })
        assert resp_dup.status_code == 400
        assert "already booked on this trip" in resp_dup.json().get("detail", "")

        # 5. Book seat 7 on Trip B -> 201 Created (Allowed!)
        resp_b = client.post("/api/v1/bookings", json={
            "trip_id": trip_http_b,
            "seats_booked": 1,
            "seat_number": "7",
            "fare_price": 50.0,
            "total_amount": 50.0,
            "payment_method": "telebirr"
        })
        assert resp_b.status_code == 201, resp_b.text
        assert resp_b.json()["success"] is True

        # 6. Cancel booking on Trip A
        session_user["user_id"] = MOCK_USER_1
        resp_cancel = client.post(f"/api/v1/bookings/{booking_id}/cancel")
        assert resp_cancel.status_code == 200, resp_cancel.text
        assert resp_cancel.json()["success"] is True

        # 7. Check Trip A now has seat 7 available
        resp_get_a_after = client.get(f"/api/v1/bookings/trip/{trip_http_a}")
        assert len(resp_get_a_after.json().get("bookings", [])) == 0

        # 8. Check Trip B still has seat 7 occupied
        resp_get_b_after = client.get(f"/api/v1/bookings/trip/{trip_http_b}")
        assert any(parse_seat_numbers(b.get("seat_number")) == [7] for b in resp_get_b_after.json().get("bookings", []))
    finally:
        app.dependency_overrides.pop(get_current_user, None)
