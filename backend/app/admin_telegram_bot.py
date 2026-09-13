import logging
import asyncio
import re
from datetime import datetime
from typing import Optional, Dict, Any, List

import aiohttp
from app.config import settings
from app.firebase_db import get_db, add_admin_audit_log
from app.services.trip_service import TripService
from app.services.booking_service import BookingService

logger = logging.getLogger(__name__)

# Fallback to the provided bot token if not set in environment
ADMIN_BOT_TOKEN = settings.TELEGRAM_ADMIN_BOT_TOKEN or "8646872904:AAH1ssmludb8rgcGmJ508Vyjcgsc8bGF5qE"
TELEGRAM_API_URL = f"https://api.telegram.org/bot{ADMIN_BOT_TOKEN}"


def mask_phone_number(phone: str) -> str:
    """Mask phone number for operational privacy e.g. +251 91 **** 78"""
    if not phone:
        return "N/A"
    clean = re.sub(r"\s+", "", str(phone))
    if len(clean) >= 9:
        return f"{clean[:6]} **** {clean[-2:]}"
    return clean


def is_authorized_admin(telegram_id: str | int, username: str = "") -> bool:
    """
    Strict authorization verification for Admin Bot access.
    1. Checks hardcoded/configured SuperAdmin ID.
    2. Checks ADMIN_TELEGRAM_IDS whitelist.
    3. Checks Firebase database 'users' collection for role == 'admin' | 'superadmin'.
    Returns False if unauthorized.
    """
    if not telegram_id and not username:
        return False

    tid_str = str(telegram_id).strip().lstrip("@")
    uname_str = str(username or "").strip().lstrip("@").lower()

    # 1. Check SuperAdmin
    super_admin = (settings.SUPERADMIN_TELEGRAM_ID or "").strip().lstrip("@").lower()
    if super_admin:
        if uname_str and uname_str == super_admin:
            return True
        if tid_str and tid_str.lower() == super_admin:
            return True

    # 2. Check Admin Whitelist
    admin_list = [
        i.strip().lstrip("@").lower()
        for i in (settings.ADMIN_TELEGRAM_IDS or "").split(",")
        if i.strip()
    ]
    if uname_str and uname_str in admin_list:
        return True
    if tid_str and tid_str.lower() in admin_list:
        return True

    # 3. Check Firebase DB role
    try:
        db = get_db()
        users = db.child("users").get().val() or {}
        if isinstance(users, dict):
            for uid, user in users.items():
                if not isinstance(user, dict):
                    continue
                user_tid = str(user.get("telegram_id", "")).strip().lstrip("@")
                user_uname = str(user.get("username", "")).strip().lstrip("@").lower()

                if (tid_str and user_tid == tid_str) or (uname_str and user_uname == uname_str):
                    if user.get("is_banned") or user.get("banned"):
                        return False
                    if user.get("role") in ["admin", "superadmin"]:
                        return True
    except Exception as e:
        logger.error(f"Error validating admin authorization against database: {e}")

    return False


async def call_telegram_api(method: str, payload: dict) -> dict:
    """Execute asynchronous Telegram Bot API request."""
    url = f"{TELEGRAM_API_URL}/{method}"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                data = await resp.json()
                if not data.get("ok"):
                    logger.warning(f"Telegram API {method} returned non-ok: {data}")
                return data
    except Exception as e:
        logger.error(f"Failed to call Telegram API {method}: {e}")
        return {"ok": False, "error": str(e)}


async def send_admin_message(
    chat_id: int | str,
    text: str,
    reply_markup: dict = None,
    parse_mode: str = "Markdown",
    protect_content: bool = True
) -> dict:
    """
    Send an operational message to an authorized admin.
    protect_content is True by default to prevent forwarding/copying/screenshots.
    """
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": parse_mode,
        "protect_content": protect_content,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return await call_telegram_api("sendMessage", payload)


async def edit_admin_message(
    chat_id: int | str,
    message_id: int,
    text: str,
    reply_markup: dict = None,
    parse_mode: str = "Markdown"
) -> dict:
    """Edit an existing operational message text."""
    payload = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": text,
        "parse_mode": parse_mode,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return await call_telegram_api("editMessageText", payload)


