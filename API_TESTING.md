# API Testing Guide

Test your Minadayo Roadways API endpoints with these examples.

## Prerequisites

- Backend running on `http://localhost:8000`
- cURL, Postman, or similar HTTP client
- Sample test data

## Testing Tools

### Option 1: cURL (Command Line)
```bash
curl -X POST http://localhost:8000/api/v1/users/register \
  -H "Content-Type: application/json" \
  -d '{"telegram_id": "123456", "first_name": "John"}'
```

### Option 2: Postman
- Import collection or create requests manually
- Set base URL: `http://localhost:8000/api/v1`
- Add headers: `Content-Type: application/json`

### Option 3: Python Script
```python
import requests

api_url = "http://localhost:8000/api/v1"

# Register user
response = requests.post(f"{api_url}/users/register", json={
    "telegram_id": "123456",
    "first_name": "John"
})
print(response.json())
```

## API Tests

### 1. Health Check

**Endpoint:** `GET /health`

```bash
curl http://localhost:8000/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "service": "minadayo-api"
}
```

---

### 2. User Management

#### Register/Update User

**Endpoint:** `POST /api/v1/users/register`

```bash
curl -X POST http://localhost:8000/api/v1/users/register \
  -H "Content-Type: application/json" \
  -d '{
    "telegram_id": "123456789",
    "first_name": "John",
    "last_name": "Doe",
    "username": "johndoe",
    "phone_number": "+1234567890",
    "created_at": "2026-05-31T10:00:00"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "user": {
    "telegram_id": "123456789",
    "first_name": "John",
    "last_name": "Doe",
    ...
  }
}
```

#### Get User Profile

**Endpoint:** `GET /api/v1/users/{telegram_id}/profile`

```bash
curl http://localhost:8000/api/v1/users/123456789/profile
```

**Expected Response:**
```json
{
  "telegram_id": "123456789",
  "first_name": "John",
  "rides_completed": 0,
  "rating": 0,
  "verified": false,
  "member_since": "2026-05-31T10:00:00"
}
```

#### Update Phone Number

**Endpoint:** `PUT /api/v1/users/{telegram_id}/phone`

```bash
curl -X PUT "http://localhost:8000/api/v1/users/123456789/phone?phone_number=%2B9876543210"
```

---

### 3. Ride Management

#### Create Ride

**Endpoint:** `POST /api/v1/rides/create`

```bash
curl -X POST "http://localhost:8000/api/v1/rides/create?telegram_id=123456789" \
  -H "Content-Type: application/json" \
  -d '{
    "origin": "Downtown Station",
    "destination": "Airport",
    "departure_time": "2026-06-01T14:30:00",
    "passenger_count": 1,
    "notes": "Will have luggage"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "ride": {
    "ride_id": "abc-123-def",
    "creator_telegram_id": "123456789",
    "origin": "Downtown Station",
    "destination": "Airport",
    "status": "pending",
    ...
  }
}
```

#### Search Rides

**Endpoint:** `GET /api/v1/rides/search/{destination}`

```bash
curl "http://localhost:8000/api/v1/rides/search/Airport?departure_time=2026-06-01T14%3A30%3A00"
```

**Expected Response:**
```json
{
  "success": true,
  "rides": [
    {
      "ride_id": "abc-123-def",
      "origin": "Downtown Station",
      "destination": "Airport",
      "departure_time": "2026-06-01T14:30:00",
      "available_seats": 3,
      ...
    }
  ],
  "count": 1
}
```

#### Get Ride Details

**Endpoint:** `GET /api/v1/rides/{ride_id}`

```bash
curl http://localhost:8000/api/v1/rides/abc-123-def
```

#### Join Ride

**Endpoint:** `POST /api/v1/rides/join/{ride_id}`

```bash
curl -X POST "http://localhost:8000/api/v1/rides/join/abc-123-def?telegram_id=987654321"
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Joined ride successfully",
  "ride": {
    "ride_id": "abc-123-def",
    "passengers": ["123456789", "987654321"],
    ...
  }
}
```

#### Cancel Ride

**Endpoint:** `POST /api/v1/rides/{ride_id}/cancel`

```bash
curl -X POST "http://localhost:8000/api/v1/rides/abc-123-def/cancel?telegram_id=123456789"
```

#### Complete Ride

**Endpoint:** `POST /api/v1/rides/{ride_id}/complete`

```bash
curl -X POST "http://localhost:8000/api/v1/rides/abc-123-def/complete?telegram_id=123456789"
```

---

### 4. Payment Receipts

#### Submit Receipt

**Endpoint:** `POST /api/v1/receipts/submit`

```bash
curl -X POST "http://localhost:8000/api/v1/receipts/submit?ride_id=abc-123-def&telegram_id=123456789" \
  -H "Content-Type: application/json" \
  -d '{
    "ride_id": "abc-123-def",
    "amount": 15.50,
    "payment_method": "bank_transfer",
    "receipt_image_url": "data:image/png;base64,iVBORw0KGg..."
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Receipt submitted successfully",
  "receipt_id": "receipt-456"
}
```

#### Get Receipt Details

**Endpoint:** `GET /api/v1/receipts/{receipt_id}`

```bash
curl http://localhost:8000/api/v1/receipts/receipt-456
```

#### Verify Receipt (Admin)

**Endpoint:** `POST /api/v1/receipts/{receipt_id}/verify`

```bash
curl -X POST "http://localhost:8000/api/v1/receipts/receipt-456/verify?verified=true&admin_telegram_id=admin-id&notes=Verified"
```

