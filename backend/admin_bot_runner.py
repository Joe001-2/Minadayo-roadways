#!/usr/bin/env python3
"""
Minadayo Admin Telegram Bot Runner for Local Testing & Polling
Polls updates for @MNDYOAdminBot using the admin bot token.
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

# Auto-bootstrap virtual environment if dependencies are not in current Python interpreter
try:
    import aiohttp
    import telegram
except ImportError:
    backend_dir = Path(__file__).resolve().parent
    candidates = [
        backend_dir.parent / ".venv" / "Scripts" / "python.exe",
        backend_dir / ".venv" / "Scripts" / "python.exe",
        backend_dir.parent / ".venv" / "bin" / "python",
        backend_dir / ".venv" / "bin" / "python",
    ]
    for venv_python in candidates:
        if venv_python.is_file():
            import subprocess
            sys.exit(subprocess.call([str(venv_python)] + sys.argv))
    print("❌ Dependencies not found. Please activate the virtualenv: .venv\\Scripts\\activate")
    sys.exit(1)

from telegram import Update
from telegram.ext import Application, ContextTypes, TypeHandler
from app.config import settings
from app.admin_telegram_bot import process_admin_update

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("admin_bot_runner")


async def update_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bridge incoming update from python-telegram-bot polling to process_admin_update."""
    try:
        update_dict = update.to_dict()
        await process_admin_update(update_dict)
    except Exception as e:
        logger.error(f"Error handling admin bot update: {e}", exc_info=True)


def main():
    token = settings.TELEGRAM_ADMIN_BOT_TOKEN or os.getenv("TELEGRAM_ADMIN_BOT_TOKEN")
    if not token:
        token = "8646872904:AAH1ssmludb8rgcGmJ508Vyjcgsc8bGF5qE"

    logger.info("=" * 60)
    logger.info("🛡️  MINADAYO ADMIN BOT - RUNNER MODE")
    logger.info("=" * 60)
    logger.info(f"Bot Token: {token[:12]}...****")
    logger.info(f"Target Bot: @MNDYOAdminBot")
    logger.info("Mode: POLLING (local development & testing)")
    logger.info("=" * 60)

    app = Application.builder().token(token).build()

    # Catch-all update handler to route messages, commands, and callback queries
    app.add_handler(TypeHandler(Update, update_handler))

    logger.info("✅ Admin Bot is polling. Send commands in @MNDYOAdminBot!")
    logger.info("Press Ctrl+C to stop.")
    logger.info("=" * 60)

    try:
        app.run_polling(allowed_updates=Update.ALL_TYPES)
    except KeyboardInterrupt:
        logger.info("⏹️  Admin Bot stopped by user.")
    except Exception as e:
        logger.error(f"❌ Admin Bot runtime error: {e}", exc_info=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Admin bot shutdown.")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)

