import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

EXCEL_FILE_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "user_profiles.xlsx")

HEADERS = [
    "Telegram ID",
    "Full Name",
    "First Name",
    "Last Name",
    "Username",
    "Phone Number",
    "Role",
    "FAYDA ID Number",
    "FAYDA Verified",
    "Rides Completed",
    "Rating",
    "Banned",
    "Member Since",
    "Last Updated"
]

class ExcelService:
    @staticmethod
    def get_file_path() -> str:
        return os.path.abspath(EXCEL_FILE_PATH)

    @staticmethod
    def _init_workbook():
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "User Profiles"

        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="003637", end_color="003637", fill_type="solid")
        thin_border = Border(
            left=Side(style="thin"), right=Side(style="thin"),
            top=Side(style="thin"), bottom=Side(style="thin")
        )

        for col_idx, header in enumerate(HEADERS, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border
            ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 20

        wb.save(EXCEL_FILE_PATH)
        return wb

    @staticmethod
    def sync_user_to_excel(user_data: dict) -> str:
        """
        Automatically save / update a user's profile details in user_profiles.xlsx
        """
        try:
            filepath = ExcelService.get_file_path()
            if not os.path.exists(filepath):
                wb = ExcelService._init_workbook()
            else:
                try:
                    wb = openpyxl.load_workbook(filepath)
                except Exception:
                    wb = ExcelService._init_workbook()

            ws = wb["User Profiles"] if "User Profiles" in wb.sheetnames else wb.active

            thin_border = Border(
                left=Side(style="thin"), right=Side(style="thin"),
                top=Side(style="thin"), bottom=Side(style="thin")
            )

            telegram_id = str(user_data.get("telegram_id", ""))
            if not telegram_id:
                return filepath

            target_row = None
            # Find existing row for user by Telegram ID (Column 1)
            for row in range(2, ws.max_row + 1):
                cell_val = str(ws.cell(row=row, column=1).value or "")
                if cell_val == telegram_id:
                    target_row = row
                    break

            if target_row is None:
                target_row = ws.max_row + 1

            row_data = [
                telegram_id,
                user_data.get("full_name") or f"{user_data.get('first_name', '')} {user_data.get('last_name', '')}".strip(),
                user_data.get("first_name", ""),
                user_data.get("last_name", ""),
                user_data.get("username", ""),
                user_data.get("phone_number", ""),
                user_data.get("role", "user"),
                user_data.get("fayda_id_formatted") or user_data.get("fayda_id_number", ""),
                "Yes" if user_data.get("fayda_verified") else "No",
                user_data.get("rides_completed", 0),
                user_data.get("rating", 0),
                "Yes" if user_data.get("is_banned") else "No",
                user_data.get("created_at") or user_data.get("member_since", ""),
                datetime.now().isoformat()
            ]

            for col_idx, val in enumerate(row_data, 1):
                cell = ws.cell(row=target_row, column=col_idx, value=val)
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="left")

            wb.save(filepath)
            logger.info(f"Synced user profile {telegram_id} to Excel at {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to sync user profile to Excel: {e}")
            return ""

    @staticmethod
    def read_all_excel_profiles() -> list:
        """
        Read user profiles directly from user_profiles.xlsx
        """
        filepath = ExcelService.get_file_path()
        if not os.path.exists(filepath):
            return []

        try:
            wb = openpyxl.load_workbook(filepath, data_only=True)
            ws = wb["User Profiles"] if "User Profiles" in wb.sheetnames else wb.active
            profiles = []
            for row in range(2, ws.max_row + 1):
                telegram_id = str(ws.cell(row=row, column=1).value or "")
                if not telegram_id:
                    continue
                profiles.append({
                    "telegram_id": telegram_id,
                    "full_name": ws.cell(row=row, column=2).value or "",
                    "first_name": ws.cell(row=row, column=3).value or "",
                    "last_name": ws.cell(row=row, column=4).value or "",
                    "username": ws.cell(row=row, column=5).value or "",
                    "phone_number": ws.cell(row=row, column=6).value or "",
                    "role": ws.cell(row=row, column=7).value or "user",
                    "fayda_id_number": ws.cell(row=row, column=8).value or "",
                    "fayda_verified": ws.cell(row=row, column=9).value == "Yes",
                    "rides_completed": ws.cell(row=row, column=10).value or 0,
                    "rating": ws.cell(row=row, column=11).value or 0,
                    "is_banned": ws.cell(row=row, column=12).value == "Yes",
                    "member_since": ws.cell(row=row, column=13).value or "",
                    "last_updated": ws.cell(row=row, column=14).value or "",
                })
            return profiles
        except Exception as e:
            logger.error(f"Failed to read Excel profiles: {e}")
            return []
