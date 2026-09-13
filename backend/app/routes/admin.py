import os
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from datetime import datetime
from fastapi import APIRouter, HTTPException, status, Depends, Body
from fastapi.responses import StreamingResponse, FileResponse
from app.auth import require_admin, require_superadmin
from app.firebase_db import get_db, add_admin_audit_log
from app.services.user_service import UserService
from app.services.booking_service import BookingService
from app.models import AdminNotificationCreate
from pydantic import BaseModel
from typing import Optional, Union
from app.config import settings
import aiohttp
import asyncio
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin"])


async def send_telegram_push(telegram_id: str, title: str, message: str):
    if not settings.TELEGRAM_BOT_TOKEN or not telegram_id:
        return
    try:
        url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
        text = f"📢 *{title}*\n\n{message}"
        async with aiohttp.ClientSession() as session:
            await session.post(url, json={"chat_id": telegram_id, "text": text, "parse_mode": "Markdown"}, timeout=aiohttp.ClientTimeout(total=5))
    except Exception as e:
        logger.warning(f"Telegram notification push warning for {telegram_id}: {e}")


@router.get("/config/pricing")
async def get_pricing(admin_id: str = Depends(require_admin)):
    """Get configurable pricing values for admins."""
    try:
        pricing = get_db().child("config").child("pricing").get().val() or {}
        return {"success": True, "pricing": pricing}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.put("/config/pricing")
async def update_pricing(pricing: dict = Body(...), admin_id: str = Depends(require_admin)):
    """Update pricing settings used by the app."""
    try:
        get_db().child("config").child("pricing").set(pricing)
        return {"success": True, "message": "Pricing updated", "pricing": pricing}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/payment_methods")
async def get_payment_methods(admin_id: str = Depends(require_admin)):
    """Return the enabled payment methods for the app."""
    try:
        methods = get_db().child("payment_methods").get().val() or []
        if isinstance(methods, dict):
            return {"success": True, "payment_methods": list(methods.values())}
        return {"success": True, "payment_methods": methods}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.put("/payment_methods")
async def update_payment_methods(methods: list = Body(...), admin_id: str = Depends(require_admin)):
    """Replace the available payment methods."""
    try:
        get_db().child("payment_methods").set(methods)
        return {"success": True, "message": "Payment methods updated", "payment_methods": methods}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/reports/activity")
