#!/usr/bin/env python3
"""
Test Helper for Telegram Bot Development
Create test data and mock API responses
"""

import json
from datetime import datetime, timedelta
from typing import Dict, Any

class TestDataGenerator:
    """Generate test data for bot testing"""
    
    @staticmethod
    def create_test_user(telegram_id: str = "123456789", 
                        first_name: str = "TestUser") -> Dict[str, Any]:
        """Create a test user object"""
        return {
            "telegram_id": telegram_id,
            "first_name": first_name,
            "last_name": "Tester",
            "username": "test_user",
            "phone_number": "+1234567890",
            "created_at": datetime.now().isoformat(),
            "rides_completed": 5,
            "rating": 4.5,
            "verified": True
        }
    
    @staticmethod
    def create_test_ride(ride_id: str = "test-ride-123",
                        origin: str = "Downtown Station",
                        destination: str = "Airport Terminal") -> Dict[str, Any]:
        """Create a test ride object"""
        return {
            "ride_id": ride_id,
            "creator_telegram_id": "123456789",
            "origin": origin,
            "destination": destination,
            "departure_time": (datetime.now() + timedelta(hours=2)).isoformat(),
            "passengers": ["123456789"],
            "max_passengers": 4,
            "available_seats": 3,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "notes": "Test ride - no luggage"
        }
    
    @staticmethod
    def create_test_receipt(receipt_id: str = "test-receipt-123",
                           ride_id: str = "test-ride-123",
                           amount: float = 15.50) -> Dict[str, Any]:
        """Create a test receipt object"""
        return {
            "receipt_id": receipt_id,
            "ride_id": ride_id,
            "user_telegram_id": "123456789",
            "receipt_image_url": "https://example.com/receipt.jpg",
            "amount": amount,
            "payment_method": "cash",
            "verified": False,
            "created_at": datetime.now().isoformat(),
            "verification_notes": ""
        }


class MockAPI:
    """Mock API responses for testing without real Firebase"""
    
    @staticmethod
    def mock_user_response(telegram_id: str = "123456789") -> Dict[str, Any]:
        """Mock user profile response"""
        return {
            "success": True,
            "user": TestDataGenerator.create_test_user(telegram_id)
        }
    
    @staticmethod
    def mock_rides_response(count: int = 3) -> Dict[str, Any]:
        """Mock rides search response"""
        rides = [
            TestDataGenerator.create_test_ride(
                f"test-ride-{i}",
                "Downtown Station" if i % 2 == 0 else "Central Station",
                "Airport Terminal"
            ) for i in range(count)
        ]
        return {
            "success": True,
            "rides": rides,
            "count": count
        }
    
    @staticmethod
    def mock_receipt_response(receipt_id: str = "test-receipt-123") -> Dict[str, Any]:
        """Mock digital receipt response"""
        receipt = TestDataGenerator.create_test_receipt(receipt_id)
        receipt["verified"] = True
        return {
            "success": True,
            "receipt": {
                "receipt_id": receipt_id,
                "receipt_code": "ABC12345",
                "verified": True,
                "amount": receipt["amount"],
                "payment_method": receipt["payment_method"],
                "created_at": receipt["created_at"],
                "qr_data": f"receipt://{receipt_id}",
                "message": "Show this receipt to the driver"
            }
        }


class BotTestScenarios:
    """Pre-built test scenarios for common workflows"""
    
    @staticmethod
    def print_welcome_scenario():
        """Scenario: User starts bot"""
        print("\n" + "="*60)
        print("SCENARIO 1: User Starts Bot (/start)")
        print("="*60)
        print("1. User sends: /start")
        print("2. Bot should respond with welcome message")
        print("3. Bot should show mini app button")
        print("4. Check logs for user ID registration")
        print("="*60 + "\n")
    
    @staticmethod
    def print_search_scenario():
        """Scenario: User searches for rides"""
        print("\n" + "="*60)
        print("SCENARIO 2: User Searches Rides")
        print("="*60)
        ride_data = TestDataGenerator.create_test_ride()
        print("1. User sends: /rides")
        print("2. Bot shows available rides")
        print(f"   - Destination: {ride_data['destination']}")
        print(f"   - Time: {ride_data['departure_time']}")
        print(f"   - Available seats: {ride_data['available_seats']}")
        print("3. User can join a ride")
        print("="*60 + "\n")
    
    @staticmethod
    def print_payment_scenario():
        """Scenario: User submits payment"""
        print("\n" + "="*60)
        print("SCENARIO 3: User Submits Payment Receipt")
        print("="*60)
        receipt_data = TestDataGenerator.create_test_receipt()
        print("1. User joins a ride")
        print("2. User sends: /submit_payment")
        print("3. Bot requests receipt image")
        print(f"   - Amount: ${receipt_data['amount']}")
        print(f"   - Payment method: {receipt_data['payment_method']}")
        print("4. Bot generates digital receipt")
        print("5. User shows receipt code to driver")
        print("="*60 + "\n")


if __name__ == "__main__":
    print("\n🤖 TELEGRAM BOT TEST DATA GENERATOR\n")
    
    # Show test data
    print("TEST USER:")
    print(json.dumps(TestDataGenerator.create_test_user(), indent=2))
    
    print("\nTEST RIDE:")
    print(json.dumps(TestDataGenerator.create_test_ride(), indent=2))
    
    print("\nTEST RECEIPT:")
    print(json.dumps(TestDataGenerator.create_test_receipt(), indent=2))
    
    # Show scenarios
    BotTestScenarios.print_welcome_scenario()
    BotTestScenarios.print_search_scenario()
    BotTestScenarios.print_payment_scenario()
