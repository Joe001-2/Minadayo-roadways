from fastapi.testclient import TestClient
from unittest.mock import patch

from main import app

client = TestClient(app)

MOCK_USER_SESSION = {
    "uid": "12345",
    "email": "user12345@example.com",
    "name": "User 12345"
}


def test_request_admin_with_authenticated_session():
    with patch("app.auth.fb_auth.verify_id_token", return_value=MOCK_USER_SESSION), \
         patch("app.routes.users.UserService.get_user_profile", return_value={"role": "user"}), \
         patch("app.routes.users.UserService.update_profile", return_value=True), \
         patch("app.routes.users.UserService.log_activity", return_value=None):
        response = client.post(
            "/api/v1/users/request_admin",
            headers={"Authorization": "Bearer valid_token"}
        )

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_get_profile_auto_creates_user():
    with patch("app.auth.fb_auth.verify_id_token", return_value=MOCK_USER_SESSION), \
         patch("app.routes.users.UserService.get_user_profile", return_value=None), \
         patch("app.routes.users.UserService.create_or_update_user", return_value={"telegram_id": "12345", "role": "user"}) as create_mock, \
         patch("app.routes.users.UserService.log_activity", return_value=None):
        response = client.get(
            "/api/v1/users/12345/profile",
            headers={"Authorization": "Bearer valid_token"}
        )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["user"]["telegram_id"] == "12345"
    create_mock.assert_called_once()


def test_record_user_activity():
    with patch("app.auth.fb_auth.verify_id_token", return_value=MOCK_USER_SESSION), \
         patch("app.routes.users.UserService.log_activity", return_value=None) as log_mock:
        response = client.post(
            "/api/v1/users/12345/activity",
            json={"action": "theme_change", "details": "Dark mode enabled"},
            headers={"Authorization": "Bearer valid_token"}
        )

    assert response.status_code == 200
    assert response.json()["success"] is True
    log_mock.assert_called_once_with("12345", "theme_change", "Dark mode enabled")