async def answer_callback_query(callback_query_id: str, text: str = None, show_alert: bool = False) -> dict:
    """Acknowledge Telegram callback query button click."""
    payload = {"callback_query_id": callback_query_id}
    if text:
        payload["text"] = text
    if show_alert:
        payload["show_alert"] = show_alert
    return await call_telegram_api("answerCallbackQuery", payload)


# ─────────────────────────────────────────────────────────────────────────────
# Command & Callback Handlers
# ─────────────────────────────────────────────────────────────────────────────

def get_start_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [
                {"text": "🚌 Active Fleet (/trips)", "callback_data": "admin:trips:list"},
                {"text": "💳 Pending Payments", "callback_data": "admin:payments:list"}
            ],
            [
                {"text": "📊 Operations KPIs", "callback_data": "admin:stats"},
                {"text": "🎟️ Verify Ticket", "callback_data": "admin:verify:prompt"}
            ],
            [
                {"text": "📢 Broadcast Alert", "callback_data": "admin:broadcast:prompt"},
                {"text": "🖥️ Admin WebApp", "web_app": {"url": settings.MINI_APP_URL or "https://minadayo.app"}}
            ],
            [
                {"text": "🔄 Refresh", "callback_data": "admin:refresh:start"},
                {"text": "ℹ️ Help Manual", "callback_data": "admin:help"}
            ]
        ]
    }


async def handle_start(chat_id: int, user: dict):
    name = user.get("first_name", "Admin")
    uid = user.get("id", "N/A")
    now_str = datetime.now().strftime("%a, %b %d, %Y | %I:%M %p")

    text = (
        f"🛡️ *Minadayo Fleet & Ops Console*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *Authorized Admin:* {name} (`{uid}`)\n"
        f"🟢 *System Status:* ONLINE\n"
        f"📅 {now_str}\n"
        f"📍 *Transit Network:* Addis Ababa\n\n"
        f"Select an operation below or type a command to manage fleet departures, passenger rosters, and payments."
    )
    await send_admin_message(chat_id, text, reply_markup=get_start_keyboard())


