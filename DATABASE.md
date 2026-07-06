# Database Setup Guide

## Firebase Realtime Database Setup

### 1. Create Firebase Project

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Click "Add project"
3. Enter project name: `minadayo-roadways`
4. Click "Continue"
5. Disable Google Analytics (optional)
6. Click "Create project"

### 2. Create Realtime Database

1. In Firebase Console, go to "Realtime Database"
2. Click "Create Database"
3. Choose location (closest to your users)
4. Start in "Test mode" (for development)
5. Click "Enable"

### 3. Get Database Credentials

1. Go to Project Settings (gear icon)
2. Click "Service Accounts"
3. Click "Generate New Private Key"
4. Save JSON file as `backend/firebase-credentials.json`

### 4. Add Database URL to .env

```bash
# In backend/.env
FIREBASE_DATABASE_URL=https://your-project-id.firebaseio.com
```

## Database Schema

### Initial Structure

```
minadayo-db/
├── users/
│   └── {telegram_id}/
│       ├── first_name
│       ├── last_name
│       ├── username
│       ├── phone_number
│       ├── created_at
│       ├── rides_created
│       ├── rides_joined
│       ├── rides_completed
│       ├── rating
│       └── verified
│
├── rides/
│   └── {ride_id}/
│       ├── ride_id
│       ├── creator_telegram_id
│       ├── origin
│       ├── destination
│       ├── departure_time
│       ├── passengers[]
│       ├── max_passengers
│       ├── available_seats
│       ├── status
│       ├── created_at
│       └── notes
│
└── receipts/
    └── {receipt_id}/
        ├── receipt_id
        ├── ride_id
        ├── user_telegram_id
        ├── receipt_image_url
        ├── amount
        ├── payment_method
        ├── verified
        ├── created_at
        └── verification_notes
```

## Security Rules

For production, update your Firebase security rules:

```json
{
  "rules": {
    "users": {
      "$telegram_id": {
        ".read": "auth != null && auth.uid == $telegram_id",
        ".write": "auth != null && auth.uid == $telegram_id",
        ".validate": "newData.hasChildren(['telegram_id', 'first_name'])",
        "rides_completed": { ".read": true },
        "rating": { ".read": true }
      }
    },
    
    "rides": {
      "$ride_id": {
        ".read": true,
        ".write": "newData.child('creator_telegram_id').val() === auth.uid",
        ".validate": "newData.hasChildren(['creator_telegram_id', 'destination', 'departure_time'])",
        "creator_telegram_id": { ".validate": true },
        "destination": { ".validate": "newData.isString()" },
        "departure_time": { ".validate": "newData.isString()" },
        "passengers": { ".validate": "newData.isArray()" },
        "max_passengers": { ".validate": "newData.isNumber() && newData.val() > 0" },
        "status": { ".validate": "newData.val() === 'pending' || newData.val() === 'confirmed' || newData.val() === 'completed' || newData.val() === 'cancelled'" }
      }
    },
    
    "receipts": {
      "$receipt_id": {
        ".read": "auth != null",
        ".write": "newData.child('user_telegram_id').val() === auth.uid",
        ".validate": "newData.hasChildren(['ride_id', 'user_telegram_id', 'amount'])",
        "amount": { ".validate": "newData.isNumber() && newData.val() > 0" },
        "verified": { ".validate": "newData.isBoolean()" }
      }
    }
  }
}
```

## Database Indexes

For optimal performance, create these indexes in Firebase:

### Rides Index
- Composite: `.child/destination` and `.child/departure_time`
- For searching rides by destination and time

### Receipts Index
- Composite: `.child/ride_id` and `.child/user_telegram_id`
- For querying receipts by ride

## Testing Database

### Using Firebase Console

1. Open "Realtime Database" in Firebase Console
2. Click "+" to add data
3. Create test data manually

### Using Python Script

