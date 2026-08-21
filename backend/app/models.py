from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any, Literal

class UserPreferences(BaseModel):
    home_location: Optional[str] = ""
    work_location: Optional[str] = ""
    preferred_payment_method: Optional[Literal["telebirr", "cbe", "cash", "bank_transfer", "any"]] = "telebirr"
    notify_new_rides: bool = True
    notify_promotions: bool = True
    preferred_departure_window: Optional[Literal["morning", "afternoon", "evening", "any"]] = "any"

class User(BaseModel):
    uid: Optional[str] = ""
    telegram_id: Optional[str] = ""
    email: Optional[str] = ""
    first_name: str
    last_name: Optional[str] = ""
    username: Optional[str] = ""
    phone_number: Optional[str] = ""
    created_at: Optional[str] = ""
    last_login_at: Optional[str] = ""
    full_name: Optional[str] = ""
    role: str = "user"  # "user", "admin_pending", "admin", "superadmin", "driver"
    profile_picture_url: Optional[str] = ""
    fayda_id_url: Optional[str] = ""
    fayda_id_number: Optional[str] = ""
    fayda_id_formatted: Optional[str] = ""
    fayda_verified: bool = False
    fayda_verified_at: Optional[str] = ""
    fayda_verification_method: Optional[str] = ""
    is_banned: bool = False
    preferences: Optional[UserPreferences] = Field(default_factory=UserPreferences)

class UserResponse(BaseModel):
    uid: Optional[str] = ""
    telegram_id: Optional[str] = ""
    email: Optional[str] = ""
    first_name: str
    last_name: Optional[str] = ""
    username: Optional[str] = ""
    phone_number: Optional[str] = ""
    full_name: Optional[str] = ""
    rides_completed: int = 0
    rating: float = 0.0
    role: str = "user"
    profile_picture_url: Optional[str] = ""
    fayda_id_number: Optional[str] = ""
    fayda_id_formatted: Optional[str] = ""
    fayda_verified: bool = False
    fayda_verified_at: Optional[str] = ""
    fayda_verification_method: Optional[str] = ""
    is_banned: bool = False
    member_since: Optional[str] = ""
    created_at: Optional[str] = ""
    last_login_at: Optional[str] = ""
    preferences: Optional[UserPreferences] = None

class FaydaVerificationRequest(BaseModel):
    fayda_id_number: str
    fayda_id_url: Optional[str] = ""
    fayda_image: Optional[str] = ""
    full_name: Optional[str] = ""
    qr_data: Optional[str] = ""

class ProfileUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    full_name: Optional[str] = None
    profile_picture_url: Optional[str] = None
    home_location: Optional[str] = None
    work_location: Optional[str] = None
    fayda_id_number: Optional[str] = None
    phone_number: Optional[str] = None
    telegram_id: Optional[str] = None
    preferences: Optional[UserPreferences] = None

class AdminNotificationCreate(BaseModel):
    target: Literal["all", "user", "segment"] = "all"
    user_id: Optional[str] = None
    segment: Optional[Dict[str, Any]] = None  # e.g., {"fayda_verified": True, "has_telegram": True}
    title: str
    message: str

class NotificationReadRequest(BaseModel):
    notification_id: Optional[str] = None
    all: Optional[bool] = False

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
    driver_telegram_id: Optional[str] = ""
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
    driver_telegram_id: Optional[str] = ""
    notes: Optional[str] = ""
    tags: List[str] = []

class TripUpdate(BaseModel):
    origin: Optional[str] = None
    destination: Optional[str] = None
    departure_date: Optional[str] = None
    departure_time: Optional[str] = None
    arrival_time: Optional[str] = None
    fare_price: Optional[float] = None
    total_seats: Optional[int] = None
    vehicle_info: Optional[str] = None
    driver_name: Optional[str] = None
    driver_phone: Optional[str] = None
    driver_telegram_id: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None
    tags: Optional[List[str]] = None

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
    seat_number: Optional[str] = ""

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

class ReceiptVerificationResponse(BaseModel):
    success: bool
    message: str
    receipt_id: Optional[str] = None

class RideRequest(BaseModel):
    origin: str
    destination: str
    departure_time: str
    total_seats: int = 4
    fare_price: float = 35.0
    notes: Optional[str] = ""

class RideResponse(BaseModel):
    ride_id: str
    creator_id: str
    origin: str
    destination: str
    departure_time: str
    fare_price: float
    available_seats: int
    total_seats: int
    passengers: List[str] = []
    status: str = "active"

class Ride(BaseModel):
    ride_id: str
    creator_id: str
    origin: str
    destination: str
    departure_time: str
    fare_price: float
    available_seats: int
    total_seats: int
    passengers: List[str] = []
    status: str = "active"
    created_at: str

class ActivityLog(BaseModel):
    user_telegram_id: str
    action: str  # "booking", "login", "profile_update", "payment", etc.
    details: str = ""
    timestamp: str = ""