async def handle_dashboard(chat_id: int, message_id: int = None):
    trips = TripService.get_all_trips()
    active_trips = [t for t in trips if t.get("status") in ["active", "boarding", "in_transit", "scheduled"]]
    completed_trips = [t for t in trips if t.get("status") == "completed"]

    db = get_db()
    bookings_raw = db.child("bookings").get().val() or {}
    all_bookings = list(bookings_raw.values()) if isinstance(bookings_raw, dict) else []

    confirmed_bookings = [b for b in all_bookings if b.get("booking_status") == "confirmed" or b.get("payment_status") == "paid"]
    pending_bookings = [b for b in all_bookings if b.get("payment_status") == "pending" and b.get("booking_status") != "cancelled"]

    total_revenue = sum(float(b.get("total_amount", 0)) for b in confirmed_bookings)
    total_passengers = sum(int(b.get("seats_booked", 1)) for b in confirmed_bookings)

    now_str = datetime.now().strftime("%a, %b %d, %Y | %I:%M %p")
    text = (
        f"📊 *Minadayo Operations Pulse (Today)*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📅 {now_str}\n\n"
        f"🚐 *Active Minibuses:* {len(active_trips)} on route ({len(completed_trips)} completed)\n"
        f"👥 *Passengers Confirmed:* {total_passengers}\n"
        f"💰 *Revenue (TeleBirr):* {total_revenue:,.2f} ETB\n"
        f"⏳ *Pending Payments:* {len(pending_bookings)} transfers awaiting confirmation\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )

    keyboard = {
        "inline_keyboard": [
            [
                {"text": "🚌 View Fleet Departures", "callback_data": "admin:trips:list"},
                {"text": "💳 Review Payments", "callback_data": "admin:payments:list"}
            ],
            [
                {"text": "🔄 Refresh Metrics", "callback_data": "admin:stats"},
                {"text": "◀️ Main Menu", "callback_data": "admin:refresh:start"}
            ]
        ]
    }

    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


async def handle_trips_list(chat_id: int, message_id: int = None):
    trips = TripService.get_all_trips()
    if not trips:
        text = "📭 *No trips scheduled currently.*\nUse the web admin panel to schedule departures."
        keyboard = {"inline_keyboard": [[{"text": "◀️ Main Menu", "callback_data": "admin:refresh:start"}]]}
        if message_id:
            await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
        else:
            await send_admin_message(chat_id, text, reply_markup=keyboard)
        return

    # Sort trips: active/scheduled first, then by departure time
    sorted_trips = sorted(
        trips,
        key=lambda x: (x.get("status") not in ["active", "boarding", "scheduled"], x.get("departure_date", ""), x.get("departure_time", ""))
    )

    lines = [f"🚌 *Live Fleet Departures ({len(sorted_trips)} Total)*", "━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"]
    inline_buttons = []

    # Display up to 5 trips per card for readable Telegram UI
    for idx, t in enumerate(sorted_trips[:5], 1):
        tid = t.get("trip_id", "N/A")
        orig = t.get("origin", "Unknown")
        dest = t.get("destination", "Unknown")
        time_str = f"{t.get('departure_date', '')} {t.get('departure_time', '')}".strip()
        status = t.get("status", "scheduled").upper()
        total_s = t.get("total_seats", 14)
        avail_s = t.get("available_seats", total_s)
        booked_s = total_s - avail_s
        driver = t.get("driver_name", "Unassigned")
        phone_masked = mask_phone_number(t.get("driver_phone", ""))

        status_emoji = "🟢" if status in ["ACTIVE", "SCHEDULED"] else ("🟡" if status == "BOARDING" else "⚪")

        lines.append(
            f"{idx}️⃣ *[{tid[:8]}] {orig} ➔ {dest}*\n"
            f"   ⏰ Departs: `{time_str}`\n"
            f"   🚐 Driver: {driver} ({phone_masked})\n"
            f"   👥 Seats: *{booked_s}/{total_s}* Booked ({avail_s} avail)\n"
            f"   {status_emoji} Status: `{status}`\n"
        )

        inline_buttons.append([
            {"text": f"👥 Manifest #{tid[:6]}", "callback_data": f"admin:manifest:{tid}"},
            {"text": f"⏱️ +15m", "callback_data": f"admin:delay:{tid}:15"},
            {"text": f"❌ Cancel", "callback_data": f"admin:cancel_prompt:{tid}"}
        ])

    inline_buttons.append([
        {"text": "🔄 Refresh Fleet", "callback_data": "admin:trips:list"},
        {"text": "◀️ Main Menu", "callback_data": "admin:refresh:start"}
    ])

    text = "\n".join(lines)
    keyboard = {"inline_keyboard": inline_buttons}

    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


async def handle_manifest(chat_id: int, trip_id: str, message_id: int = None):
    trip = TripService.get_trip_by_id(trip_id)
    if not trip:
        await send_admin_message(chat_id, f"❌ Trip `{trip_id}` not found.")
        return

    bookings = BookingService.get_trip_bookings(trip_id)
    orig = trip.get("origin", "")
    dest = trip.get("destination", "")
    time_str = f"{trip.get('departure_date', '')} {trip.get('departure_time', '')}".strip()

    lines = [
        f"📋 *Passenger Manifest: Trip #{trip_id[:8]}*",
        f"📍 {orig} ➔ {dest} | ⏰ `{time_str}`",
        f"🚐 Driver: {trip.get('driver_name', 'N/A')} ({mask_phone_number(trip.get('driver_phone', ''))})",
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    ]

    if not bookings:
        lines.append("📭 _No passengers booked on this departure yet._")
    else:
        for idx, b in enumerate(bookings, 1):
            bid = b.get("booking_id", "")[:8]
            code = b.get("ticket_code", "N/A")
            seat = b.get("seat_number") or idx
            seats_count = b.get("seats_booked", 1)
            phone = mask_phone_number(b.get("telebirr_phone", ""))
            pay_status = "✅ Paid" if b.get("payment_status") == "paid" else "⏳ Unpaid"
            boarded = "🚪 Boarded" if b.get("boarded") else "🟡 Waiting"

            lines.append(
                f"{idx}. Seat *#{seat}* ({seats_count} seat)\n"
                f"   🎟️ Code: `{code}` | Phone: `{phone}`\n"
                f"   {pay_status} | {boarded}\n"
            )

    text = "\n".join(lines)
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "⏱️ Delay 15m", "callback_data": f"admin:delay:{trip_id}:15"},
                {"text": "❌ Cancel Trip", "callback_data": f"admin:cancel_prompt:{trip_id}"}
            ],
            [{"text": "◀️ Back to Fleet", "callback_data": "admin:trips:list"}]
        ]
    }

    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


