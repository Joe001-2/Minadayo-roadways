import os
import json
import firebase_admin
from firebase_admin import credentials, db
from app.config import settings

USE_FALLBACK = False
FALLBACK_FILE = "db_fallback.json"

if not settings.FIREBASE_DATABASE_URL or not os.path.exists(settings.FIREBASE_CREDENTIALS_PATH):
    print("Firebase config missing or credentials file not found. Using local JSON database fallback.")
    USE_FALLBACK = True
else:
    try:
        cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
        firebase_admin.initialize_app(cred, {
            'databaseURL': settings.FIREBASE_DATABASE_URL,
        })
    except Exception as e:
        print(f"Firebase init failed: {e}. Falling back to local JSON database.")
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

def get_db():
    if USE_FALLBACK:
        return MockDbRef()
    return db.reference()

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

def get_user(telegram_id: str):
    return get_db().child("users").child(telegram_id).get().val()

def create_user(telegram_id: str, user_data: dict):
    get_db().child("users").child(telegram_id).set(user_data)

def get_trip(trip_id: str):
    return get_db().child("trips").child(trip_id).get().val()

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
