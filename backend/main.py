from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.routes import users, trips, bookings, tickets, payments
from app.routes import admin as admin_routes
from app.services.live_service import live_manager
import asyncio
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API for shared taxi booking with TeleBirr payment",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router, prefix=settings.API_PREFIX)
app.include_router(trips.router, prefix=settings.API_PREFIX)
app.include_router(bookings.router, prefix=settings.API_PREFIX)
app.include_router(tickets.router, prefix=settings.API_PREFIX)
app.include_router(payments.router, prefix=settings.API_PREFIX)
app.include_router(admin_routes.router, prefix=settings.API_PREFIX)

miniapp_dir = os.path.join(os.path.dirname(__file__), "..", "miniapp")
webapp_dir = os.path.join(os.path.dirname(__file__), "..", "webapp")
app.mount("/miniapp", StaticFiles(directory=miniapp_dir), name="miniapp")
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
async def telegram_webhook(update: dict):
    try:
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
