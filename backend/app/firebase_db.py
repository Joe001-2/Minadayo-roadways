import os
import json
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, db
from app.config import settings

USE_FALLBACK = False
FALLBACK_FILE = "db_fallback.json"

import logging

logger = logging.getLogger("minadayo.db")


def _warn_fallback(reason: str):
    logger.warning("=" * 70)
    logger.warning("WARNING: RUNNING ON LOCAL JSON FALLBACK DATABASE - DATA IS EPHEMERAL")
    logger.warning("Reason: %s", reason)
    logger.warning(
        "Fix: set FIREBASE_DATABASE_URL and provide credentials via "
        "FIREBASE_CREDENTIALS_JSON (raw JSON) or FIREBASE_CREDENTIALS_PATH."
    )
    logger.warning("Bookings made in this mode are LOST on restart/redeploy.")
    logger.warning("=" * 70)


def _load_credentials():
    """Load service-account credentials from env var (raw JSON) or file path."""
    raw = settings.FIREBASE_CREDENTIALS_JSON
    if raw:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"FIREBASE_CREDENTIALS_JSON is not valid JSON: {e}")
        if not isinstance(data, dict) or data.get("type") != "service_account":
            raise ValueError(
                'FIREBASE_CREDENTIALS_JSON must be a service account key '
                '(JSON with "type": "service_account").'
            )
        return credentials.Certificate(data)

    path = settings.FIREBASE_CREDENTIALS_PATH
    if path and os.path.exists(path):
        return credentials.Certificate(path)
    return None


def _probe_database_url():
    """Verify the RTDB instance actually exists and answers reads.

    initialize_app() succeeds even when the database URL points at a
    non-existent instance; the failure only shows up later as cryptic
    404s on data calls. Probe once so the real cause is logged loudly
    at startup instead.
    """
    try:
        db.reference("_minadayo_health").get()
    except Exception as e:
        code = getattr(e, "code", "") or type(e).__name__
        logger.error("=" * 70)
        logger.error("FIREBASE DATABASE UNREACHABLE AT: %s", settings.FIREBASE_DATABASE_URL)
        logger.error("Probe result (%s): %s", code, e)
        logger.error(
            "Most likely causes:\n"
            "  1. No Realtime Database has been created in the project yet.\n"
            "     Fix: Firebase Console -> Build -> Realtime Database -> Create Database.\n"
            "     (Make sure it is REALTIME Database, not Cloud Firestore.)\n"
            "  2. FIREBASE_DATABASE_URL does not match the URL shown in the console.\n"
            "     Regional instances look like:\n"
            "     https://<name>-default-rtdb.<region>.firebasedatabase.app"
        )
        logger.error("=" * 70)
        return
    logger.info("Firebase initialized successfully against %s", settings.FIREBASE_DATABASE_URL)


if not settings.FIREBASE_DATABASE_URL:
    _warn_fallback("FIREBASE_DATABASE_URL is not set.")
    USE_FALLBACK = True
else:
    try:
        cred = _load_credentials()
        if cred is None:
            raise ValueError(
                f"Credentials not found (path: {settings.FIREBASE_CREDENTIALS_PATH}, "
                "env: FIREBASE_CREDENTIALS_JSON empty)."
            )
        firebase_admin.initialize_app(cred, {
            'databaseURL': settings.FIREBASE_DATABASE_URL,
        })
        _probe_database_url()
    except Exception as e:
        _warn_fallback(f"Firebase init failed: {e}")
        USE_FALLBACK = True

# --- Local JSON Fallback Database ---
class MockSnapshot:
    def __init__(self, data):
        self._data = data
    def val(self):
        return self._data

