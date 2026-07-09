import asyncio
from unittest.mock import patch

from app.auth import get_current_user_role


def test_get_current_user_role_accepts_x_user_id_header():
    with patch("app.auth.get_user", return_value={"role": "admin", "is_banned": False}):
        role = asyncio.run(get_current_user_role(telegram_id=None, x_user_id="12345"))

    assert role == "admin"
