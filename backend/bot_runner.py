#!/usr/bin/env python3
"""
Telegram Bot Runner for Local Development
Use this to test bot live while coding with polling
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from telegram.ext import Application, CommandHandler, CallbackQueryHandler
from telegram import Update
from telegram.ext import ContextTypes

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import bot handlers
from app.telegram_bot import COMMAND_HANDLERS, error_handler

# Try to import button handlers if they exist
try:
    from app.telegram_bot import button_callback
    HAS_BUTTON_HANDLER = True
except ImportError:
    HAS_BUTTON_HANDLER = False
    logger.info("No button handler found (optional)")


async def main():
    """Start the bot using polling for local development"""
    
    # Get token from environment
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not bot_token:
        logger.error("❌ TELEGRAM_BOT_TOKEN not set in environment")
        logger.error("Set it with: export TELEGRAM_BOT_TOKEN=your_token")
        sys.exit(1)
    
    logger.info("=" * 50)
    logger.info("🤖 TELEGRAM BOT - DEVELOPMENT MODE")
    logger.info("=" * 50)
    logger.info(f"Bot Token: {bot_token[:10]}...****")
    logger.info(f"Update Mode: POLLING (local development)")
    logger.info(f"Handlers: {len(COMMAND_HANDLERS)} commands")
    logger.info("=" * 50)
    
    # Create application
    app = Application.builder().token(bot_token).build()
    
    # Add command handlers
    logger.info("📝 Loading command handlers:")
    for command, handler in COMMAND_HANDLERS.items():
        logger.info(f"   ✓ /{command}")
        app.add_handler(CommandHandler(command, handler))
    
    # Add button callback handler if available
    if HAS_BUTTON_HANDLER:
        logger.info("📝 Loading callback handler for buttons")
        app.add_handler(CallbackQueryHandler(button_callback))
    
    # Add error handler
    app.add_error_handler(error_handler)
    
    logger.info("=" * 50)
    logger.info("✅ Bot is starting with polling...")
    logger.info("   Send commands to your bot on Telegram!")
    logger.info("   Available commands:")
    for cmd in COMMAND_HANDLERS.keys():
        logger.info(f"      /{cmd}")
    logger.info("=" * 50)
    logger.info("Press Ctrl+C to stop")
    logger.info("=" * 50)
    
    # Start polling
    try:
        await app.run_polling(allowed_updates=Update.ALL_TYPES)
    except KeyboardInterrupt:
        logger.info("⏹️  Bot stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ Bot error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot shutdown")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
