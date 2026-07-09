import asyncio
import os
from unittest.mock import patch

from app.auth import get_current_user_role


def test_get_current_user_role_accepts_x_user_id_header():
    with patch("app.auth.get_user", return_value={"role": "admin", "is_banned": False}):
        role = asyncio.run(get_current_user_role(telegram_id=None, x_user_id="12345"))

    assert role == "admin"


def test_get_current_user_role_accepts_superadmin_username():
    with patch("app.auth.SUPERADMIN_TELEGRAM_ID", "@truth_0314"), \
         patch("app.auth.get_user", return_value={"role": "user", "is_banned": False, "username": "truth_0314"}):
        role = asyncio.run(get_current_user_role(telegram_id="999999999"))

    assert role == "superadmin"
