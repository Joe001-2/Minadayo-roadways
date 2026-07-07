from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List

class User(BaseModel):
    telegram_id: str
    first_name: str
    last_name: Optional[str] = ""
    username: Optional[str] = ""
    phone_number: Optional[str] = ""
    created_at: datetime
    full_name: Optional[str] = ""
    role: str = "user"  # "user", "admin_pending", "admin", "superadmin"

class UserResponse(BaseModel):
    telegram_id: str
    first_name: str
    last_name: Optional[str] = ""
    username: Optional[str] = ""
    phone_number: Optional[str] = ""
    full_name: Optional[str] = ""
    rides_completed: int = 0
    rating: float = 0.0
    role: str = "user"

class Trip(BaseModel):
    trip_id: str
    origin: str
    destination: str
    departure_date: str
    departure_time: str
    arrival_time: Optional[str] = ""
    fare_price: float
    total_seats: int
    available_seats: int
    vehicle_info: Optional[str] = ""
    driver_name: str
    driver_phone: str
    notes: Optional[str] = ""
    status: str
    created_at: str
    tags: List[str] = []

class TripCreate(BaseModel):
    origin: str
    destination: str
    departure_date: str
    departure_time: str
    arrival_time: Optional[str] = ""
    fare_price: float
    total_seats: int
    vehicle_info: Optional[str] = ""
    driver_name: str
    driver_phone: str
    notes: Optional[str] = ""
    tags: List[str] = []

class Booking(BaseModel):
    booking_id: str
    trip_id: str
    user_telegram_id: str
    seats_booked: int = 1
    total_amount: float
    payment_method: str = "telebirr"
    telebirr_phone: str
    telebirr_transaction_id: Optional[str] = ""
    payment_status: str = "pending"
    booking_status: str = "pending"
    ticket_code: str = ""
    ticket_url: str = ""
    created_at: str
    paid_at: Optional[str] = ""

class BookingCreate(BaseModel):
    trip_id: str
    seats_booked: int = 1
    payment_method: str = "telebirr"
    telebirr_phone: str = ""
    telebirr_transaction_id: Optional[str] = ""

class Ticket(BaseModel):
    ticket_id: str
    booking_id: str
    trip_id: str
    user_telegram_id: str
    ticket_code: str
    fare_price: float
    seats_booked: int
    total_amount: float
    origin: str
    destination: str
    departure_date: str
    departure_time: str
    arrival_time: Optional[str] = ""
    driver_name: str
    driver_phone: str
    vehicle_info: Optional[str] = ""
    payment_status: str
    booking_status: str
    created_at: str
    passenger_name: str
    passenger_phone: str

class TeleBirrPayRequest(BaseModel):
    booking_id: str
    telebirr_phone: str
    amount: float

class PaymentMethod(BaseModel):
    method_id: str
    name: str
    provider: str  # e.g., 'telebirr', 'cbe', 'cash'
    is_automated: bool = False
    instructions: str = ""
    account_number: Optional[str] = ""
    account_name: Optional[str] = ""
    is_active: bool = True

class PaymentMethodCreate(BaseModel):
    name: str
    provider: str
    is_automated: bool = False
    instructions: str = ""
    account_number: Optional[str] = ""
    account_name: Optional[str] = ""

class ReceiptSubmission(BaseModel):
    transaction_id: str