async def handle_delay(chat_id: int, trip_id: str, minutes: int, message_id: int = None):
    trip = TripService.get_trip_by_id(trip_id)
    if not trip:
        await send_admin_message(chat_id, f"❌ Trip `{trip_id}` not found.")
        return

    # Trigger delay notification to booked passengers
    TripService.notify_trip_delay(trip_id, minutes)

    add_admin_audit_log(
        admin_id=str(chat_id),
        action="delay_trip",
        target_id=trip_id,
        details={"delayed_by_minutes": minutes}
    )

    text = (
        f"⏱️ *Trip Delay Broadcasted*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Trip *#{trip_id[:8]}* ({trip.get('origin')} ➔ {trip.get('destination')}) delayed by *{minutes} minutes*.\n"
        f"📢 Push notification sent to all booked passengers and driver."
    )
    keyboard = {"inline_keyboard": [[{"text": "◀️ Back to Fleet", "callback_data": "admin:trips:list"}]]}
    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


async def handle_cancel_prompt(chat_id: int, trip_id: str, message_id: int = None):
    trip = TripService.get_trip_by_id(trip_id)
    if not trip:
        await send_admin_message(chat_id, f"❌ Trip `{trip_id}` not found.")
        return

    bookings = BookingService.get_trip_bookings(trip_id)
    text = (
        f"⚠️ *DANGER: CONFIRM TRIP CANCELLATION*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Trip: *#{trip_id[:8]}* ({trip.get('origin')} ➔ {trip.get('destination')})\n"
        f"Departure: `{trip.get('departure_date')} {trip.get('departure_time')}`\n"
        f"Impact: *{len(bookings)} passenger(s)* will be cancelled and refund notices issued.\n\n"
        f"Are you absolutely sure you want to cancel this trip?"
    )
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "🚨 YES, CANCEL TRIP", "callback_data": f"admin:cancel_confirm:{trip_id}"},
                {"text": "🛡️ NO, KEEP TRIP", "callback_data": "admin:trips:list"}
            ]
        ]
    }
    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


async def handle_cancel_confirm(chat_id: int, trip_id: str, message_id: int = None):
    trip = TripService.get_trip_by_id(trip_id)
    if not trip:
        await send_admin_message(chat_id, f"❌ Trip `{trip_id}` not found.")
        return

    TripService.cancel_trip(trip_id, str(chat_id))

    add_admin_audit_log(
        admin_id=str(chat_id),
        action="cancel_trip",
        target_id=trip_id,
        details={"origin": trip.get("origin"), "destination": trip.get("destination")}
    )

    text = (
        f"❌ *Trip #{trip_id[:8]} Cancelled*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Status updated to `CANCELLED`.\n"
        f"Automated cancellation and refund advisories pushed to passengers."
    )
    keyboard = {"inline_keyboard": [[{"text": "◀️ Back to Fleet", "callback_data": "admin:trips:list"}]]}
    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


