from fastapi import FastAPI, Request, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.limiter import limiter
from app.routes import users, trips, bookings, tickets, payments
from app.routes import admin as admin_routes
from app.services.live_service import live_manager
import asyncio
import logging
import time
import os
from typing import Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API for shared taxi booking with TeleBirr payment",
)

# SlowAPI Rate Limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS Configuration with Explicit Allowlist
allowed_origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
if not allowed_origins:
    allowed_origins = [
        "http://localhost:8000",
        "http://localhost:3000",
        "http://localhost:5173",
        "https://minadayo-roadways.web.app",
        "https://minadayo-roadways.firebaseapp.com"
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    path = request.url.path
    method = request.method
    client_ip = request.client.host if request.client else "unknown"
    logger.info(f"[HTTP] ==> {method} {path} from {client_ip}")
    try:
        response = await call_next(request)
        process_time = (time.time() - start_time) * 1000
        logger.info(f"[HTTP] <== {method} {path} - {response.status_code} ({process_time:.1f}ms)")
        return response
    except Exception as e:
        process_time = (time.time() - start_time) * 1000
        logger.error(f"[HTTP] <== {method} {path} - EXCEPTION: {e} ({process_time:.1f}ms)")
        raise

app.include_router(users.router, prefix=settings.API_PREFIX)
app.include_router(trips.router, prefix=settings.API_PREFIX)
app.include_router(bookings.router, prefix=settings.API_PREFIX)
app.include_router(tickets.router, prefix=settings.API_PREFIX)
app.include_router(payments.router, prefix=settings.API_PREFIX)
app.include_router(admin_routes.router, prefix=settings.API_PREFIX)

miniapp_dir = os.path.join(os.path.dirname(__file__), "..", "miniapp")
webapp_dir = os.path.join(os.path.dirname(__file__), "..", "webapp")
if os.path.exists(miniapp_dir):
    app.mount("/miniapp", StaticFiles(directory=miniapp_dir), name="miniapp")
if os.path.exists(webapp_dir):
    app.mount("/webapp", StaticFiles(directory=webapp_dir), name="webapp")

@app.get("/firebase-init.js")
async def serve_firebase_init():
    js_path = os.path.join(os.path.dirname(__file__), "..", "miniapp", "firebase-init.js")
    if os.path.exists(js_path):
        return FileResponse(js_path, media_type="application/javascript")
    return JSONResponse({"error": "Script not found"}, status_code=404)

@app.get("/")
async def root():
    # Serve the miniapp index.html at the root URL
    html_path = os.path.join(os.path.dirname(__file__), "..", "miniapp", "index.html")
    if os.path.exists(html_path):
        return FileResponse(html_path)
    return {"error": "Frontend not found"}

@app.get(f"{settings.API_PREFIX}/live/events")
async def live_events_sse():
    """SSE endpoint broadcasting live updates (seat reservations, profile changes, trip updates)"""
    async def event_generator():
        q = live_manager.subscribe()
        try:
            # Send initial ping event
            yield "data: {\"type\": \"connected\", \"payload\": {}}\n\n"
            while True:
                try:
                    data = await asyncio.wait_for(q.get(), timeout=20.0)
                    yield f"data: {data}\n\n"
                except asyncio.TimeoutError:
                    yield "data: {\"type\": \"ping\", \"payload\": {}}\n\n"
        except asyncio.CancelledError:
            live_manager.unsubscribe(q)
        finally:
            live_manager.unsubscribe(q)

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/status")
async def status():
    return {
        "status": "running",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "api_version": settings.API_PREFIX,
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "minadayo-api"}

@app.post(f"{settings.API_PREFIX}/telegram/webhook")
@limiter.limit("10/minute")
async def telegram_webhook(
    request: Request,
    update: dict,
    x_telegram_bot_api_secret_token: Optional[str] = Header(None, alias="X-Telegram-Bot-Api-Secret-Token")
):
    try:
        # Validate secret token if configured
        if settings.TELEGRAM_WEBHOOK_SECRET:
            if x_telegram_bot_api_secret_token != settings.TELEGRAM_WEBHOOK_SECRET:
                logger.warning("Telegram webhook rejected: invalid X-Telegram-Bot-Api-Secret-Token")
                return JSONResponse({"ok": False, "error": "Unauthorized webhook"}, status_code=403)

        logger.info(f"Telegram update received: {update.get('message', {}).get('text', 'N/A')}")
        return JSONResponse({"ok": True})
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)

@app.post(f"{settings.API_PREFIX}/payments/telebirr/pay")
async def telebirr_pay():
    try:
        import requests
        payload = {"outTradeNo": "xxx", "totalAmount": "100.00", "subject": "test"}
        url = f"{settings.TELEBIRR_API_URL}/payment/init"
        headers = {
            "Content-Type": "application/json",
            "operatorId": settings.TELEBIRR_APP_ID,
            "operatorSecret": settings.TELEBIRR_APP_KEY,
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        result = resp.json()
        return {
            "success": result.get("code") == "0",
            "payment_id": result.get("data", {}).get("outTradeNo"),
            "payment_url": result.get("data", {}).get("paymentUrl", ""),
            "qr_code": result.get("data", {}).get("qrCode", ""),
        }
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)

@app.post(f"{settings.API_PREFIX}/payments/telebirr/callback")
async def telebirr_callback(data: dict):
    try:
        from app.services.telebirr_payment import TelebirrPaymentService
        is_verified = TelebirrPaymentService.verify_callback(data)
        if is_verified:
            trade_no = data.get("tradeNo", "")
            bookings = __import__("app.firebase_db", fromlist=["get_db"]).get_db().child("bookings").get()
            if bookings.val():
                for bid, booking in bookings.val().items():
                    if booking.get("telebirr_transaction_id") == trade_no:
                        from app.services.booking_service import BookingService
                        BookingService.confirm_payment(bid, trade_no)
                        break
        return JSONResponse({"ok": True})
    except Exception as e:
        logger.error(f"TeleBirr callback error: {e}")
        return JSONResponse({"ok": False}, status_code=400)

@app.on_event("startup")
async def startup_event():
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}...")
    logger.info(f"Prefix: {settings.API_PREFIX}")
    # Auto-expire past trips on startup
    try:
        from app.services.trip_service import expire_past_trips
        count = expire_past_trips()
        if count:
            logger.info(f"Auto-expired {count} past trip(s).")
    except Exception as e:
        logger.warning(f"Trip expiration check failed: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down...")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.API_HOST, port=settings.API_PORT, reload=settings.DEBUG)