class MockDbRef:
    def __init__(self, path=None):
        self.path = path or []
        
    def _read_db(self):
        if not os.path.exists(FALLBACK_FILE):
            return {}
        try:
            with open(FALLBACK_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}

    def _write_db(self, data):
        try:
            with open(FALLBACK_FILE, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Failed to write to local db: {e}")

    def child(self, name):
        return MockDbRef(self.path + [str(name)])

    def get(self):
        data = self._read_db()
        for p in self.path:
            if isinstance(data, dict) and p in data:
                data = data[p]
            else:
                return MockSnapshot(None)
        return MockSnapshot(data)

    def set(self, val):
        data = self._read_db()
        if not self.path:
            self._write_db(val)
            return
        
        ref = data
        for p in self.path[:-1]:
            if p not in ref or not isinstance(ref[p], dict):
                ref[p] = {}
            ref = ref[p]
            
        ref[self.path[-1]] = val
        self._write_db(data)

    def update(self, updates):
        data = self._read_db()
        if not self.path:
            if isinstance(data, dict):
                data.update(updates)
                self._write_db(data)
            return
        
        ref = data
        for p in self.path[:-1]:
            if p not in ref or not isinstance(ref[p], dict):
                ref[p] = {}
            ref = ref[p]
            
        target = self.path[-1]
        if target not in ref or not isinstance(ref[target], dict):
            ref[target] = {}
        ref[target].update(updates)
        self._write_db(data)

class _Snapshot:
    """Mimics pyrebase-style snapshot: .get() returns an object with .val()."""
    def __init__(self, value):
        self._value = value

    def val(self):
        return self._value


class RealDbRef:
    """Adapter over firebase_admin.db.Reference exposing the same interface
    as MockDbRef (.child / .get()->snapshot / .set / .update).

    The codebase was written against a pyrebase-style API where ref.get()
    returns a snapshot; firebase_admin returns plain values instead. This
    adapter keeps every call site working unchanged on live Firebase.
    """
    def __init__(self, path=None):
        self._path = "/".join(str(p) for p in path) if path else ""

    def _ref(self):
        return db.reference(self._path)

    def child(self, name):
        parts = self._path.split("/") if self._path else []
        return RealDbRef(parts + [str(name)])

    def get(self):
        return _Snapshot(self._ref().get())

    def set(self, value):
        self._ref().set(value)

    def update(self, updates):
        self._ref().update(updates)

    def delete(self):
        self._ref().delete()


def get_db():
    if USE_FALLBACK:
        return MockDbRef()
    return RealDbRef()

def users_ref():
    return get_db().child("users")

def trips_ref():
    return get_db().child("trips")

def bookings_ref():
    return get_db().child("bookings")

def tickets_ref():
    return get_db().child("tickets")

def receipts_ref():
    return get_db().child("receipts")

def get_receipt(receipt_id: str):
    return get_db().child("receipts").child(receipt_id).get().val()

def create_receipt(receipt_id: str, data: dict):
    get_db().child("receipts").child(receipt_id).set(data)

def telegram_link_ref():
    return get_db().child("telegram_link")

def get_linked_uid_for_telegram(telegram_id: str) -> str | None:
    if not telegram_id:
        return None
    val = get_db().child("telegram_link").child(str(telegram_id)).get().val()
    return str(val) if val else None

def set_telegram_link(telegram_id: str, uid: str):
    if telegram_id and uid:
        get_db().child("telegram_link").child(str(telegram_id)).set(str(uid))

def user_rides_ref():
    return get_db().child("user_rides")

def notifications_ref():
    return get_db().child("notifications")

def admin_audit_log_ref():
    return get_db().child("admin_audit_log")

def add_admin_audit_log(actor_uid: str, action: str, target_uid: str = "", details: str = "") -> dict:
    from uuid import uuid4
    entry_id = f"audit_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid4().hex[:6]}"
    entry = {
        "entry_id": entry_id,
        "actor_uid": str(actor_uid),
        "action": str(action),
        "target_uid": str(target_uid),
        "details": str(details),
        "timestamp": datetime.now().isoformat()
    }
    get_db().child("admin_audit_log").child(entry_id).set(entry)
    return entry

def get_user(telegram_id_or_uid: str):
    if not telegram_id_or_uid:
        return None
    # 1. Try direct lookup
    val = get_db().child("users").child(str(telegram_id_or_uid)).get().val()
    if val:
        return val
    # 2. Try via telegram_link reverse lookup if it was a telegram_id
    linked_uid = get_linked_uid_for_telegram(str(telegram_id_or_uid))
    if linked_uid:
        val = get_db().child("users").child(linked_uid).get().val()
        if val:
            return val
    # 3. Try finding user by telegram_id field if keyed by UID
    all_users = get_db().child("users").get().val()
    if isinstance(all_users, dict):
        for uid, u in all_users.items():
            if isinstance(u, dict) and str(u.get("telegram_id", "")) == str(telegram_id_or_uid):
                return u
    return None

def create_user(user_id: str, user_data: dict):
    get_db().child("users").child(str(user_id)).set(user_data)

def get_trip(trip_id: str):
    val = get_db().child("trips").child(trip_id).get().val()
    if val and isinstance(val, dict):
        if "booked_seats_list" not in val or val["booked_seats_list"] is None:
            val["booked_seats_list"] = []
        return val
    
    # Check exact or normalized trip_id in database
    all_trips_snapshot = get_db().child("trips").get()
    all_trips = all_trips_snapshot.val() if all_trips_snapshot else None
    if isinstance(all_trips, dict):
        if trip_id in all_trips:
            t = all_trips[trip_id]
            if isinstance(t, dict) and ("booked_seats_list" not in t or t["booked_seats_list"] is None):
                t["booked_seats_list"] = []
            return t
        
        for tid, t in all_trips.items():
            if isinstance(t, dict) and t.get("trip_id") == trip_id:
                if "booked_seats_list" not in t or t["booked_seats_list"] is None:
                    t["booked_seats_list"] = []
                return t

    # Default fallback trip for new individual trip_id (fresh empty booked_seats_list)
    default_trip = {
        "trip_id": trip_id,
        "origin": "Bole Terminal",
        "destination": "Piazza Hub",
        "departure_date": datetime.now().strftime("%Y-%m-%d"),
        "departure_time": "08:30 AM",
        "arrival_time": "09:05 AM",
        "fare_price": 35.0,
        "total_seats": 14,
        "available_seats": 14,
        "booked_seats": 0,
        "booked_seats_list": [],
        "confirmed_seats": 0,
        "vehicle_info": "Toyota Hiace (Minibus)",
        "driver_name": "Abebe Kebede",
        "driver_phone": "+251911122233",
        "notes": "Direct Route",
        "status": "active"
    }
    create_trip(trip_id, default_trip)
    return default_trip

def create_trip(trip_id: str, trip_data: dict):
    get_db().child("trips").child(trip_id).set(trip_data)

def update_trip(trip_id: str, updates: dict):
    get_db().child("trips").child(trip_id).update(updates)

def get_booking(booking_id: str):
    return get_db().child("bookings").child(booking_id).get().val()

def create_booking(booking_id: str, data: dict):
    get_db().child("bookings").child(booking_id).set(data)

def update_booking(booking_id: str, updates: dict):
    get_db().child("bookings").child(booking_id).update(updates)

def get_ticket(ticket_code: str):
    return get_db().child("tickets").child(ticket_code).get().val()

def create_ticket(ticket_code: str, data: dict):
    get_db().child("tickets").child(ticket_code).set(data)

def query_active_trips() -> list:
    trips = get_db().child("trips").get()
    if trips.val():
        return [t for t in trips.val().values() if t.get("status") == "active"]
    return []

def query_trips_by_destination(destination: str) -> list:
    trips = get_db().child("trips").get()
    if not trips.val():
        return []
    return [t for t in trips.val().values() 
            if t.get("destination", "").lower() == destination.lower() 
            and t.get("status") == "active"]

