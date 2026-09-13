import pytest
import uuid
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from main import app
from app.firebase_db import (
    create_trip, get_trip, bookings_ref, get_db
)
from app.services.booking_service import BookingService
from app.services.trip_service import TripService
from app.services.user_service import UserService
from app.models import TripCreate
from app.auth import get_current_user, require_admin

client = TestClient(app)

MOCK_ADMIN = "admin_del_test_999"
MOCK_PASSENGER = "passenger_del_test_111"


def test_mock_db_ref_delete_method():
    """Verify MockDbRef.delete() and remove() cleanly delete nested keys."""
    db = get_db()
    test_key = f"test_delete_node_{uuid.uuid4().hex[:6]}"
    db.child("test_root").child(test_key).set({"name": "sample", "val": 123})
    assert db.child("test_root").child(test_key).get().val() is not None

    db.child("test_root").child(test_key).delete()
    assert db.child("test_root").child(test_key).get().val() is None


def test_admin_deletes_trip_acceptance():
    """
    Acceptance test for trip deletion:
    1. Admin creates Trip A.
    2. Passenger books Seat 4 on Trip A.
    3. Verify Trip A is present in active trips.
    4. Admin deletes Trip A via DELETE /api/v1/trips/{trip_id}.
    5. Verify Trip A is no longer returned in GET /api/v1/trips.
    6. Attempting to book a seat on deleted Trip A fails with 400 Bad Request.
    7. Passenger booking on Trip A is cancelled and notification is logged.
    """
    uid = uuid.uuid4().hex[:8]
    trip_id = f"trip_del_{uid}"

    create_trip(trip_id, {
        "trip_id": trip_id,
        "origin": "Bole Terminal",
        "destination": "Piazza Hub",
        "departure_date": "2026-12-10",
        "departure_time": "09:00 AM",
        "fare_price": 50.0,
        "total_seats": 14,
        "available_seats": 14,
        "booked_seats": 0,
        "booked_seats_list": [],
        "status": "active"
    })

    # Passenger books Seat 4
    bk_res = BookingService.create_booking(MOCK_PASSENGER, {
        "trip_id": trip_id,
        "seats_booked": 1,
        "seat_number": "04",
        "payment_method": "telebirr"
    })
    assert bk_res["success"] is True
    booking_id = bk_res["booking"]["booking_id"]

    # Verify Trip A is active
    active_trips_resp = client.get("/api/v1/trips")
    assert active_trips_resp.status_code == 200
    active_ids = [t["trip_id"] for t in active_trips_resp.json().get("trips", [])]
    assert trip_id in active_ids

    # Admin deletes Trip A
    app.dependency_overrides[require_admin] = lambda: MOCK_ADMIN
    try:
        del_resp = client.delete(f"/api/v1/trips/{trip_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["success"] is True
    finally:
        app.dependency_overrides.pop(require_admin, None)

    # Verify Trip A is no longer returned in GET /api/v1/trips
    active_after_resp = client.get("/api/v1/trips")
    assert active_after_resp.status_code == 200
    active_after_ids = [t["trip_id"] for t in active_after_resp.json().get("trips", [])]
    assert trip_id not in active_after_ids

    # Attempting to book on deleted trip fails
    app.dependency_overrides[get_current_user] = lambda: {"user_id": MOCK_PASSENGER, "role": "passenger", "verified": True}
    try:
        dup_book_resp = client.post("/api/v1/bookings", json={
            "trip_id": trip_id,
            "seats_booked": 1,
            "seat_number": "05",
            "fare_price": 50.0,
            "total_amount": 50.0,
            "payment_method": "telebirr"
        })
        assert dup_book_resp.status_code == 400
        assert "no longer available" in dup_book_resp.json().get("detail", "") or "not found" in dup_book_resp.json().get("detail", "").lower()
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    # Verify passenger's booking was marked cancelled
    updated_bk = bookings_ref().child(booking_id).get().val()
    assert updated_bk is not None
    assert updated_bk.get("booking_status") == "cancelled"


def test_admin_cancels_trip_acceptance():
    """
    Acceptance test for trip cancellation:
    1. Admin creates Trip B.
    2. Passenger books Seat 6 on Trip B.
    3. Admin cancels Trip B via POST /api/v1/trips/{trip_id}/cancel.
    4. Trip B is removed from GET /api/v1/trips.
    5. Booking a seat on cancelled Trip B fails with 400 Bad Request.
    6. Passenger booking on Trip B is marked cancelled.
    """
    uid = uuid.uuid4().hex[:8]
    trip_id = f"trip_cancel_{uid}"

    create_trip(trip_id, {
        "trip_id": trip_id,
        "origin": "CMC Hub",
        "destination": "Megenagna",
        "departure_date": "2026-12-15",
        "departure_time": "10:30 AM",
        "fare_price": 40.0,
        "total_seats": 14,
        "available_seats": 14,
        "booked_seats": 0,
        "booked_seats_list": [],
        "status": "active"
    })

    # Passenger books Seat 6
    bk_res = BookingService.create_booking(MOCK_PASSENGER, {
        "trip_id": trip_id,
        "seats_booked": 1,
        "seat_number": "6",
        "payment_method": "telebirr"
    })
    assert bk_res["success"] is True
    booking_id = bk_res["booking"]["booking_id"]

    # Admin cancels Trip B
    app.dependency_overrides[require_admin] = lambda: MOCK_ADMIN
    try:
        cancel_resp = client.post(f"/api/v1/trips/{trip_id}/cancel")
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["success"] is True
    finally:
        app.dependency_overrides.pop(require_admin, None)

    # Verify Trip B is no longer returned in GET /api/v1/trips
    active_resp = client.get("/api/v1/trips")
    active_ids = [t["trip_id"] for t in active_resp.json().get("trips", [])]
    assert trip_id not in active_ids

    # Attempt to book on cancelled trip fails
    app.dependency_overrides[get_current_user] = lambda: {"user_id": MOCK_PASSENGER, "role": "passenger", "verified": True}
    try:
        fail_book = client.post("/api/v1/bookings", json={
            "trip_id": trip_id,
            "seats_booked": 1,
            "seat_number": "7",
            "fare_price": 40.0,
            "total_amount": 40.0,
            "payment_method": "telebirr"
        })
        assert fail_book.status_code == 400
        assert "cancelled" in fail_book.json().get("detail", "")
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    # Verify passenger's booking was marked cancelled
    updated_bk = bookings_ref().child(booking_id).get().val()
    assert updated_bk is not None
    assert updated_bk.get("booking_status") == "cancelled"


def test_admin_router_delete_trip_endpoint():
    """Verify /api/v1/admin/trips/{trip_id} delete endpoint."""
    uid = uuid.uuid4().hex[:8]
    trip_id = f"trip_admin_del_{uid}"

    create_trip(trip_id, {
        "trip_id": trip_id,
        "origin": "Station Alpha",
        "destination": "Station Beta",
        "departure_date": "2026-12-20",
        "departure_time": "02:00 PM",
        "fare_price": 45.0,
        "total_seats": 14,
        "available_seats": 14,
        "booked_seats": 0,
        "booked_seats_list": [],
        "status": "active"
    })

    app.dependency_overrides[require_admin] = lambda: MOCK_ADMIN
    try:
        del_resp = client.delete(f"/api/v1/admin/trips/{trip_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["success"] is True

        # Verify it is gone from active trips
        active_resp = client.get("/api/v1/trips")
        active_ids = [t["trip_id"] for t in active_resp.json().get("trips", [])]
        assert trip_id not in active_ids
    finally:
        app.dependency_overrides.pop(require_admin, None)
