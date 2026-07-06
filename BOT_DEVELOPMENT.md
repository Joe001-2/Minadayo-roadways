# Telegram Bot Development & Testing Guide

Live testing your bot while coding in real-time.

## Setup for Local Development

### Option 1: Polling (Easiest for Local Development)

Perfect for development - bot pulls updates from Telegram instead of needing webhooks.

```python
# backend/bot_runner.py
import asyncio
import logging
from telegram.ext import Application, CommandHandler
from app.telegram_bot import COMMAND_HANDLERS, error_handler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    """Start the bot using polling"""
    # Replace with your bot token
    app = Application.builder().token("YOUR_BOT_TOKEN").build()
    
    # Add command handlers
    for command, handler in COMMAND_HANDLERS.items():
        app.add_handler(CommandHandler(command, handler))
    
    # Add error handler
    app.add_error_handler(error_handler)
    
    # Start polling
    logger.info("🤖 Bot started with polling...")
    await app.run_polling()

if __name__ == "__main__":
    asyncio.run(main())
```

**Run it:**
```bash
cd backend
python bot_runner.py
```

### Option 2: Local Webhook (For Testing Webhooks)

```python
# backend/bot_webhook_local.py
import asyncio
from telegram.ext import Application, CommandHandler
from app.telegram_bot import COMMAND_HANDLERS, error_handler
import logging

logging.basicConfig(level=logging.INFO)

async def main():
    app = Application.builder().token("YOUR_BOT_TOKEN").build()
    
    for command, handler in COMMAND_HANDLERS.items():
        app.add_handler(CommandHandler(command, handler))
    
    app.add_error_handler(error_handler)
    
    # Start with webhook on local machine (requires HTTPS tunnel)
    # Use ngrok for this
    await app.run_webhook(
        listen="127.0.0.1",
        port=8080,
        url_path="/api/v1/telegram/webhook",
        webhook_url="https://your-ngrok-url.ngrok.io/api/v1/telegram/webhook"
    )

if __name__ == "__main__":
    asyncio.run(main())
```

---

## Testing Workflow

### 1. Create Test Bot (Without Affecting Production)

```bash
# Message @BotFather on Telegram
/newbot

# Name it: MyBot_Dev or similar
# You'll get: BOT_TOKEN_DEV

# Keep separate from production token
# .env.dev: TELEGRAM_BOT_TOKEN=YOUR_DEV_TOKEN
# .env.prod: TELEGRAM_BOT_TOKEN=YOUR_PROD_TOKEN
```

### 2. Live Testing While Coding

**Step 1: Update your telegram_bot.py**

```python
# backend/app/telegram_bot.py

import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

# Mini App URL - set from environment or hardcode for testing
MINI_APP_URL = "https://your-domain.com/app"  # Update this during development

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command - test it with your bot"""
    user = update.effective_user
    
    logger.info(f"✅ User started bot: {user.first_name} (ID: {user.id})")
    
    welcome_message = f"""
    🚕 Welcome to Minadayo Roadways, {user.first_name}!
    
    Shared taxi booking system.
    
    Test Commands:
    /help - Show help
    /status - Check status
    /rides - Manage rides
    /contact - Support info
    """
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔗 Open App (Test)", url="https://t.me/YOUR_BOT_USERNAME/app")],
        [InlineKeyboardButton("📱 Web App", web_app=WebAppInfo(url=MINI_APP_URL))]
    ])
    
    await update.message.reply_text(welcome_message, reply_markup=keyboard)
    
    # Log for debugging
    logger.info(f"Welcome message sent to {user.id}")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Help command for testing"""
    help_text = """
    📖 Help & Testing Guide
    
    Available Commands:
    /start - Start bot
    /help - This help text
    /status - Ride status
    /rides - View rides
    /contact - Support
    
    Test Data:
    • Origin: "Downtown"
    • Destination: "Airport"
    • Time: Next hour
    
    Debug Info:
    • User ID: {}
    • Username: @{}
    """.format(update.effective_user.id, update.effective_user.username or "N/A")
    
    await update.message.reply_text(help_text)
    logger.info(f"Help sent to {update.effective_user.id}")

# ... rest of handlers
```

**Step 2: Run bot with polling**

```bash
cd backend
python bot_runner.py
```

