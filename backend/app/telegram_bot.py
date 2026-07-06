from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from telegram.ext import ContextTypes
import logging

logger = logging.getLogger(__name__)

MINI_APP_URL = "https://minadayo.app"

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    logger.info(f"User started bot: {user.first_name} ({user.id})")

    from app.services.user_service import UserService
    UserService.create_or_update_user(str(user.id), {
        "first_name": user.first_name,
        "last_name": user.last_name or "",
        "username": user.username or "",
        "full_name": (user.full_name or f"{user.first_name} {user.last_name or ''}").strip(),
    })

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🚕 Open Minadayo App", web_app=WebAppInfo(url=MINI_APP_URL))],
    ])

    await update.message.reply_text(
        f"🚕 Welcome to Minadayo Roadways, {user.first_name}!\n\n"
        "Book bus seats easily. Browse trips, pick your destination, pay via TeleBirr, and get your ticket.\n\n"
        "Tap the button below to get started.",
        reply_markup=keyboard,
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "📖 *How to Book*\n\n"
        "1. Tap *Open Minadayo App* below\n"
        "2. Choose your destination and date\n"
        "3. Select a trip\n"
        "4. Pay via TeleBirr\n"
        "5. Get your ticket — show it to the driver!\n\n"
        "Commands:\n"
        "/start - Open the app\n"
        "/mytickets - View my tickets\n"
        "/contact - Get support",
        parse_mode="Markdown",
    )

async def mytickets_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = str(update.effective_user.id)
    from app.services.booking_service import BookingService
    from app.firebase_db import get_db

    bookings = BookingService.get_user_bookings(user_id)
    if not bookings:
        await update.message.reply_text("📭 You have no tickets yet. Tap /start to book a trip!")
        return

    confirmed = [b for b in bookings if b.get("booking_status") == "confirmed"]
    if not confirmed:
        await update.message.reply_text("📭 No active tickets. Book a trip to get started!")
        return

    lines = ["🎟️ *Your Tickets*\n"]
    for b in confirmed:
        trip_ref = get_db().child("trips").child(b["trip_id"]).get()
        trip = trip_ref.val() if trip_ref else {}
        lines.append(
            f"🔹 `{b['ticket_code']}` | {trip.get('origin','?')} → {trip.get('destination','?')}\n"
            f"   📅 {trip.get('departure_date','?')} ⏰ {trip.get('departure_time','?')}\n"
            f"   💰 {b['total_amount']} ETB | ✅ Paid\n"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def contact_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "📞 *Support*\n\n"
        "📧 support@minadayoroadways.com\n"
        "📱 +251-XXX-XXXX\n"
        "⏰ 6 AM – 11 PM daily",
        parse_mode="Markdown",
    )

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Bot error:", exc_info=context.error)
    if update and hasattr(update, "effective_chat"):
        try:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="⚠️ Something went wrong. Please try again later.",
            )
        except Exception:
            pass

COMMAND_HANDLERS = {
    "start": start_command,
    "help": help_command,
    "mytickets": mytickets_command,
    "contact": contact_command,
}
