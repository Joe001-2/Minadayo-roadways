import os
import uuid
from datetime import datetime
from app.firebase_db import get_db

class TelebirrPaymentService:
    
    @staticmethod
    def initiate_payment(booking_id: str, amount: float, telebirr_phone: str) -> dict:
        phone = telebirr_phone.replace("+", "").replace(" ", "")
        payment_id = f"pay_{uuid.uuid4().hex[:12]}"

        payment_payload = {
            "outTradeNo": payment_id,
            "totalAmount": str(amount),
            "subject": f"Minadayo Ticket - Booking {booking_id[:8]}",
            "payeeNotifyUrl": os.getenv("TELEBIRR_CALLBACK_URL", ""),
            "payeeTotalAmount": str(amount),
            "payeeAccount": telebirr_phone,
            "undiscountableAmount": "0",
            "disablePayChannels": "",
            "enablePayChannels": "",
            "operatorType": os.getenv("TELEBIRR_APP_ID", ""),
            "userClientIp": "127.0.0.1",
        }

        try:
            import requests
            url = f"{os.getenv('TELEBIRR_API_URL', '')}/payment/init"
            headers = {
                "Content-Type": "application/json",
                "operatorId": os.getenv("TELEBIRR_APP_ID", ""),
                "operatorSecret": os.getenv("TELEBIRR_APP_KEY", ""),
            }
            response = requests.post(url, json=payment_payload, headers=headers, timeout=15)

            result = response.json()

            return {
                "success": result.get("code") == "0",
                "payment_id": payment_id,
                "booking_id": booking_id,
                "telebirr_request_id": result.get("data", {}).get("outTradeNo", payment_id),
                "payment_url": result.get("data", {}).get("paymentUrl", ""),
                "qr_code": result.get("data", {}).get("qrCode", ""),
                "raw_response": result,
            }

        except Exception as e:
            return {
                "success": False,
                "payment_id": payment_id,
                "booking_id": booking_id,
                "error": str(e),
                "payment_url": "",
                "qr_code": "",
            }

    @staticmethod
    def initiate_refund(transaction_id: str, amount: float, reason: str = "") -> dict:
        try:
            import requests
            url = f"{os.getenv('TELEBIRR_API_URL', '')}/refund/init"
            headers = {
                "Content-Type": "application/json",
                "operatorId": os.getenv("TELEBIRR_APP_ID", ""),
                "operatorSecret": os.getenv("TELEBIRR_APP_KEY", ""),
            }
            payload = {
                "outTradeNo": transaction_id,
                "refundAmount": str(amount),
                "refundReason": reason or "User cancellation",
            }
            response = requests.post(url, json=payload, headers=headers, timeout=15)
            return response.json()
        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def verify_callback(data: dict) -> bool:
        return data.get("tradeState") == "SUCCESS" or data.get("trade_status") == "PAYMENT_SUCCESS"