**Step 3: Test in Telegram**

Send commands to your test bot:
- `/start` → See welcome message
- `/help` → See help text
- `/status` → Get status
- `/rides` → Manage rides

**Step 4: Check logs in terminal**

```
✅ User started bot: John (ID: 123456789)
Welcome message sent to 123456789
Help sent to 123456789
```

---

## Advanced Testing Techniques

### 1. Add Debug Commands

```python
# Add these to telegram_bot.py for development testing

async def debug_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Debug command - only for development"""
    import json
    from app.firebase_db import get_db
    
    user_id = update.effective_user.id
    debug_info = {
        "user_id": user_id,
        "username": update.effective_user.username,
        "first_name": update.effective_user.first_name,
        "is_bot": update.effective_user.is_bot,
        "timestamp": update.message.date.isoformat()
    }
    
    await update.message.reply_text(
        f"🐛 Debug Info:\n```json\n{json.dumps(debug_info, indent=2)}\n```",
        parse_mode="Markdown"
    )

async def test_ride_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Create test ride for testing"""
    from app.services.ride_service import RideService
    from app.models import RideRequest
    from datetime import datetime, timedelta
    
    try:
        ride_request = RideRequest(
            origin="Downtown Station",
            destination="Airport Terminal",
            departure_time=datetime.now() + timedelta(hours=2),
            passenger_count=1,
            notes="Test ride"
        )
        
        ride = RideService.create_new_ride(str(update.effective_user.id), ride_request)
        
        await update.message.reply_text(
            f"✅ Test ride created!\n"
            f"Ride ID: {ride['ride_id']}\n"
            f"Status: {ride['status']}"
        )
    except Exception as e:
        logger.error(f"Error creating test ride: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)}")

# Add to COMMAND_HANDLERS
COMMAND_HANDLERS = {
    'start': start_command,
    'help': help_command,
    'status': status_command,
    'rides': rides_command,
    'contact': contact_command,
    'debug': debug_command,        # Add for development
    'test_ride': test_ride_command, # Add for testing
}
```

**Test in Telegram:**
- `/debug` → See your user ID and info
- `/test_ride` → Create a test ride

### 2. Inline Buttons & Callbacks

```python
from telegram import InlineQueryResultArticle, InputTextMessageContent

async def test_buttons_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Test inline buttons"""
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Yes", callback_data="test_yes"),
            InlineKeyboardButton("❌ No", callback_data="test_no"),
        ],
        [InlineKeyboardButton("🔙 Back", callback_data="test_back")],
    ])
    
    await update.message.reply_text(
        "Test button interaction:",
        reply_markup=keyboard
    )

async def test_button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle button clicks"""
    query = update.callback_query
    await query.answer()  # Remove loading state
    
    if query.data == "test_yes":
        await query.edit_message_text("✅ You clicked Yes!")
    elif query.data == "test_no":
        await query.edit_message_text("❌ You clicked No!")
    elif query.data == "test_back":
        await query.edit_message_text("🔙 Going back...")

# Add handler
app.add_handler(CommandHandler("test_buttons", test_buttons_command))
app.add_handler(CallbackQueryHandler(test_button_callback))
```

### 3. Mock API Responses

```python
# backend/test_bot_mock.py

class MockRideAPI:
    """Mock API for testing without Firebase"""
    
    @staticmethod
    def create_ride(telegram_id, ride_data):
        return {
            "ride_id": "mock-123",
            "creator_telegram_id": telegram_id,
            "destination": ride_data["destination"],
            "status": "pending",
            "passengers": [telegram_id]
        }
    
    @staticmethod
    def search_rides(destination):
        return [
            {
                "ride_id": "mock-456",
                "origin": "Station A",
                "destination": destination,
                "available_seats": 3
            }
        ]

# Use in testing
if TESTING_MODE:
    ride_api = MockRideAPI()
else:
    ride_api = rideAPI
```

---

## Real-Time Debugging

### 1. Print Debugging

```python
# Add strategic logging
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    
    print(f"🔵 START COMMAND")
    print(f"  User: {user.id}")
    print(f"  Name: {user.first_name}")
    print(f"  Time: {datetime.now()}")
    
    # Your code here
    
    print(f"✅ START COMPLETE")
```

### 2. Using Python Debugger

