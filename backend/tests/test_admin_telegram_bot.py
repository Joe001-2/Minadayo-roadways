import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient

from main import app
from app.config import settings
from app.admin_telegram_bot import (
    is_authorized_admin,
    process_admin_update,
    mask_phone_number
)

client = TestClient(app)


def test_mask_phone_number():
    assert mask_phone_number("+251911223344") == "+25191 **** 44"
    assert mask_phone_number("") == "N/A"
    assert mask_phone_number("0911223344") == "091122 **** 44"


def test_authorization_checks():
    super_admin = (settings.SUPERADMIN_TELEGRAM_ID or "@truth_0314").lstrip("@")
    # SuperAdmin by username
    assert is_authorized_admin("999999", username=super_admin) is True
    # SuperAdmin by telegram ID
    assert is_authorized_admin(super_admin, username="random_name") is True
    # Unauthorized stranger
    assert is_authorized_admin("attacker_12345", username="stranger_danger") is False


import asyncio


def test_silent_drop_for_unauthorized_user():
    """Verify unauthorized users are silently dropped and receive no outbound messages."""
    update = {
        "message": {
            "message_id": 101,
            "from": {"id": 99999999, "username": "unauthorized_hacker", "first_name": "Hacker"},
            "chat": {"id": 99999999},
            "text": "/start"
        }
    }

    with patch("app.admin_telegram_bot.send_admin_message", new_callable=AsyncMock) as mock_send:
        handled = asyncio.run(process_admin_update(update))
        assert handled is False
        mock_send.assert_not_called()


def test_authorized_superadmin_start_command():
    """Verify superadmin /start sends dashboard greeting with action buttons."""
    super_admin = (settings.SUPERADMIN_TELEGRAM_ID or "@truth_0314").lstrip("@")
    update = {
        "message": {
            "message_id": 102,
            "from": {"id": 123456, "username": super_admin, "first_name": "Jose"},
            "chat": {"id": 123456},
            "text": "/start"
        }
    }

    with patch("app.admin_telegram_bot.send_admin_message", new_callable=AsyncMock) as mock_send:
        mock_send.return_value = {"ok": True}
        handled = asyncio.run(process_admin_update(update))
        assert handled is True
        assert mock_send.called
        args, kwargs = mock_send.call_args
        assert args[0] == 123456
        assert "Minadayo Fleet & Ops Console" in args[1]
        assert "reply_markup" in kwargs
        assert "inline_keyboard" in kwargs["reply_markup"]


def test_authorized_superadmin_dashboard_command():
    """Verify /dashboard returns operations pulse and metrics."""
    super_admin = (settings.SUPERADMIN_TELEGRAM_ID or "@truth_0314").lstrip("@")
    update = {
        "message": {
            "message_id": 103,
            "from": {"id": 123456, "username": super_admin, "first_name": "Jose"},
            "chat": {"id": 123456},
            "text": "/dashboard"
        }
    }

    with patch("app.admin_telegram_bot.send_admin_message", new_callable=AsyncMock) as mock_send:
        mock_send.return_value = {"ok": True}
        handled = asyncio.run(process_admin_update(update))
        assert handled is True
        assert mock_send.called
        args, _ = mock_send.call_args
        assert "Minadayo Operations Pulse" in args[1]


def test_authorized_superadmin_trips_command():
    """Verify /trips lists fleet cards."""
    super_admin = (settings.SUPERADMIN_TELEGRAM_ID or "@truth_0314").lstrip("@")
    update = {
        "message": {
            "message_id": 104,
            "from": {"id": 123456, "username": super_admin, "first_name": "Jose"},
            "chat": {"id": 123456},
            "text": "/trips"
        }
    }

    with patch("app.admin_telegram_bot.send_admin_message", new_callable=AsyncMock) as mock_send:
        mock_send.return_value = {"ok": True}
        handled = asyncio.run(process_admin_update(update))
        assert handled is True
        assert mock_send.called


def test_callback_query_routing():
    """Verify callback queries are acknowledged and processed for authorized admin."""
    super_admin = (settings.SUPERADMIN_TELEGRAM_ID or "@truth_0314").lstrip("@")
    update = {
        "callback_query": {
            "id": "cq_999",
            "from": {"id": 123456, "username": super_admin, "first_name": "Jose"},
            "message": {
                "message_id": 201,
                "chat": {"id": 123456}
            },
            "data": "admin:stats"
        }
    }

    with patch("app.admin_telegram_bot.answer_callback_query", new_callable=AsyncMock) as mock_ack, \
         patch("app.admin_telegram_bot.edit_admin_message", new_callable=AsyncMock) as mock_edit:
        mock_ack.return_value = {"ok": True}
        mock_edit.return_value = {"ok": True}

        handled = asyncio.run(process_admin_update(update))
        assert handled is True
        mock_ack.assert_called_with("cq_999")
        assert mock_edit.called



def test_admin_webhook_endpoint_secret_validation():
    """Verify webhook endpoint validates secret token properly."""
    with patch("app.config.settings.TELEGRAM_ADMIN_WEBHOOK_SECRET", "super_admin_secret_token_abc"):
        # 1. Reject invalid secret token
        res_fail = client.post(
            f"{settings.API_PREFIX}/telegram/admin-webhook",
            json={"update_id": 1},
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong_token"}
        )
        assert res_fail.status_code == 403

        # 2. Accept valid secret token
        res_ok = client.post(
            f"{settings.API_PREFIX}/telegram/admin-webhook",
            json={"update_id": 2},
            headers={"X-Telegram-Bot-Api-Secret-Token": "super_admin_secret_token_abc"}
        )
        assert res_ok.status_code == 200
        assert res_ok.json() == {"ok": True}