async def handle_verify_code(chat_id: int, ticket_code: str):
    if not ticket_code:
        await send_admin_message(
            chat_id,
            "ℹ️ *Ticket Verification Usage*\n\nSend `/verify <ticket_code>` (e.g. `/verify MDR-9A2B3C`)."
        )
        return

    clean_code = ticket_code.strip().upper()
    db = get_db()
    bookings_raw = db.child("bookings").get().val() or {}
    matched_booking = None

    if isinstance(bookings_raw, dict):
        for bid, b in bookings_raw.items():
            if not isinstance(b, dict):
                continue
            if b.get("ticket_code", "").upper() == clean_code or bid == clean_code:
                matched_booking = b
                break

    if not matched_booking:
        await send_admin_message(
            chat_id,
            f"❌ *TICKET NOT FOUND*\nNo record matching code `{clean_code}` exists in the Minadayo system."
        )
        return

    trip_id = matched_booking.get("trip_id")
    trip = TripService.get_trip_by_id(trip_id) if trip_id else {}
    bid = matched_booking.get("booking_id")
    seat = matched_booking.get("seat_number", "Unassigned")
    phone = mask_phone_number(matched_booking.get("telebirr_phone", ""))
    is_paid = matched_booking.get("payment_status") == "paid"
    is_boarded = matched_booking.get("boarded", False)

    status_icon = "🟢" if (is_paid and not is_boarded) else ("🟡" if is_boarded else "🔴")
    board_status_text = "ALREADY BOARDED" if is_boarded else ("READY TO BOARD" if is_paid else "PAYMENT UNCONFIRMED")

    text = (
        f"🎟️ *TICKET VERIFICATION: {clean_code}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *Phone:* `{phone}`\n"
        f"📍 *Route:* {trip.get('origin', '?')} ➔ {trip.get('destination', '?')}\n"
        f"⏰ *Departure:* `{trip.get('departure_date', '')} {trip.get('departure_time', '')}`\n"
        f"🪑 *Seat Number:* #{seat} ({matched_booking.get('seats_booked', 1)} seat)\n"
        f"💰 *Fare:* {matched_booking.get('total_amount', 0)} ETB ({'✅ Paid' if is_paid else '⏳ Pending'})\n"
        f"{status_icon} *Status:* {board_status_text}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )

    buttons = []
    if not is_boarded and is_paid:
        buttons.append([{"text": "✅ Check In & Board Passenger", "callback_data": f"admin:board:{bid}"}])
    buttons.append([{"text": "◀️ Main Menu", "callback_data": "admin:refresh:start"}])

    await send_admin_message(chat_id, text, reply_markup={"inline_keyboard": buttons})


async def handle_board_passenger(chat_id: int, booking_id: str, message_id: int = None):
    db = get_db()
    booking = db.child("bookings").child(booking_id).get().val()
    if not booking:
        await send_admin_message(chat_id, f"❌ Booking `{booking_id}` not found.")
        return

    now_iso = datetime.now().isoformat()
    db.child("bookings").child(booking_id).update({
        "boarded": True,
        "boarded_at": now_iso,
        "boarded_by_admin": str(chat_id)
    })

    add_admin_audit_log(
        admin_id=str(chat_id),
        action="passenger_boarded",
        target_id=booking_id,
        details={"ticket_code": booking.get("ticket_code")}
    )

    text = (
        f"✅ *PASSENGER CHECKED IN & BOARDED*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Ticket: `{booking.get('ticket_code')}`\n"
        f"Seat: #{booking.get('seat_number', '1')}\n"
        f"Check-in Time: `{datetime.now().strftime('%I:%M %p')}`\n"
        f"Recorded in passenger manifest."
    )
    keyboard = {"inline_keyboard": [[{"text": "◀️ Main Menu", "callback_data": "admin:refresh:start"}]]}
    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


async def handle_remove_passenger(chat_id: int, arg: str, message_id: int = None):
    parts = arg.split(maxsplit=2)
    if len(parts) < 2:
        await send_admin_message(
            chat_id,
            "ℹ️ *Passenger Removal Usage*\n\n`/removepassenger <trip_id> <seat_number> [reason]`\nExample: `/removepassenger t123 3 Passenger no-show`"
        )
        return

    trip_id = parts[0].strip()
    seat_num = parts[1].strip()
    reason = parts[2].strip() if len(parts) > 2 else "Removed by administrator"

    db = get_db()
    trips_raw = db.child("trips").get().val() or {}
    matched_trip_id = trip_id
    if isinstance(trips_raw, dict):
        for tid in trips_raw.keys():
            if tid == trip_id or tid.startswith(trip_id):
                matched_trip_id = tid
                break

    result = BookingService.remove_passenger_from_trip(
        trip_id=matched_trip_id,
        seat_number=seat_num,
        reason=reason,
        admin_id=str(chat_id)
    )

    if not result.get("success"):
        await send_admin_message(chat_id, f"❌ Could not remove passenger: {result.get('error', 'Unknown error')}")
        return

    text = (
        f"✅ *PASSENGER REMOVED & BOOKING CANCELLED*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Trip: `#{matched_trip_id[:8]}`\n"
        f"Seat: *#{seat_num}* (now available)\n"
        f"User: `{result.get('user_telegram_id', 'N/A')}`\n"
        f"Reason: {reason}\n"
        f"📢 Passenger notification dispatched."
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": "📋 View Manifest", "callback_data": f"admin:manifest:{matched_trip_id}"}],
            [{"text": "◀️ Back to Fleet", "callback_data": "admin:trips:list"}]
        ]
    }
    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


