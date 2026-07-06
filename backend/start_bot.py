#!/usr/bin/env python3
"""
Quick Start Script - Run this to set up and start bot
"""

import os
import sys
import subprocess
from pathlib import Path

def check_python():
    """Check Python version"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ required")
        sys.exit(1)
    print(f"✅ Python {version.major}.{version.minor} detected")

def check_env():
    """Check environment variables"""
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print("\n⚠️  TELEGRAM_BOT_TOKEN not set!")
        print("\nTo set it:")
        print("  Windows (PowerShell): $env:TELEGRAM_BOT_TOKEN='your_token'")
        print("  Mac/Linux: export TELEGRAM_BOT_TOKEN='your_token'")
        print("\nGet token from @BotFather on Telegram")
        return False
    print(f"✅ Bot token found: {token[:10]}...****")
    return True

def check_dependencies():
    """Check if dependencies are installed"""
    try:
        import firebase_admin
        print("✅ firebase-admin installed")
    except ImportError:
        print("❌ firebase-admin not installed")
        print("   Run: pip install -r requirements.txt")
        return False
    
    try:
        from telegram.ext import Application
        print("✅ python-telegram-bot installed")
    except ImportError:
        print("❌ python-telegram-bot not installed")
        print("   Run: pip install -r requirements.txt")
        return False
    
    return True

def show_test_guide():
    """Show testing guide"""
    print("\n" + "="*60)
    print("BOT TESTING GUIDE")
    print("="*60)
    print("\n1. Find your test bot on Telegram")
    print("   Search: @YOUR_BOT_USERNAME")
    print("\n2. Send commands:")
    print("   /start   - Start bot, see welcome")
    print("   /help    - See help text")
    print("   /status  - Check status")
    print("   /rides   - Manage rides")
    print("   /contact - Get support")
    print("\n3. Check logs in this terminal")
    print("   Look for:")
    print("   ✅ User commands")
    print("   ⚠️  Any errors")
    print("   📝 Debug info")
    print("\n" + "="*60)

def start_bot():
    """Start the bot"""
    print("\n🚀 Starting bot...")
    print("Press Ctrl+C to stop\n")
    
    try:
        subprocess.run([sys.executable, 'bot_runner.py'], cwd='.')
    except KeyboardInterrupt:
        print("\n\n⏹️  Bot stopped")
        sys.exit(0)

def main():
    """Main setup"""
    print("\n" + "="*60)
    print("🤖 MINADAYO BOT - QUICK START")
    print("="*60)
    
    # Check Python
    print("\n1️⃣  Checking Python...")
    check_python()
    
    # Check environment
    print("\n2️⃣  Checking environment...")
    if not check_env():
        sys.exit(1)
    
    # Check dependencies
    print("\n3️⃣  Checking dependencies...")
    if not check_dependencies():
        sys.exit(1)
    
    # Show guide
    print("\n4️⃣  Setting up testing guide...")
    show_test_guide()
    
    # Start
    print("\n5️⃣  Starting bot...\n")
    start_bot()

if __name__ == "__main__":
    main()
