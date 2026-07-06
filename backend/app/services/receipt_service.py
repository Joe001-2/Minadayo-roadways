from datetime import datetime
from uuid import uuid4
from app.firebase_db import create_receipt, get_receipt
from app.models import ReceiptSubmission

class ReceiptService:
    @staticmethod
    def submit_receipt(ride_id: str, user_telegram_id: str, submission: ReceiptSubmission) -> dict:
        """
        Submit payment receipt for verification
        Users upload receipt images separately (e.g., payment proof, bank transfer slip)
        """
        receipt_id = str(uuid4())
        
        receipt_data = {
            "receipt_id": receipt_id,
            "ride_id": ride_id,
            "user_telegram_id": user_telegram_id,
            "receipt_image_url": submission.receipt_image_url,
            "amount": submission.amount,
            "payment_method": submission.payment_method,
            "verified": False,
            "created_at": datetime.now().isoformat(),
            "verification_notes": ""
        }
        
        create_receipt(receipt_id, receipt_data)
        return receipt_data
    
    @staticmethod
    def verify_receipt(receipt_id: str, verified: bool, notes: str = "") -> bool:
        """
        Admin/Driver verifies receipt
        In production, this would involve image analysis or manual review
        """
        receipt = get_receipt(receipt_id)
        
        if not receipt:
            return False
        
        from app.firebase_db import get_db
        ref = get_db()
        
        ref.child("receipts").child(receipt_id).update({
            "verified": verified,
            "verification_notes": notes,
            "verified_at": datetime.now().isoformat()
        })
        
        return True
    
    @staticmethod
    def get_ride_receipts(ride_id: str) -> list:
        """Get all receipts for a specific ride"""
        from app.firebase_db import get_db
        ref = get_db()
        
        receipts = ref.child("receipts").get()
        if receipts.val():
            ride_receipts = [
                receipt for receipt in receipts.val().values()
                if receipt.get("ride_id") == ride_id
            ]
            return ride_receipts
        return []
    
    @staticmethod
    def generate_digital_receipt(receipt_id: str, ride_id: str, user_telegram_id: str) -> dict:
        """
        Generate a digital receipt that users can show to driver
        This is a formatted receipt object with verification status
        """
        receipt = get_receipt(receipt_id)
        
        if not receipt:
            return None
        
        return {
            "receipt_id": receipt_id,
            "receipt_code": receipt_id[:8].upper(),  # Short code for quick reference
            "ride_id": ride_id,
            "user_id": user_telegram_id,
            "amount": receipt.get("amount"),
            "payment_method": receipt.get("payment_method"),
            "verified": receipt.get("verified"),
            "created_at": receipt.get("created_at"),
            "qr_data": f"receipt://{receipt_id}",  # For QR code generation
            "message": "Show this receipt to the driver" if receipt.get("verified") else "Waiting for verification"
        }