```python
# Use breakpoints during development
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    
    import pdb; pdb.set_trace()  # Debugger will stop here
    
    await update.message.reply_text(f"Hello {user.first_name}")
```

### 3. Logging to File

```python
# backend/setup_logging.py
import logging
from logging.handlers import RotatingFileHandler

def setup_logging():
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)
    
    # File handler
    file_handler = RotatingFileHandler(
        'bot.log',
        maxBytes=10485760,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.DEBUG)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

# Use it
setup_logging()
logger = logging.getLogger(__name__)
```

---

## Testing Checklist

### Before Each Change
- [ ] Save code
- [ ] Check logs in terminal
- [ ] Test in Telegram
- [ ] Verify response

### Test Commands
- [ ] `/start` - Bot responds
- [ ] `/help` - Shows help
- [ ] `/test_ride` - Creates test ride
- [ ] `/debug` - Shows user info
- [ ] Buttons work - Callbacks fire
- [ ] Error handling - Graceful errors

### Integration Tests
- [ ] Bot → Backend API calls work
- [ ] Backend → Firebase reads/writes
- [ ] Database data appears in bot responses
- [ ] User data persists

---

## Testing Flow Diagram

```
┌─────────────────┐
│  Edit Code      │
│  telegram_bot.py│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Save File      │
│  (Auto-reload)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Bot Updates    │
│  (Polling)      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Send Command   │
│  in Telegram    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  See Response   │
│  & Check Logs   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Fix Issues     │
│  Repeat         │
└─────────────────┘
```

---

## Workflow Example: Adding New Feature

### 1. Plan
```
Feature: Add /rides_nearby command to find rides nearby
```

### 2. Code in telegram_bot.py
```python
async def rides_nearby_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Find rides nearby"""
    logger.info(f"User {update.effective_user.id} requested nearby rides")
    
    try:
        nearby_rides = find_nearby_rides(
            user_location="downtown",
            radius_km=5
        )
        
        if nearby_rides:
            message = "🗺️ Rides Nearby:\n\n"
            for ride in nearby_rides:
                message += f"📍 {ride['destination']}\n"
                message += f"⏰ {ride['time']}\n"
                message += f"👥 {ride['seats']} seats\n\n"
        else:
            message = "No rides found nearby"
        
        await update.message.reply_text(message)
        logger.info("Sent nearby rides")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        await update.message.reply_text("❌ Error fetching rides")
```

### 3. Add to handlers
```python
COMMAND_HANDLERS = {
    ...
    'rides_nearby': rides_nearby_command,  # Add this
}
```

### 4. Test
```
Terminal shows:
✅ User 123456789 requested nearby rides
Sent nearby rides
```

### 5. In Telegram
```
Send: /rides_nearby
Bot responds with list of nearby rides
```

### 6. Debug if needed
```python
# Add debugging
logger.debug(f"Found {len(nearby_rides)} rides")
logger.debug(f"Rides: {nearby_rides}")
```

---

## Common Issues & Solutions

### Issue: Changes not reflecting
**Solution:** 
```python
# Add auto-reload
import importlib
import app.telegram_bot
importlib.reload(app.telegram_bot)
```

### Issue: Bot not responding
**Solution:**
```bash
# Check bot token
echo $TELEGRAM_BOT_TOKEN

# Verify running
ps aux | grep bot_runner.py

# Check logs
tail -f bot.log
```

### Issue: Callback buttons not working
**Solution:**
```python
# Add handler
app.add_handler(CallbackQueryHandler(button_callback))
```

### Issue: Firebase errors in bot responses
**Solution:**
```python
try:
    result = get_data()
except Exception as e:
    logger.error(f"Firebase error: {e}", exc_info=True)
    # Fallback response
```

---

## Quick Reference Commands

```bash
# Start bot with polling (development)
python bot_runner.py

# See logs
tail -f bot.log

# Kill bot
Ctrl + C

# Restart bot
python bot_runner.py

# Test specific command
# (Send in Telegram: /start, /help, etc.)

# View bot token
echo $TELEGRAM_BOT_TOKEN

# Create test bot
# Message @BotFather: /newbot
```

---

**You're ready to develop live! 🚀**

Start with `python bot_runner.py`, then test commands in Telegram while your code changes reload.