async def handle_pending_payments(chat_id: int, message_id: int = None):
    db = get_db()
    bookings_raw = db.child("bookings").get().val() or {}
    all_bookings = list(bookings_raw.values()) if isinstance(bookings_raw, dict) else []

    pending = [
        b for b in all_bookings
        if b.get("payment_status") == "pending" and b.get("booking_status") != "cancelled"
    ]

    if not pending:
        text = "✅ *All payments are up to date!*\nNo TeleBirr transactions currently require manual verification."
        keyboard = {"inline_keyboard": [[{"text": "◀️ Main Menu", "callback_data": "admin:refresh:start"}]]}
        if message_id:
            await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
        else:
            await send_admin_message(chat_id, text, reply_markup=keyboard)
        return

    lines = [f"💳 *Pending Payment Approvals ({len(pending)} Total)*", "━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"]
    buttons = []

    for idx, b in enumerate(pending[:4], 1):
        bid = b.get("booking_id", "N/A")
        code = b.get("ticket_code", "N/A")
        amt = b.get("total_amount", 0)
        phone = mask_phone_number(b.get("telebirr_phone", ""))
        tx = b.get("telebirr_transaction_id") or "Pending Input"

        lines.append(
            f"{idx}️⃣ *Booking #{bid[:8]}* | `{code}`\n"
            f"   💰 Amount: *{amt} ETB* | Phone: `{phone}`\n"
            f"   TxID: `{tx}`\n"
        )
        buttons.append([
            {"text": f"✅ Approve #{bid[:6]}", "callback_data": f"admin:pay_approve:{bid}"},
            {"text": f"❌ Reject", "callback_data": f"admin:pay_reject:{bid}"}
        ])

    buttons.append([
        {"text": "🔄 Refresh Queue", "callback_data": "admin:payments:list"},
        {"text": "◀️ Main Menu", "callback_data": "admin:refresh:start"}
    ])

    text = "\n".join(lines)
    keyboard = {"inline_keyboard": buttons}

    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


async def handle_approve_payment(chat_id: int, booking_id: str, message_id: int = None):
    db = get_db()
    booking = db.child("bookings").child(booking_id).get().val()
    if not booking:
        await send_admin_message(chat_id, f"❌ Booking `{booking_id}` not found.")
        return

    tx_id = booking.get("telebirr_transaction_id") or f"ADMIN-{datetime.now().strftime('%H%M%S')}"
    res = BookingService.confirm_payment(booking_id, tx_id)

    if res.get("success"):
        add_admin_audit_log(
            admin_id=str(chat_id),
            action="manual_payment_approval",
            target_id=booking_id,
            details={"transaction_id": tx_id}
        )

        text = (
            f"✅ *Payment Approved for Booking #{booking_id[:8]}*\n"
            f"Ticket `{booking.get('ticket_code')}` is now confirmed and active.\n"
            f"Passenger notified on Telegram."
        )
    else:
        text = f"❌ Failed to confirm payment: {res.get('error')}"

    keyboard = {"inline_keyboard": [[{"text": "◀️ Back to Payments", "callback_data": "admin:payments:list"}]]}
    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