async def export_activity_report(admin_id: str = Depends(require_admin)):
    """Export user activity and trip history to an .xlsx file"""
    try:
        wb = openpyxl.Workbook()

        # --- Sheet 1: User Activity Logs ---
        ws_activity = wb.active
        ws_activity.title = "Activity Logs"

        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="003637", end_color="003637", fill_type="solid")
        thin_border = Border(
            left=Side(style="thin"), right=Side(style="thin"),
            top=Side(style="thin"), bottom=Side(style="thin"),
        )

        activity_headers = ["Timestamp", "User Telegram ID", "Action", "Details"]
        for col, header in enumerate(activity_headers, 1):
            cell = ws_activity.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border

        logs = get_db().child("activity_logs").get().val()
        if logs:
            sorted_logs = sorted(logs.values(), key=lambda x: x.get("timestamp", ""), reverse=True)
            for row_idx, log in enumerate(sorted_logs, 2):
                ws_activity.cell(row=row_idx, column=1, value=log.get("timestamp", "")).border = thin_border
                ws_activity.cell(row=row_idx, column=2, value=log.get("user_telegram_id", "")).border = thin_border
                ws_activity.cell(row=row_idx, column=3, value=log.get("action", "")).border = thin_border
                ws_activity.cell(row=row_idx, column=4, value=log.get("details", "")).border = thin_border

        for col in range(1, 5):
            ws_activity.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 30

        # --- Sheet 2: Trip Booking History ---
        ws_bookings = wb.create_sheet(title="Trip Bookings")

        booking_headers = [
            "Booking ID", "User Telegram ID", "Trip ID", "Origin", "Destination",
            "Departure Date", "Departure Time", "Seats Booked", "Total Amount",
            "Payment Method", "Payment Status", "Booking Status", "Booked At"
        ]
        for col, header in enumerate(booking_headers, 1):
            cell = ws_bookings.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border

        bookings = get_db().child("bookings").get().val()
        trips_data = get_db().child("trips").get().val() or {}

        if bookings:
            sorted_bookings = sorted(bookings.values(), key=lambda x: x.get("created_at", ""), reverse=True)
            for row_idx, booking in enumerate(sorted_bookings, 2):
                trip = trips_data.get(booking.get("trip_id", ""), {})
                row_data = [
                    booking.get("booking_id", ""),
                    booking.get("user_telegram_id", ""),
                    booking.get("trip_id", ""),
                    trip.get("origin", ""),
                    trip.get("destination", ""),
                    trip.get("departure_date", ""),
                    trip.get("departure_time", ""),
                    booking.get("seats_booked", 0),
                    booking.get("total_amount", 0),
                    booking.get("payment_method", ""),
                    booking.get("payment_status", ""),
                    booking.get("booking_status", ""),
                    booking.get("created_at", ""),
                ]
                for col_idx, value in enumerate(row_data, 1):
                    ws_bookings.cell(row=row_idx, column=col_idx, value=value).border = thin_border

        for col in range(1, len(booking_headers) + 1):
            ws_bookings.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 20

        # --- Sheet 3: All Users ---
        ws_users = wb.create_sheet(title="Users")

        user_headers = [
            "Telegram ID", "First Name", "Last Name", "Username", "Phone",
            "Role", "FAYDA ID Number", "FAYDA Verified", "Rides Completed", "Rating", "Banned",
            "Member Since"
        ]
        for col, header in enumerate(user_headers, 1):
            cell = ws_users.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border

        users = UserService.get_all_users()
        for row_idx, user in enumerate(users, 2):
            user_row = [
                user.get("telegram_id", ""),
                user.get("first_name", ""),
                user.get("last_name", ""),
                user.get("username", ""),
                user.get("phone_number", ""),
                user.get("role", "user"),
                user.get("fayda_id_formatted") or user.get("fayda_id_number", ""),
                str(user.get("fayda_verified", False)),
                user.get("rides_completed", 0),
                user.get("rating", 0),
                str(user.get("is_banned", False)),
                user.get("created_at", ""),
            ]
            for col_idx, value in enumerate(user_row, 1):
                ws_users.cell(row=row_idx, column=col_idx, value=value).border = thin_border

        for col in range(1, len(user_headers) + 1):
            ws_users.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 20

        # Save to buffer
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        filename = f"minadayo_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/pending_admins")
async def list_pending_admins(admin_id: str = Depends(require_admin)):
    """List users who have requested admin access"""
    try:
        users = UserService.get_all_users()
        pending = [u for u in users if u.get("role") == "admin_pending"]
        return {"success": True, "pending": pending, "count": len(pending)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/pending_fayda")
async def list_pending_fayda(admin_id: str = Depends(require_admin)):
    """List users who have submitted FAYDA ID but not yet verified"""
    try:
        users = UserService.get_all_users()
        pending = [u for u in users if u.get("fayda_id_url") and not u.get("fayda_verified", False)]
        return {"success": True, "pending": pending, "count": len(pending)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/bookings")
async def list_all_bookings(admin_id: str = Depends(require_admin)):
    """List all bookings across all trips for admin review"""
    try:
        bookings = get_db().child("bookings").get().val() or {}
        trips_data = get_db().child("trips").get().val() or {}
        result = []
        for b in bookings.values():
            trip = trips_data.get(b.get("trip_id", ""), {})
            enriched = dict(b)
            enriched["origin"] = trip.get("origin", "")
            enriched["destination"] = trip.get("destination", "")
            enriched["departure_date"] = trip.get("departure_date", "")
            enriched["departure_time"] = trip.get("departure_time", "")
            result.append(enriched)
        result.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return {"success": True, "bookings": result, "count": len(result)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/dashboard")
async def admin_dashboard(admin_id: str = Depends(require_admin)):
    """Get admin dashboard summary stats"""
    try:
        from app.services.trip_service import expire_past_trips
        expire_past_trips()

        users = UserService.get_all_users()
        trips = get_db().child("trips").get().val() or {}
        bookings = get_db().child("bookings").get().val() or {}

        active_trips = [t for t in trips.values() if t.get("status") == "active"]
        expired_trips = [t for t in trips.values() if t.get("status") == "expired"]
        cancelled_trips = [t for t in trips.values() if t.get("status") == "cancelled"]
        total_revenue = sum(b.get("total_amount", 0) for b in bookings.values() if b.get("payment_status") == "confirmed")
        banned_count = sum(1 for u in users if u.get("is_banned"))
        pending_admins = sum(1 for u in users if u.get("role") == "admin_pending")
        pending_fayda = sum(1 for u in users if u.get("fayda_id_url") and not u.get("fayda_verified", False))

        return {
            "success": True,
            "stats": {
                "total_users": len(users),
                "total_trips": len(trips),
                "active_trips": len(active_trips),
                "expired_trips": len(expired_trips),
                "cancelled_trips": len(cancelled_trips),
                "total_bookings": len(bookings),
                "total_revenue": total_revenue,
                "banned_users": banned_count,
                "pending_admins": pending_admins,
                "pending_fayda": pending_fayda,
            }
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/trips")
async def list_all_trips(admin_id: str = Depends(require_admin)):
    """List all trips for admin management"""
    try:
        from app.services.trip_service import expire_past_trips
        expire_past_trips()
        trips = get_db().child("trips").get().val() or {}
        result = list(trips.values())
        result.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return {"success": True, "trips": result, "count": len(result)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/trips/{trip_id}/cancel")
async def admin_cancel_trip(trip_id: str, admin_id: str = Depends(require_admin)):
    """Admin cancels a trip and logs the action"""
    try:
        from app.services.trip_service import TripService
        trip = get_db().child("trips").child(trip_id).get().val()
        if not trip:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
        success = TripService.cancel_trip(trip_id, admin_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
        UserService.log_activity(admin_id, "trip_cancelled", f"Cancelled trip {trip_id}: {trip.get('origin', '')} → {trip.get('destination', '')}")
        return {"success": True, "message": "Trip cancelled"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.delete("/trips/{trip_id}")
@router.post("/trips/{trip_id}/delete")
async def admin_delete_trip(trip_id: str, admin_id: str = Depends(require_admin)):
    """Admin deletes a trip permanently from the system and cleans up bookings"""
    try:
        from app.services.trip_service import TripService
        trip = get_db().child("trips").child(trip_id).get().val()
        if not trip:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
        success = TripService.delete_trip(trip_id, admin_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
        UserService.log_activity(admin_id, "trip_deleted", f"Deleted trip {trip_id}: {trip.get('origin', '')} → {trip.get('destination', '')}")
        return {"success": True, "message": "Trip deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


class AdminRemovePassengerRequest(BaseModel):
    seat_number: Optional[Union[str, int]] = None
    user_telegram_id: Optional[str] = None
    user_id: Optional[str] = None
    booking_id: Optional[str] = None
    reason: Optional[str] = None


@router.post("/trips/{trip_id}/remove-passenger")
@router.post("/trips/{trip_id}/remove_passenger")
async def admin_remove_passenger(
    trip_id: str,
    payload: AdminRemovePassengerRequest = Body(default_factory=AdminRemovePassengerRequest),
    admin_id: str = Depends(require_admin)
):
    """
    Admin removes a passenger/seat from a trip.
    Cancels the user's booking for this specific trip only, frees the seat,
    and notifies the passenger with route, departure time, seat number, and reason.
    """
    try:
        user_target = payload.user_telegram_id or payload.user_id
        result = BookingService.remove_passenger_from_trip(
            trip_id=trip_id,
            seat_number=payload.seat_number,
            user_id=user_target,
            booking_id=payload.booking_id,
            reason=payload.reason,
            admin_id=admin_id
        )
        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get("error", "Failed to remove passenger from trip")
            )
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/users/{telegram_id}/activity")
async def get_user_activity(telegram_id: str, admin_id: str = Depends(require_admin)):
    """Get activity logs for a specific user"""
    try:
        logs = get_db().child("activity_logs").get().val() or {}
        user_logs = [l for l in logs.values() if l.get("user_telegram_id") == telegram_id]
        user_logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return {"success": True, "logs": user_logs, "count": len(user_logs)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/activity")
async def list_all_activity(admin_id: str = Depends(require_admin)):
    """Get all activity logs"""
    try:
        logs = get_db().child("activity_logs").get().val() or {}
        all_logs = list(logs.values())
        all_logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return {"success": True, "logs": all_logs, "count": len(all_logs)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/users/{telegram_id}/export")
async def export_user_data(telegram_id: str, admin_id: str = Depends(require_admin)):
    """Export a single user's data + activity logs as XLSX"""
    try:
        user = UserService.get_user_profile(telegram_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        wb = openpyxl.Workbook()
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="003637", end_color="003637", fill_type="solid")
        thin_border = Border(
            left=Side(style="thin"), right=Side(style="thin"),
            top=Side(style="thin"), bottom=Side(style="thin"),
        )

        # Sheet 1: User Profile
        ws_profile = wb.active
        ws_profile.title = "Profile"
        profile_fields = [
            "Telegram ID", "First Name", "Last Name", "Username", "Phone",
            "Full Name", "Role", "Rides Completed", "Rating",
            "FAYDA Verified", "Banned", "Member Since"
        ]
        profile_values = [
            user.get("telegram_id", ""), user.get("first_name", ""),
            user.get("last_name", ""), user.get("username", ""),
            user.get("phone_number", ""), user.get("full_name", ""),
            user.get("role", "user"), user.get("rides_completed", 0),
            user.get("rating", 0), str(user.get("fayda_verified", False)),
            str(user.get("is_banned", False)), user.get("created_at", ""),
        ]
        for col, h in enumerate(profile_fields, 1):
            cell = ws_profile.cell(row=1, column=col, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = thin_border
        for col, v in enumerate(profile_values, 1):
            cell = ws_profile.cell(row=2, column=col, value=v)
            cell.border = thin_border
        for col in range(1, len(profile_fields) + 1):
            ws_profile.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 20

        # Sheet 2: Bookings
        ws_bookings = wb.create_sheet(title="Bookings")
        booking_headers = ["Booking ID", "Trip ID", "Origin", "Destination", "Date", "Time", "Seats", "Amount", "Payment", "Status", "Booked At"]
        for col, h in enumerate(booking_headers, 1):
            cell = ws_bookings.cell(row=1, column=col, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = thin_border

        bookings = BookingService.get_user_bookings(telegram_id)
        trips_data = get_db().child("trips").get().val() or {}
        for row_idx, b in enumerate(bookings, 2):
            trip = trips_data.get(b.get("trip_id", ""), {})
            row = [
                b.get("booking_id", ""), b.get("trip_id", ""),
                trip.get("origin", ""), trip.get("destination", ""),
                trip.get("departure_date", ""), trip.get("departure_time", ""),
                b.get("seats_booked", 0), b.get("total_amount", 0),
                b.get("payment_method", ""), b.get("payment_status", ""),
                b.get("created_at", ""),
            ]
            for col_idx, v in enumerate(row, 1):
                ws_bookings.cell(row=row_idx, column=col_idx, value=v).border = thin_border
        for col in range(1, len(booking_headers) + 1):
            ws_bookings.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 20

        # Sheet 3: Activity Logs
        ws_activity = wb.create_sheet(title="Activity")
        activity_headers = ["Timestamp", "Action", "Details"]
        for col, h in enumerate(activity_headers, 1):
            cell = ws_activity.cell(row=1, column=col, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = thin_border

        logs = get_db().child("activity_logs").get().val() or {}
        user_logs = [l for l in logs.values() if l.get("user_telegram_id") == telegram_id]
        user_logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        for row_idx, log in enumerate(user_logs, 2):
            ws_activity.cell(row=row_idx, column=1, value=log.get("timestamp", "")).border = thin_border
            ws_activity.cell(row=row_idx, column=2, value=log.get("action", "")).border = thin_border
            ws_activity.cell(row=row_idx, column=3, value=log.get("details", "")).border = thin_border
        for col in range(1, 4):
            ws_activity.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 40

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        filename = f"user_{telegram_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/users/search")
async def search_users(query: str = "", admin_id: str = Depends(require_admin)):
    """Search users by name, username, phone number, or Telegram ID"""
    try:
        all_users = UserService.get_all_users()
        q = (query or "").strip().lower()
        if not q:
            return {"success": True, "users": all_users, "count": len(all_users)}

        matched = []
        for u in all_users:
            tid = str(u.get("telegram_id", "")).lower()
            fname = str(u.get("first_name", "")).lower()
            lname = str(u.get("last_name", "")).lower()
            fullname = str(u.get("full_name", "")).lower()
            uname = str(u.get("username", "")).lower()
            phone = str(u.get("phone_number", "")).lower()

            if (q in tid or q in fname or q in lname or q in fullname or q in uname or q in phone):
                matched.append(u)

        return {"success": True, "users": matched, "count": len(matched)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/users/{telegram_id}/history")
async def get_user_full_history(telegram_id: str, admin_id: str = Depends(require_admin)):
    """Pull complete details, FAYDA status, Excel status, ride history, and logs for a user"""
    try:
        user = UserService.get_user_profile(telegram_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        # Get all bookings & enrich with trip info
        user_bookings = BookingService.get_user_bookings(telegram_id)
        trips_data = get_db().child("trips").get().val() or {}
        enriched_bookings = []
        total_spent = 0

        for b in user_bookings:
            t = trips_data.get(b.get("trip_id", ""), {})
            item = dict(b)
            item["origin"] = t.get("origin", "")
            item["destination"] = t.get("destination", "")
            item["departure_date"] = t.get("departure_date", "")
            item["departure_time"] = t.get("departure_time", "")
            if b.get("payment_status") == "confirmed":
                total_spent += float(b.get("total_amount", 0) or 0)
            enriched_bookings.append(item)

        # Get activity logs
        logs = get_db().child("activity_logs").get().val() or {}
        user_logs = [l for l in logs.values() if l.get("user_telegram_id") == telegram_id]
        user_logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

        from app.services.excel_service import ExcelService
        excel_path = ExcelService.get_file_path()
        excel_synced = os.path.exists(excel_path)

        return {
            "success": True,
            "user": user,
            "excel_synced": excel_synced,
            "excel_filename": "user_profiles.xlsx",
            "total_spent": total_spent,
            "bookings_count": len(enriched_bookings),
            "bookings": enriched_bookings,
            "activity_logs": user_logs,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/users/excel/download")
async def download_auto_excel_file(admin_id: str = Depends(require_admin)):
    """Download the automatically maintained user_profiles.xlsx file"""
    try:
        from app.services.excel_service import ExcelService
        filepath = ExcelService.get_file_path()
        if not os.path.exists(filepath):
            # Ensure file is initialized if empty
            all_users = UserService.get_all_users()
            for u in all_users:
                ExcelService.sync_user_to_excel(u)

        return FileResponse(
            path=filepath,
            filename="user_profiles.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/notifications")
async def send_admin_notification(
    notif_req: AdminNotificationCreate,
    admin_id: str = Depends(require_admin)
):
    """
    Admin sends targeted or broadcast notification.
    target: 'all' | 'user' | 'segment'
    Writes to notifications/{uid}/{notification_id} and appends to admin_audit_log.
    Best-effort telegram message if recipient has a linked telegram_id.
    """
    try:
        all_users = UserService.get_all_users()
        recipients = []

        if notif_req.target == "user":
            if not notif_req.user_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id is required when target is 'user'")
            recipients = [u for u in all_users if u.get("uid") == notif_req.user_id or u.get("telegram_id") == notif_req.user_id or str(u.get("user_id")) == notif_req.user_id]
            if not recipients:
                recipients = [{"uid": notif_req.user_id, "telegram_id": notif_req.user_id if str(notif_req.user_id).isdigit() else ""}]
        elif notif_req.target == "segment":
            segment = notif_req.segment or {}
            for u in all_users:
                match = True
                if "fayda_verified" in segment and u.get("fayda_verified") != segment["fayda_verified"]:
                    match = False
                if "has_telegram" in segment:
                    has_tg = bool(u.get("telegram_id"))
                    if has_tg != segment["has_telegram"]:
                        match = False
                if match:
                    recipients.append(u)
        else:  # "all"
            recipients = all_users

        count = 0
        for r in recipients:
            uid = r.get("uid") or r.get("telegram_id") or r.get("user_id")
            if not uid:
                continue
            UserService.add_notification(str(uid), {
                "type": "admin_broadcast",
                "title": notif_req.title,
                "message": notif_req.message,
                "sender": admin_id,
                "created_at": datetime.now().isoformat()
            })
            tg_id = r.get("telegram_id")
            if tg_id:
                asyncio.create_task(send_telegram_push(str(tg_id), notif_req.title, notif_req.message))
            count += 1

        add_admin_audit_log(
            admin_id,
            "send_notification",
            notif_req.user_id or notif_req.target,
            f"Sent notification '{notif_req.title}' to {count} recipient(s) (target: {notif_req.target})"
        )

        return {
            "success": True,
            "message": f"Notification dispatched to {count} recipient(s).",
            "recipients_count": count
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


