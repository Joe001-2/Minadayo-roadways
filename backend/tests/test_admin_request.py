from fastapi.testclient import TestClient
from unittest.mock import patch

from main import app


client = TestClient(app)


def test_request_admin_accepts_query_param():
    with patch("app.routes.users.UserService.get_user_profile", return_value={"role": "user"}), \
         patch("app.routes.users.UserService.update_profile", return_value=True), \
         patch("app.routes.users.UserService.log_activity", return_value=None):
        response = client.post("/api/v1/users/request_admin?telegram_id=12345")

    assert response.status_code == 200
    assert response.json()["success"] is True
