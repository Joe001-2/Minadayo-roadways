import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_WEBHOOK_URL: str = os.getenv("TELEGRAM_WEBHOOK_URL", "")
    
    FIREBASE_CREDENTIALS_PATH: str = os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase-credentials.json")
    FIREBASE_CREDENTIALS_JSON: str = os.getenv("FIREBASE_CREDENTIALS_JSON", "")
    FIREBASE_DATABASE_URL: str = os.getenv("FIREBASE_DATABASE_URL", "")
    
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    API_PREFIX: str = "/api/v1"
    
    APP_NAME: str = "Minadayo Roadways"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    MINI_APP_URL: str = os.getenv("MINI_APP_URL", "")
    
    TELEBIRR_API_URL: str = os.getenv("TELEBIRR_API_URL", "https://api.telebirr.com/v1")
    TELEBIRR_APP_ID: str = os.getenv("TELEBIRR_APP_ID", "")
    TELEBIRR_APP_KEY: str = os.getenv("TELEBIRR_APP_KEY", "")
    TELEBIRR_MERCHANT_ID: str = os.getenv("TELEBIRR_MERCHANT_ID", "")
    TELEBIRR_CALLBACK_URL: str = os.getenv("TELEBIRR_CALLBACK_URL", "")
    
    FIREBASE_PROJECT_ID: str = os.getenv("FIREBASE_PROJECT_ID", "minadayo-roadways")
    
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY: str = os.getenv("SUPABASE_ANON_KEY", "")

    ADMIN_TELEGRAM_IDS: str = os.getenv("ADMIN_TELEGRAM_IDS", "")
    SUPERADMIN_TELEGRAM_ID: str = os.getenv("SUPERADMIN_TELEGRAM_ID", "@truth_0314")
    SUPERADMIN_EMAIL: str = os.getenv("SUPERADMIN_EMAIL", "josemedia0314@gmail.com")
    SUPERADMIN_PHONE: str = os.getenv("SUPERADMIN_PHONE", "")
    
    ALLOWED_ORIGINS: str = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:8000,http://localhost:3000,http://localhost:5173,https://minadayo-roadways.web.app,https://minadayo-roadways.firebaseapp.com,https://appassets.androidplatform.net"
    )
    TELEGRAM_WEBHOOK_SECRET: str = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
    TELEGRAM_ADMIN_BOT_TOKEN: str = os.getenv("TELEGRAM_ADMIN_BOT_TOKEN", "")
    TELEGRAM_ADMIN_WEBHOOK_SECRET: str = os.getenv("TELEGRAM_ADMIN_WEBHOOK_SECRET", "")
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"

settings = Settings()