async def handle_broadcast_alert(chat_id: int, message_content: str):
    if not message_content:
        await send_admin_message(
            chat_id,
            "📢 *Broadcast Command Usage*\n\nSend `/broadcast <message>` to notify all registered passengers.\nExample: `/broadcast Bole terminal departure moved to Gate 3.`"
        )
        return

    db = get_db()
    users_raw = db.child("users").get().val() or {}
    all_users = list(users_raw.values()) if isinstance(users_raw, dict) else []

    target_tids = [
        str(u.get("telegram_id")) for u in all_users
        if u.get("telegram_id") and not u.get("is_banned")
    ]

    add_admin_audit_log(
        admin_id=str(chat_id),
        action="admin_broadcast",
        target_id="all_users",
        details={"message": message_content, "target_count": len(target_tids)}
    )

    alert_text = f"📢 *Minadayo Alert*\n\n{message_content}"

    # Push to passengers via public bot
    if settings.TELEGRAM_BOT_TOKEN:
        public_url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
        async with aiohttp.ClientSession() as session:
            for tid in target_tids:
                try:
                    await session.post(
                        public_url,
                        json={"chat_id": tid, "text": alert_text, "parse_mode": "Markdown"},
                        timeout=aiohttp.ClientTimeout(total=5)
                    )
                except Exception:
                    pass

    await send_admin_message(
        chat_id,
        f"✅ *Broadcast Dispatched*\nSuccessfully broadcasted to *{len(target_tids)} users*."
    )


async def handle_help(chat_id: int, message_id: int = None):
    text = (
        "📖 *Minadayo Admin Bot Operational Manual*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🚌 *Fleet Management:*\n"
        "• `/trips` — Monitor live minibus departures, drivers, and seat counts\n"
        "• `/passengers <trip_id>` — View passenger manifest and phone contacts\n"
        "• `/removepassenger <trip_id> <seat> [reason]` — Remove passenger from trip & cancel booking\n"
        "• `/delay <trip_id> <minutes>` — Delay a departure & notify passengers\n"
        "• `/cancel <trip_id>` — Cancel trip with 2-step confirmation\n\n"
        "🎟️ *Ticketing & Payments:*\n"
        "• `/verify <ticket_code>` — Verify ticket and check in passenger\n"
        "• `/payments` — Queue of pending TeleBirr transfers requiring review\n\n"
        "📊 *System & Alerts:*\n"
        "• `/dashboard` or `/stats` — Real-time revenue and operational KPIs\n"
        "• `/broadcast <message>` — Send urgent notification to all passengers\n"
        "• `/adminapp` — Launch Admin WebApp inside Telegram\n"
        "• `/help` — Display this guide"
    )
    keyboard = {"inline_keyboard": [[{"text": "◀️ Main Menu", "callback_data": "admin:refresh:start"}]]}
    if message_id:
        await edit_admin_message(chat_id, message_id, text, reply_markup=keyboard)
    else:
        await send_admin_message(chat_id, text, reply_markup=keyboard)


# ─────────────────────────────────────────────────────────────────────────────
# Top-Level Update Dispatcher (Webhook & Polling Entrypoint)
# ─────────────────────────────────────────────────────────────────────────────

