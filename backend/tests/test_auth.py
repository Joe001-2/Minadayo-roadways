import hmac
import hashlib
import json
import urllib.parse
import time
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from main import app
from app.auth import verify_telegram_init_data, verify_firebase_id_token
from app.services.user_service import UserService
from app.services.booking_service import BookingService
from app.config import settings

client = TestClient(app)
BOT_TOKEN = settings.TELEGRAM_BOT_TOKEN or "8438043227:AAHJ9D4jC7iotNf3Dpzv85LodFYdYQlC2D0"


def generate_tg_init_data(user_dict, auth_date=None, bot_token=BOT_TOKEN):
    user_str = json.dumps(user_dict, separators=(",", ":"))
    ts = auth_date if auth_date is not None else int(time.time())
    params = {
        "auth_date": str(ts),
        "query_id": "AAHdF6IQAAAAAN0XohD123",
        "user": user_str
    }
    pairs = [f"{k}={params[k]}" for k in sorted(params.keys())]
    data_check_string = "\n".join(pairs)
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    calc_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    params["hash"] = calc_hash
    return urllib.parse.urlencode(params)


# ── 1. Valid Firebase token accepted ──────────────────────────────────────────

def test_valid_firebase_token_accepted():
    mock_user = {
        "uid": "fb_valid_user_1",
        "email": "user1@example.com",
        "name": "User One",
        "phone_number": "+251911000111"
    }
    with patch("app.auth.fb_auth.verify_id_token", return_value=mock_user):
        res = client.get("/api/v1/users/session/me", headers={"Authorization": "Bearer valid_token_123"})
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert data["session"]["verified"] is True
        assert data["session"]["user_id"] == "fb_valid_user_1"
        assert data["session"]["email"] == "user1@example.com"


# ── 2. Expired / garbage token => 401 ─────────────────────────────────────────

def test_garbage_firebase_token_rejected():
    with patch("app.auth.fb_auth.verify_id_token", side_effect=Exception("Invalid token signature")):
        res = client.get("/api/v1/users/me/profile", headers={"Authorization": "Bearer garbage_token"})
        assert res.status_code == 401
        assert "Authentication required" in res.json().get("detail", "")


# ── 3. Bare X-User-ID / X-Telegram-ID header => 401 ────────────────────────────

def test_bare_header_rejected_on_protected_endpoints():
    res = client.get("/api/v1/users/me/profile", headers={"X-User-ID": "fake_uid", "X-Telegram-ID": "fake_tg"})
    assert res.status_code == 401

    res_post = client.post("/api/v1/users/auth/sync", json={"first_name": "Attacker"}, headers={"X-User-ID": "fake_uid"})
    assert res_post.status_code == 401

    res_admin = client.post("/api/v1/users/request_admin", json={}, headers={"X-User-ID": "fake_uid"})
    assert res_admin.status_code == 401


# ── 4. Replayed Telegram initData (> 24 hours old) => 401 ──────────────────────

def test_replayed_telegram_init_data_rejected():
    # 25 hours ago
    expired_timestamp = int(time.time()) - (25 * 3600)
    init_data = generate_tg_init_data({"id": 11223344, "username": "replayer"}, auth_date=expired_timestamp)
    
    verified = verify_telegram_init_data(init_data)
    assert verified is None

    res = client.get("/api/v1/users/me/profile", headers={"X-Telegram-Init-Data": init_data})
    assert res.status_code == 401


def test_fresh_telegram_init_data_accepted():
    # Fresh timestamp
    init_data = generate_tg_init_data({"id": 11223344, "first_name": "Fresh", "username": "fresh_user"})
    
    verified = verify_telegram_init_data(init_data)
    assert verified is not None
    assert verified["telegram_id"] == "11223344"

    res = client.get("/api/v1/users/session/me", headers={"X-Telegram-Init-Data": init_data})
    assert res.status_code == 200
    data = res.json()
    assert data["session"]["verified"] is True
    assert data["session"]["user_id"] == "11223344"


# ── 5. IDOR Attempt (User A reading User B's profile / bookings) => 403 ─────────

