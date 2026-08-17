import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import openpyxl
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from main import app
from app.services.excel_service import ExcelService, EXCEL_FILE_PATH
from app.services.user_service import UserService

client = TestClient(app)

def test_excel_service_sync_and_read():
    test_user = {
        "telegram_id": "test_999888",
        "first_name": "Abebe",
        "last_name": "Bikila",
        "full_name": "Abebe Bikila",
        "username": "abebe_run",
        "phone_number": "+251911223344",
        "role": "user",
        "fayda_verified": True,
        "rides_completed": 5,
        "rating": 4.9,
        "is_banned": False,
        "member_since": "2026-08-11T20:00:00",
    }

    # Test sync
    filepath = ExcelService.sync_user_to_excel(test_user)
    assert os.path.exists(filepath)

    # Inspect Excel file directly with openpyxl
    wb = openpyxl.load_workbook(filepath)
    ws = wb.active
    found = False
    for row in range(2, ws.max_row + 1):
        if str(ws.cell(row=row, column=1).value) == "test_999888":
            found = True
            assert ws.cell(row=row, column=2).value == "Abebe Bikila"
            assert ws.cell(row=row, column=6).value == "+251911223344"
            assert ws.cell(row=row, column=8).value == "Yes"
            break
    assert found is True

    # Test read_all_excel_profiles
    profiles = ExcelService.read_all_excel_profiles()
    assert any(p["telegram_id"] == "test_999888" for p in profiles)

def test_user_service_auto_syncs_excel():
    user_record = UserService.create_or_update_user("test_777666", {
        "first_name": "Haile",
        "last_name": "Gebrselassie",
        "username": "haile_legend",
        "phone_number": "+251911556677",
        "full_name": "Haile Gebrselassie",
    })
    assert user_record["telegram_id"] == "test_777666"

    # Verify Excel has been updated
    profiles = ExcelService.read_all_excel_profiles()
    match = next((p for p in profiles if p["telegram_id"] == "test_777666"), None)
    assert match is not None
    assert match["full_name"] == "Haile Gebrselassie"

def test_admin_search_and_history_endpoints():
    # Register an admin user
    UserService.create_or_update_user("admin_999", {
        "first_name": "Admin",
        "last_name": "User",
        "role": "admin",
    })
    headers = {"Authorization": "Bearer admin_token_999"}

    with patch("app.auth.verify_firebase_id_token", return_value={"uid": "admin_999", "email": "admin@example.com"}):
        # Search query
        res = client.get("/api/v1/admin/users/search?query=Haile", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert any(u["telegram_id"] == "test_777666" for u in data["users"])

        # User History lookup
        history_res = client.get("/api/v1/admin/users/test_777666/history", headers=headers)
        assert history_res.status_code == 200
        hdata = history_res.json()
        assert hdata["success"] is True
        assert hdata["user"]["telegram_id"] == "test_777666"
        assert hdata["excel_synced"] is True

def test_admin_excel_download_endpoint():
    UserService.create_or_update_user("admin_999", {
        "first_name": "Admin",
        "last_name": "User",
        "role": "admin",
    })
    headers = {"Authorization": "Bearer admin_token_999"}
    with patch("app.auth.verify_firebase_id_token", return_value={"uid": "admin_999", "email": "admin@example.com"}):
        res = client.get("/api/v1/admin/users/excel/download", headers=headers)
        assert res.status_code == 200
        assert res.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

