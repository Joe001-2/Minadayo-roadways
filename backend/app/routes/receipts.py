from fastapi import APIRouter, HTTPException, status, Depends
from app.models import ReceiptSubmission, ReceiptVerificationResponse
from app.services.receipt_service import ReceiptService
from app.auth import require_admin

router = APIRouter(prefix="/receipts", tags=["Receipts"])

@router.post("/submit")
async def submit_receipt(ride_id: str, telegram_id: str, submission: ReceiptSubmission):
    """Submit payment receipt for verification"""
    try:
        receipt = ReceiptService.submit_receipt(ride_id, telegram_id, submission)
        return {
            "success": True, 
            "message": "Receipt submitted successfully",
            "receipt_id": receipt.get("receipt_id")
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/{receipt_id}")
async def get_receipt_details(receipt_id: str):
    """Get receipt details"""
    try:
        from app.firebase_db import get_receipt
        receipt = get_receipt(receipt_id)
        if not receipt:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found")
        return receipt
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/{receipt_id}/verify")
async def verify_receipt(receipt_id: str, verified: bool, notes: str = "", admin_id: str = Depends(require_admin)):
    """Verify receipt (authenticated admin only)"""
    try:
        success = ReceiptService.verify_receipt(receipt_id, verified, notes)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found")
        return {"success": True, "message": "Receipt verified"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/ride/{ride_id}/all")
async def get_ride_receipts(ride_id: str):
    """Get all receipts for a ride"""
    try:
        receipts = ReceiptService.get_ride_receipts(ride_id)
        return {"success": True, "receipts": receipts, "count": len(receipts)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/{receipt_id}/digital")
async def get_digital_receipt(receipt_id: str, ride_id: str, telegram_id: str):
    """Generate digital receipt to show driver"""
    try:
        digital_receipt = ReceiptService.generate_digital_receipt(receipt_id, ride_id, telegram_id)
        if not digital_receipt:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found")
        return {"success": True, "receipt": digital_receipt}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