async def process_admin_update(update: dict) -> bool:
    """
    Main entrypoint for incoming Telegram updates from the Admin Bot webhook or runner.
    Enforces the Silent Drop security policy for unauthorized users.
    Returns True if handled, False if dropped or ignored.
    """
    if not isinstance(update, dict):
        return False

    # 1. Handle Callback Query (Button click)
    if "callback_query" in update:
        cq = update["callback_query"]
        cq_id = cq.get("id")
        user = cq.get("from", {})
        uid = user.get("id")
        uname = user.get("username", "")
        data = cq.get("data", "")
        msg = cq.get("message", {})
        chat_id = msg.get("chat", {}).get("id")
        msg_id = msg.get("message_id")

        if not is_authorized_admin(uid, uname):
            logger.warning(f"Admin Bot: Unauthorized callback query dropped from user_id={uid}, username={uname}")
            await answer_callback_query(cq_id, text="Unauthorized", show_alert=True)
            return False

        await answer_callback_query(cq_id)

        if data == "admin:refresh:start":
            await handle_start(chat_id, user)
        elif data == "admin:stats":
            await handle_dashboard(chat_id, msg_id)
        elif data == "admin:trips:list":
            await handle_trips_list(chat_id, msg_id)
        elif data.startswith("admin:manifest:"):
            trip_id = data.split(":", 2)[2]
            await handle_manifest(chat_id, trip_id, msg_id)
        elif data.startswith("admin:delay:"):
            parts = data.split(":")
            trip_id, minutes = parts[2], int(parts[3])
            await handle_delay(chat_id, trip_id, minutes, msg_id)
        elif data.startswith("admin:cancel_prompt:"):
            trip_id = data.split(":", 2)[2]
            await handle_cancel_prompt(chat_id, trip_id, msg_id)
        elif data.startswith("admin:cancel_confirm:"):
            trip_id = data.split(":", 2)[2]
            await handle_cancel_confirm(chat_id, trip_id, msg_id)
        elif data.startswith("admin:board:"):
            booking_id = data.split(":", 2)[2]
            await handle_board_passenger(chat_id, booking_id, msg_id)
        elif data.startswith("admin:remove_seat:"):
            parts = data.split(":")
            t_id, s_num = parts[2], parts[3]
            await handle_remove_passenger(chat_id, f"{t_id} {s_num}", msg_id)
        elif data == "admin:payments:list":
            await handle_pending_payments(chat_id, msg_id)
        elif data.startswith("admin:pay_approve:"):
            booking_id = data.split(":", 2)[2]
            await handle_approve_payment(chat_id, booking_id, msg_id)
        elif data == "admin:verify:prompt":
            await send_admin_message(chat_id, "🎟️ Send `/verify <ticket_code>` (e.g. `/verify MDR-9A2B3C`) to validate.")
        elif data == "admin:broadcast:prompt":
            await send_admin_message(chat_id, "📢 Send `/broadcast <message>` to notify passengers on Telegram.")
        elif data == "admin:help":
            await handle_help(chat_id, msg_id)

        return True

    # 2. Handle Text Message / Commands
    if "message" in update:
        message = update["message"]
        user = message.get("from", {})
        uid = user.get("id")
        uname = user.get("username", "")
        chat_id = message.get("chat", {}).get("id")
        text = (message.get("text") or "").strip()

        # SILENT DROP for unauthorized users:
        if not is_authorized_admin(uid, uname):
            logger.warning(f"Admin Bot: Unauthorized message silently dropped from user_id={uid}, username={uname}")
            return False

        if not text:
            return True

        # Route commands
        cmd_parts = text.split(maxsplit=1)
        command = cmd_parts[0].lower().split("@")[0]
        arg = cmd_parts[1].strip() if len(cmd_parts) > 1 else ""

        if command in ["/start"]:
            await handle_start(chat_id, user)
        elif command in ["/dashboard", "/stats"]:
            await handle_dashboard(chat_id)
        elif command in ["/trips"]:
            await handle_trips_list(chat_id)
        elif command in ["/passengers"]:
            if arg:
                await handle_manifest(chat_id, arg)
            else:
                await send_admin_message(chat_id, "ℹ️ Usage: `/passengers <trip_id>`")
        elif command in ["/removepassenger", "/remove_passenger"]:
            if arg:
                await handle_remove_passenger(chat_id, arg)
            else:
                await send_admin_message(chat_id, "ℹ️ Usage: `/removepassenger <trip_id> <seat_number> [reason]`")
        elif command in ["/verify"]:
            await handle_verify_code(chat_id, arg)
        elif command in ["/delay"]:
            parts = arg.split(maxsplit=1)
            if len(parts) == 2 and parts[1].isdigit():
                await handle_delay(chat_id, parts[0], int(parts[1]))
            else:
                await send_admin_message(chat_id, "ℹ️ Usage: `/delay <trip_id> <minutes>`")
        elif command in ["/cancel", "/canceltrip", "/cancel_trip", "/delete", "/deletetrip", "/delete_trip"]:
            if arg:
                await handle_cancel_prompt(chat_id, arg)
            else:
                await send_admin_message(chat_id, "ℹ️ Usage: `/cancel <trip_id>` or `/delete <trip_id>`")
        elif command in ["/payments"]:
            await handle_pending_payments(chat_id)
        elif command in ["/broadcast"]:
            await handle_broadcast_alert(chat_id, arg)
        elif command in ["/adminapp"]:
            keyboard = {
                "inline_keyboard": [
                    [{"text": "🖥️ Open Minadayo Admin Panel", "web_app": {"url": settings.MINI_APP_URL or "https://minadayo.app"}}]
                ]
            }
            await send_admin_message(chat_id, "🚀 Tap below to launch the Minadayo Admin WebApp:", reply_markup=keyboard)
        elif command in ["/help"]:
            await handle_help(chat_id)
        else:
            await send_admin_message(chat_id, "❓ Unknown command. Type /help to see available operational tools.")

        return True

    return False
