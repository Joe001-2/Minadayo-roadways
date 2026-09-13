import hmac
import hashlib
import json
import urllib.parse
from fastapi.testclient import TestClient
from unittest.mock import patch

from main import app
from app.auth import verify_telegram_init_data, verify_firebase_id_token, BOT_TOKEN as AUTH_BOT_TOKEN
from app.config import settings

client = TestClient(app)
BOT_TOKEN = AUTH_BOT_TOKEN or settings.TELEGRAM_BOT_TOKEN or "8438043227:AAHJ9D4jC7iotNf3Dpzv85LodFYdYQlC2D0"


import time

def generate_valid_telegram_init_data(user_dict, bot_token=BOT_TOKEN, auth_date=None):
    user_str = json.dumps(user_dict, separators=(",", ":"))
    params = {
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
        "query_id": "AAHdF6IQAAAAAN0XohD123",
        "user": user_str
    }
    pairs = [f"{k}={params[k]}" for k in sorted(params.keys())]
    data_check_string = "\n".join(pairs)
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    calc_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    params["hash"] = calc_hash
    return urllib.parse.urlencode(params)


def test_unverified_spoofed_telegram_id_fails_admin_access():
    """Verify that an attacker simply setting X-Telegram-ID: @truth_0314 CANNOT access admin endpoints."""
    res = client.get("/api/v1/admin/dashboard", headers={"X-Telegram-ID": "@truth_0314"})
    assert res.status_code in [401, 403]


def test_cryptographic_telegram_init_data_success():
    """Verify that a legitimate Telegram user with valid HMAC passes verification."""
    init_data = generate_valid_telegram_init_data({
        "id": 999123456,
        "first_name": "Truth",
        "username": "truth_0314"
    })
    
    verified = verify_telegram_init_data(init_data)
    assert verified is not None
    assert verified["username"] == "truth_0314"
    assert verified["telegram_id"] == "999123456"

    # Now call session/me with valid initData header
    res = client.get("/api/v1/users/session/me", headers={"X-Telegram-Init-Data": init_data})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["session"]["verified"] is True
    assert data["session"]["role"] == "superadmin"


def test_tampered_telegram_init_data_rejected():
    """Verify that any modification to the user payload or hash is rejected."""
    init_data = generate_valid_telegram_init_data({
        "id": 999123456,
        "first_name": "Truth",
        "username": "truth_0314"
    })
    # Tamper with username in query string without knowing bot token secret key
    tampered = init_data.replace("truth_0314", "another_user")
    verified = verify_telegram_init_data(tampered)
    assert verified is None


def test_firebase_token_verification_superadmin():
    """Verify that a verified Firebase token matching SUPERADMIN_EMAIL grants superadmin access."""
    mock_decoded = {
        "uid": "fb_user_12345",
        "email": "josemedia0314@gmail.com",
        "name": "Jose Media",
        "phone_number": "+251911223344",
        "picture": "https://example.com/photo.jpg"
    }

    with patch("app.auth.fb_auth.verify_id_token", return_value=mock_decoded):
        res = client.get("/api/v1/users/session/me", headers={"Authorization": "Bearer mock_valid_jwt"})
        assert res.status_code == 200
        data = res.json()
        assert data["session"]["verified"] is True
        assert data["session"]["role"] == "superadmin"
        assert data["session"]["email"] == "josemedia0314@gmail.com"


def test_claim_developer_superadmin_endpoint_is_removed():
    """Verify that the insecure backdoor /claim_developer_superadmin is completely gone."""
    res = client.post("/api/v1/users/claim_developer_superadmin", json={"telegram_id": "attacker"})
    assert res.status_code in [404, 405]


def test_unauthenticated_profile_update_rejected():
    """Verify that unauthenticated callers cannot update profile without verified login."""
    res = client.put(
        "/api/v1/users/unauth_user/profile",
        json={"first_name": "NewName", "last_name": "NewLast"}
    )
    assert res.status_code == 401
    assert "Authentication required" in res.json().get("detail", "")


def test_authenticated_profile_update_allowed():
    """Verify that a verified Firebase user can update their profile."""
    mock_decoded = {
        "uid": "verified_traveler_123",
        "email": "traveler@example.com",
        "name": "Traveler One"
    }
    with patch("app.auth.fb_auth.verify_id_token", return_value=mock_decoded):
        res = client.put(
            "/api/v1/users/verified_traveler_123/profile",
            json={"first_name": "Verified", "last_name": "Traveler"},
            headers={"Authorization": "Bearer valid_traveler_token"}
        )
        assert res.status_code == 200
        assert res.json().get("success") is True