def test_idor_protection_blocks_unauthorized_user():
    user_a = {"uid": "user_a_123", "email": "a@example.com"}
    with patch("app.auth.fb_auth.verify_id_token", return_value=user_a):
        # User A tries to view User B's profile
        res_profile = client.get(
            "/api/v1/users/user_b_456/profile",
            headers={"Authorization": "Bearer token_a"}
        )
        assert res_profile.status_code == 403

        # User A tries to view User B's bookings
        res_bookings = client.get(
            "/api/v1/users/user_b_456/bookings",
            headers={"Authorization": "Bearer token_a"}
        )
        assert res_bookings.status_code == 403

        # User A tries to view User B's notifications
        res_notifs = client.get(
            "/api/v1/users/user_b_456/notifications",
            headers={"Authorization": "Bearer token_a"}
        )
        assert res_notifs.status_code == 403

        # User A CAN view User A's own profile
        res_own = client.get(
            "/api/v1/users/user_a_123/profile",
            headers={"Authorization": "Bearer token_a"}
        )
        assert res_own.status_code == 200


# ── 6. Normal user hitting admin endpoint => 403; Admin allowed => 200 ────────

def test_admin_authorization_enforced():
    normal_user = {"uid": "regular_user_99", "email": "user99@example.com"}
    admin_user = {"uid": "admin_user_77", "email": "admin77@example.com"}

    # 1. Normal user denied admin dashboard
    with patch("app.auth.fb_auth.verify_id_token", return_value=normal_user), \
         patch("app.auth.get_user", return_value={"role": "user"}):
        res = client.get("/api/v1/admin/dashboard", headers={"Authorization": "Bearer normal_token"})
        assert res.status_code == 403

    # 2. Admin allowed access
    with patch("app.auth.fb_auth.verify_id_token", return_value=admin_user), \
         patch("app.auth.get_user", return_value={"role": "admin"}):
        res = client.get("/api/v1/admin/dashboard", headers={"Authorization": "Bearer admin_token"})
        assert res.status_code == 200
        assert res.json()["success"] is True


# ── 7. Rate Limiter Triggers ──────────────────────────────────────────────────

def test_rate_limiter_triggers_on_sync():
    user = {"uid": "rate_limit_user", "email": "rl@example.com"}
    with patch("app.auth.fb_auth.verify_id_token", return_value=user):
        statuses = []
        for _ in range(15):
            res = client.post(
                "/api/v1/users/auth/sync",
                json={"first_name": "RL"},
                headers={"Authorization": "Bearer rl_token"}
            )
            statuses.append(res.status_code)
        
        # At least one request should be rate limited with 429
        assert 429 in statuses


# ── 8. Telegram Webhook Secret Token Validation ───────────────────────────────

def test_telegram_webhook_secret_validation():
    with patch("app.config.settings.TELEGRAM_WEBHOOK_SECRET", "super_secret_webhook_key_123"):
        # Without secret header => 403
        res_no_secret = client.post(
            "/api/v1/telegram/webhook",
            json={"message": {"text": "hello"}}
        )
        assert res_no_secret.status_code == 403

        # With wrong secret => 403
        res_bad_secret = client.post(
            "/api/v1/telegram/webhook",
            json={"message": {"text": "hello"}},
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong_key"}
        )
        assert res_bad_secret.status_code == 403

        # With valid secret => 200
        res_valid = client.post(
            "/api/v1/telegram/webhook",
            json={"message": {"text": "hello"}},
            headers={"X-Telegram-Bot-Api-Secret-Token": "super_secret_webhook_key_123"}
        )
        assert res_valid.status_code == 200
        assert res_valid.json()["ok"] is True


# ── 9. User Preferences GET / PUT ─────────────────────────────────────────────

def test_user_preferences_get_and_put():
    user = {"uid": "prefs_test_user", "email": "prefs@example.com"}
    with patch("app.auth.fb_auth.verify_id_token", return_value=user):
        # Update preferences
        new_prefs = {
            "home_location": "Bole Atlas",
            "work_location": "Kazanchis",
            "preferred_payment_method": "telebirr",
            "notify_new_rides": True,
            "notify_promotions": False,
            "preferred_departure_window": "morning"
        }
        res_put = client.put(
            "/api/v1/users/me/preferences",
            json=new_prefs,
            headers={"Authorization": "Bearer prefs_token"}
        )
        assert res_put.status_code == 200
        assert res_put.json()["success"] is True
        assert res_put.json()["preferences"]["home_location"] == "Bole Atlas"
        assert res_put.json()["preferences"]["preferred_departure_window"] == "morning"

        # Get preferences
        res_get = client.get(
            "/api/v1/users/me/preferences",
            headers={"Authorization": "Bearer prefs_token"}
        )
        assert res_get.status_code == 200
        assert res_get.json()["preferences"]["work_location"] == "Kazanchis"
        assert res_get.json()["preferences"]["notify_promotions"] is False


# ── 10. Ride History Indexing & Pagination ────────────────────────────────────