```python
# backend/test_firebase.py
import firebase_admin
from firebase_admin import credentials, db

# Initialize
cred = credentials.Certificate('firebase-credentials.json')
firebase_admin.initialize_app(cred, {
    'databaseURL': 'https://your-project.firebaseio.com'
})

# Test write
db.reference('test/message').set('Hello Firebase!')

# Test read
data = db.reference('test/message').get()
print(data.val())

# Clean up
db.reference('test').delete()
```

Run with:
```bash
cd backend
python test_firebase.py
```

## Data Validation

### Add Constraints

**Users:**
- `telegram_id`: Required, unique
- `first_name`: Required, string
- `created_at`: Required, ISO 8601 datetime

**Rides:**
- `ride_id`: Required, unique
- `creator_telegram_id`: Required, must exist in users
- `destination`: Required, string
- `departure_time`: Required, future datetime
- `passengers`: Array of telegram_ids
- `status`: One of [pending, confirmed, completed, cancelled]

**Receipts:**
- `receipt_id`: Required, unique
- `ride_id`: Required, must exist in rides
- `user_telegram_id`: Required, must exist in users
- `amount`: Required, positive number
- `payment_method`: Required, string

## Backup & Recovery

### Regular Backups

1. Go to Realtime Database
2. Click "⋮" menu
3. Select "Export JSON"
4. Save backup file

### Automated Backups (Cloud Functions)

Create a backup function:

```python
# backend/backup.py
import firebase_admin
from firebase_admin import db, storage
from datetime import datetime

def backup_database():
    """Backup Firebase database"""
    ref = db.reference('/')
    data = ref.get().val()
    
    bucket = storage.bucket()
    timestamp = datetime.now().isoformat()
    
    blob = bucket.blob(f'backups/db-{timestamp}.json')
    blob.upload_from_string(json.dumps(data))
```

## Migration from Other Systems

If migrating from another database:

1. Export data from old system
2. Transform to Firebase schema
3. Write migration script
4. Test on staging first
5. Run on production

Example migration:

```python
# backend/migrate.py
import json
import firebase_admin
from firebase_admin import credentials, db

# Load old data
with open('old_data.json') as f:
    old_data = json.load(f)

# Transform and write
ref = db.reference('/')
for user_id, user_data in old_data['users'].items():
    new_user = {
        'telegram_id': str(user_id),
        'first_name': user_data['name'].split()[0],
        'created_at': user_data['joined_date'],
        # ... more mappings
    }
    ref.child('users').child(str(user_id)).set(new_user)
```

## Performance Tuning

### Query Optimization
- Always use `.limitToFirst()` or `.limitToLast()`
- Filter on client-side when dataset is small
- Create composite indexes for common queries

### Data Structure
- Keep documents small (~1KB)
- Denormalize data when needed
- Use references for relationships

### Example Optimized Query

```python
# backend/app/services/ride_service.py
def find_rides_optimized(destination, start_time, end_time):
    """Optimized query with limits"""
    ref = db.reference('rides')
    rides = ref.get().val()
    
    if not rides:
        return []
    
    matching = [
        ride for ride in rides.values()
        if ride['destination'] == destination and
        start_time <= ride['departure_time'] <= end_time and
        ride['available_seats'] > 0
    ][:10]  # Limit to 10 results
    
    return matching
```

## Monitoring

### Firebase Console Monitoring
- Usage tab: Monitor reads/writes
- Security: Check for blocked requests
- Backups: View backup status

### Application Logs

```python
import logging
logger = logging.getLogger(__name__)

try:
    result = db.reference('rides').get()
except Exception as e:
    logger.error(f"Database error: {e}")
    raise
```

## Cost Optimization

- Delete old receipts after 90 days
- Archive completed rides to separate storage
- Use read caching strategies
- Batch writes when possible

```python
# Batch write example
updates = {}
for ride_id, ride_data in new_rides.items():
    updates[f'rides/{ride_id}'] = ride_data

ref = db.reference('/')
ref.update(updates)  # Single operation
```

---

**Database setup complete! Your Minadayo app is ready to store data. 🗄️**