#### Get All Receipts for Ride

**Endpoint:** `GET /api/v1/receipts/ride/{ride_id}/all`

```bash
curl http://localhost:8000/api/v1/receipts/ride/abc-123-def/all
```

#### Get Digital Receipt

**Endpoint:** `GET /api/v1/receipts/{receipt_id}/digital`

```bash
curl "http://localhost:8000/api/v1/receipts/receipt-456/digital?ride_id=abc-123-def&telegram_id=123456789"
```

**Expected Response:**
```json
{
  "success": true,
  "receipt": {
    "receipt_id": "receipt-456",
    "receipt_code": "RECEIPT",
    "amount": 15.50,
    "verified": true,
    "qr_data": "receipt://receipt-456",
    "message": "Show this receipt to the driver"
  }
}
```

---

## Complete User Journey Test

### Step 1: Register Two Users

```bash
# User 1
curl -X POST http://localhost:8000/api/v1/users/register \
  -H "Content-Type: application/json" \
  -d '{"telegram_id": "111", "first_name": "Alice"}'

# User 2
curl -X POST http://localhost:8000/api/v1/users/register \
  -H "Content-Type: application/json" \
  -d '{"telegram_id": "222", "first_name": "Bob"}'
```

### Step 2: User 1 Creates a Ride

```bash
curl -X POST "http://localhost:8000/api/v1/rides/create?telegram_id=111" \
  -H "Content-Type: application/json" \
  -d '{
    "origin": "Station A",
    "destination": "Station B",
    "departure_time": "2026-06-01T15:00:00",
    "passenger_count": 1
  }'
```

**Note:** Save the `ride_id` from response (e.g., `RIDE_ID`)

### Step 3: User 2 Searches for Rides

```bash
curl "http://localhost:8000/api/v1/rides/search/Station B?departure_time=2026-06-01T15%3A00%3A00"
```

### Step 4: User 2 Joins the Ride

```bash
curl -X POST "http://localhost:8000/api/v1/rides/RIDE_ID/join?telegram_id=222"
```

### Step 5: Both Users Submit Receipts

```bash
# User 1
curl -X POST "http://localhost:8000/api/v1/receipts/submit?ride_id=RIDE_ID&telegram_id=111" \
  -H "Content-Type: application/json" \
  -d '{
    "ride_id": "RIDE_ID",
    "amount": 10.00,
    "payment_method": "cash",
    "receipt_image_url": "https://example.com/receipt1.jpg"
  }'

# User 2
curl -X POST "http://localhost:8000/api/v1/receipts/submit?ride_id=RIDE_ID&telegram_id=222" \
  -H "Content-Type: application/json" \
  -d '{
    "ride_id": "RIDE_ID",
    "amount": 10.00,
    "payment_method": "cash",
    "receipt_image_url": "https://example.com/receipt2.jpg"
  }'
```

**Note:** Save `receipt_id` from response (e.g., `RECEIPT_ID`)

### Step 6: Verify Receipts

```bash
curl -X POST "http://localhost:8000/api/v1/receipts/RECEIPT_ID/verify?verified=true&admin_telegram_id=admin"
```

### Step 7: Get Digital Receipt

```bash
curl "http://localhost:8000/api/v1/receipts/RECEIPT_ID/digital?ride_id=RIDE_ID&telegram_id=111"
```

### Step 8: Complete Ride

```bash
curl -X POST "http://localhost:8000/api/v1/rides/RIDE_ID/complete?telegram_id=111"
```

---

## Error Handling

### Expected Error Responses

**400 Bad Request:**
```json
{
  "detail": "Could not join ride. Check if ride exists, has seats, or you're already joined."
}
```

**404 Not Found:**
```json
{
  "detail": "Ride not found"
}
```

**500 Server Error:**
```json
{
  "detail": "Internal server error"
}
```

---

## Performance Testing

### Load Test (Ride Search)

```bash
# Repeat 100 times
for i in {1..100}; do
  curl "http://localhost:8000/api/v1/rides/search/Airport?departure_time=2026-06-01T15%3A00%3A00"
done
```

### Response Time Benchmark

Expected response times:
- Simple queries: < 200ms
- Complex searches: < 500ms
- File uploads: < 2s

---

## Postman Collection

Save this as `Minadayo.postman_collection.json`:

```json
{
  "info": {
    "name": "Minadayo Roadways API",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "item": [
    {
      "name": "Users",
      "item": [
        {
          "name": "Register User",
          "request": {
            "method": "POST",
            "url": "{{base_url}}/users/register"
          }
        }
      ]
    },
    {
      "name": "Rides",
      "item": [
        {
          "name": "Create Ride",
          "request": {
            "method": "POST",
            "url": "{{base_url}}/rides/create"
          }
        }
      ]
    }
  ],
  "variable": [
    {
      "key": "base_url",
      "value": "http://localhost:8000/api/v1"
    }
  ]
}
```

---

## Troubleshooting API Calls

### Issue: 404 Not Found
- Verify endpoint path is correct
- Check base URL: `http://localhost:8000/api/v1`
- Ensure backend is running

### Issue: 500 Server Error
- Check backend console for error messages
- Verify Firebase is connected
- Check environment variables

### Issue: CORS Error
- Verify CORS is enabled in backend
- Check origin header matches configuration
- Ensure Content-Type header is set

### Issue: Connection Refused
- Verify backend is running
- Check port 8000 is available
- Firewall not blocking localhost

---

**Happy Testing! 🧪**