def test_user_ride_history_pagination():
    user_id = "ride_history_test_user"
    user = {"uid": user_id, "email": "rides@example.com"}
    
    # Record test rides in index
    UserService.record_user_ride(user_id, "ride_1", {
        "trip_id": "trip_test_101",
        "status": "confirmed",
        "seats": 2,
        "amount": 70.0,
        "booked_at": "2026-08-20T10:00:00"
    })
    UserService.record_user_ride(user_id, "ride_2", {
        "trip_id": "trip_test_102",
        "status": "completed",
        "seats": 1,
        "amount": 35.0,
        "booked_at": "2026-08-21T12:00:00"
    })

    with patch("app.auth.fb_auth.verify_id_token", return_value=user):
        res = client.get(
            "/api/v1/users/me/rides?limit=10",
            headers={"Authorization": "Bearer rides_token"}
        )
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert data["total_count"] >= 2
        assert any(r["ride_id"] == "ride_1" for r in data["rides"])

        # Filter by status
        res_filtered = client.get(
            "/api/v1/users/me/rides?status=completed",
            headers={"Authorization": "Bearer rides_token"}
        )
        assert res_filtered.status_code == 200
        assert all(r["status"] == "completed" for r in res_filtered.json()["rides"])


# ── 11. Admin-targeted Notifications & Read Status ────────────────────────────

def test_admin_notifications_dispatch_and_read():
    admin = {"uid": "admin_notif_sender", "email": "admin@example.com"}
    user_recipient = {"uid": "target_user_88", "email": "target88@example.com"}

    # Initialize recipient user
    UserService.create_or_update_user("target_user_88", {
        "first_name": "Target",
        "email": "target88@example.com"
    })

    # Admin sends notification to target user
    with patch("app.auth.fb_auth.verify_id_token", return_value=admin), \
         patch("app.auth.get_user", return_value={"role": "admin"}):
        res_send = client.post(
            "/api/v1/admin/notifications",
            json={
                "target": "user",
                "user_id": "target_user_88",
                "title": "Welcome Discount",
                "message": "Enjoy 20% off your next ride!"
            },
            headers={"Authorization": "Bearer admin_token"}
        )
        assert res_send.status_code == 200
        assert res_send.json()["success"] is True
        assert res_send.json()["recipients_count"] == 1

    # Recipient checks notifications
    with patch("app.auth.fb_auth.verify_id_token", return_value=user_recipient):
        res_notifs = client.get(
            "/api/v1/users/me/notifications",
            headers={"Authorization": "Bearer user_token"}
        )
        assert res_notifs.status_code == 200
        notifs = res_notifs.json()["notifications"]
        assert len(notifs) >= 1
        found = [n for n in notifs if n["title"] == "Welcome Discount"]
        assert len(found) > 0
        notif_id = found[0]["notification_id"]
        assert found[0]["read"] is False

        # Mark as read
        res_read = client.post(
            "/api/v1/users/me/notifications/read",
            json={"notification_id": notif_id},
            headers={"Authorization": "Bearer user_token"}
        )
        assert res_read.status_code == 200

        # Verify read is True
        res_notifs_after = client.get(
            "/api/v1/users/me/notifications",
            headers={"Authorization": "Bearer user_token"}
        )
        updated = [n for n in res_notifs_after.json()["notifications"] if n["notification_id"] == notif_id][0]
        assert updated["read"] is True


# ── 12. Account Linking (Firebase UID <-> Telegram ID) ────────────────────────

def test_account_linking_merges_records():
    fb_uid = "fb_linked_account_test"
    tg_id = "987654321"

    # Pre-create standalone Telegram user with FAYDA verification and ride index
    UserService.create_or_update_user(tg_id, {
        "first_name": "Telegram",
        "last_name": "User",
        "fayda_verified": True,
        "fayda_id_number": "1234567890124",
        "rides_completed": 3
    })
    UserService.record_user_ride(tg_id, "tg_standalone_ride", {
        "trip_id": "trip_standalone",
        "status": "completed",
        "seats": 1,
        "amount": 35.0,
        "booked_at": "2026-08-15T09:00:00"
    })

    # Perform account linking
    res = UserService.link_telegram_account(fb_uid, tg_id)
    assert res["success"] is True

    # Check merged profile on canonical Firebase UID
    profile = UserService.get_user_profile(fb_uid)
    assert profile is not None
    assert profile["fayda_verified"] is True
    assert profile["telegram_id"] == tg_id
    assert profile["rides_completed"] >= 3

    # Check that ride history is accessible under canonical Firebase UID
    rides_res = UserService.get_user_rides(fb_uid)
    assert any(r["ride_id"] == "tg_standalone_ride" for r in rides_res["rides"])
