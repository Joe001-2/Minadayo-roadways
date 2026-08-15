#!/usr/bin/env python3
"""
Firebase Initialization & Diagnostic Tool for Minadayo Roadways
- Checks Firebase credentials and database URL
- Initializes Firebase Admin SDK connection
- Seeds initial database schema and sample data (to Firebase or local fallback JSON)
"""

import os
import sys
import json
from datetime import datetime, timedelta

# Ensure python path includes backend folder
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from app.config import settings

SAMPLE_TRIPS = {
    "trip-001": {
        "trip_id": "trip-001",
        "origin": "Bole Terminal",
        "destination": "Piazza Hub",
        "departure_date": datetime.now().strftime("%Y-%m-%d"),
        "departure_time": "08:30 AM",
        "arrival_time": "09:05 AM",
        "fare_price": 35.0,
        "total_seats": 14,
        "available_seats": 6,
        "booked_seats": 8,
        "confirmed_seats": 8,
        "vehicle_info": "Toyota Hiace (Minibus)",
        "driver_name": "Abebe Kebede",
        "driver_phone": "+251911122233",
        "notes": "Express Route - Direct to Piazza",
        "status": "active",
        "created_at": datetime.now().isoformat()
    },
    "trip-002": {
        "trip_id": "trip-002",
        "origin": "Mexico Station",
        "destination": "Megenagna Hub",
        "departure_date": datetime.now().strftime("%Y-%m-%d"),
        "departure_time": "09:15 AM",
        "arrival_time": "09:50 AM",
        "fare_price": 25.0,
        "total_seats": 14,
        "available_seats": 10,
        "booked_seats": 4,
        "confirmed_seats": 4,
        "vehicle_info": "Toyota Coaster",
        "driver_name": "Lemma Hailu",
        "driver_phone": "+251911778899",
        "notes": "Standard Route - 2 Stops",
        "status": "active",
        "created_at": datetime.now().isoformat()
    },
    "trip-003": {
        "trip_id": "trip-003",
        "origin": "Bole Terminal",
        "destination": "CMC Terminal",
        "departure_date": datetime.now().strftime("%Y-%m-%d"),
        "departure_time": "10:00 AM",
        "arrival_time": "10:35 AM",
        "fare_price": 30.0,
        "total_seats": 14,
        "available_seats": 12,
        "booked_seats": 2,
        "confirmed_seats": 2,
        "vehicle_info": "Toyota Hiace (Minibus)",
        "driver_name": "Bekele Lemma",
        "driver_phone": "+251911445566",
        "notes": "Direct Airport Connector",
        "status": "active",
        "created_at": datetime.now().isoformat()
    }
}

SAMPLE_USERS = {
    "123456789": {
        "telegram_id": "123456789",
        "first_name": "Traveller",
        "last_name": "Gold",
        "username": "truth_0314",
        "full_name": "Traveller Gold",
        "phone_number": "+251911000000",
        "role": "superadmin",
        "verified": True,
        "rides_completed": 12,
        "created_at": datetime.now().isoformat()
    }
}

def create_example_credentials():
    example_path = os.path.join(current_dir, "firebase-credentials.json.example")
    example_content = {
        "type": "service_account",
        "project_id": "minadayo-roadways",
        "private_key_id": "YOUR_PRIVATE_KEY_ID",
        "private_key": "-----BEGIN PRIVATE KEY-----\nYOUR_PRIVATE_KEY_HERE\n-----END PRIVATE KEY-----\n",
        "client_email": "firebase-adminsdk-xxxxx@minadayo-roadways.iam.gserviceaccount.com",
        "client_id": "YOUR_CLIENT_ID",
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/firebase-adminsdk-xxxxx%40minadayo-roadways.iam.gserviceaccount.com"
    }
    with open(example_path, "w") as f:
        json.dump(example_content, f, indent=2)
    return example_path

def seed_fallback_db():
    fallback_path = os.path.join(current_dir, "db_fallback.json")
    db_data = {}
    if os.path.exists(fallback_path):
        try:
            with open(fallback_path, "r") as f:
                db_data = json.load(f)
        except Exception:
            db_data = {}
    
    if "trips" not in db_data or not db_data["trips"]:
        db_data["trips"] = SAMPLE_TRIPS
    else:
        for tid, trip in SAMPLE_TRIPS.items():
            if tid not in db_data["trips"]:
                db_data["trips"][tid] = trip
                
    if "users" not in db_data or not db_data["users"]:
        db_data["users"] = SAMPLE_USERS
    else:
        for uid, user in SAMPLE_USERS.items():
            if uid not in db_data["users"]:
                db_data["users"][uid] = user

    if "bookings" not in db_data:
        db_data["bookings"] = {}
    if "tickets" not in db_data:
        db_data["tickets"] = {}
    if "payments" not in db_data:
        db_data["payments"] = {}
    if "activity_logs" not in db_data:
        db_data["activity_logs"] = {}

    with open(fallback_path, "w") as f:
        json.dump(db_data, f, indent=2)
    return fallback_path

def main():
    print("=" * 65)
    print("FIREBASE INITIALIZATION & DIAGNOSTICS")
    print("=" * 65)

    example_path = create_example_credentials()
    print(f"Created example credentials template: {os.path.basename(example_path)}")

    cred_path = os.path.join(current_dir, settings.FIREBASE_CREDENTIALS_PATH)
    db_url = settings.FIREBASE_DATABASE_URL

    print(f"Configured Credentials Path: {cred_path}")
    print(f"Configured Database URL     : {db_url or '(Not set)'}")
    print("-" * 65)

    has_creds = os.path.exists(cred_path)
    has_url = bool(db_url and "firebaseio.com" in db_url)

    if has_creds and has_url:
        print("Attempting Firebase Realtime Database connection...")
        try:
            import firebase_admin
            from firebase_admin import credentials, db

            if not firebase_admin._apps:
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred, {'databaseURL': db_url})
            
            ref = db.reference()
            trips_ref = ref.child("trips")
            if not trips_ref.get().val():
                trips_ref.set(SAMPLE_TRIPS)
                print("Seeded initial active trips into Firebase Realtime Database.")

            users_ref = ref.child("users")
            if not users_ref.get().val():
                users_ref.set(SAMPLE_USERS)
                print("Seeded initial users into Firebase Realtime Database.")

            print("FIREBASE INITIALIZED SUCCESSFULLY! Connected to live Realtime DB.")
            return
        except Exception as e:
            print(f"Firebase connection failed: {e}")
            print("Switching to local fallback database mode.")

    fallback_path = seed_fallback_db()
    print("\nINITIALIZED LOCAL FALLBACK DATABASE:")
    print(f"   Location: {fallback_path}")
    print("   Status  : Ready for offline development & testing.")
    print("   Sample Data: Trips & User profiles populated.")

    print("\nTO CONNECT A LIVE FIREBASE DATABASE:")
    print("   1. Create project at https://console.firebase.google.com")
    print("   2. Create Realtime Database in Test Mode")
    print("   3. Go to Project Settings -> Service Accounts -> Generate New Private Key")
    print(f"   4. Save JSON file to: {cred_path}")
    print("   5. Add your database URL to backend/.env:")
    print("      FIREBASE_DATABASE_URL=https://your-project-id.firebaseio.com")
    print("=" * 65)

if __name__ == "__main__":
    main()
