import asyncio
from unittest.mock import patch

from app.auth import get_current_user_role, get_authenticated_session


def test_get_current_user_role_resolves_db_role():
    mock_fb = {"uid": "admin_uid", "email": "admin@example.com"}
    with patch("app.auth.fb_auth.verify_id_token", return_value=mock_fb), \
         patch("app.auth.get_user", return_value={"role": "admin", "is_banned": False}):
        session = asyncio.run(get_authenticated_session(authorization="Bearer admin_token"))
        role = asyncio.run(get_current_user_role(session=session))

    assert role == "admin"


def test_get_current_user_role_resolves_superadmin():
    mock_fb = {"uid": "super_uid", "email": "josemedia0314@gmail.com"}
    with patch("app.auth.SUPERADMIN_EMAIL", "josemedia0314@gmail.com"), \
         patch("app.auth.fb_auth.verify_id_token", return_value=mock_fb), \
         patch("app.auth.get_user", return_value={"role": "user", "is_banned": False}):
        session = asyncio.run(get_authenticated_session(authorization="Bearer super_token"))
        role = asyncio.run(get_current_user_role(session=session))

    assert role == "superadmin"
