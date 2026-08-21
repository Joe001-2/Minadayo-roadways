from fastapi import APIRouter, HTTPException, status, Depends
from typing import Optional
from app.models import ReceiptSubmission, ReceiptVerificationResponse
from app.services.receipt_service import ReceiptService
from app.auth import require_admin, get_current_user

router = APIRouter(prefix="/receipts", tags=["Receipts"])


@router.post("/submit")
async def submit_receipt(
    ride_id: str,
    submission: ReceiptSubmission,
    telegram_id: Optional[str] = None,
    session: dict = Depends(get_current_user)
):
    """Submit payment receipt for verification (Authenticated user)."""
    try:
        user_id = session["user_id"]
        receipt = ReceiptService.submit_receipt(ride_id, user_id, submission)
        return {
            "success": True, 
            "message": "Receipt submitted successfully",
            "receipt_id": receipt.get("receipt_id")
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{receipt_id}")
async def get_receipt_details(receipt_id: str, session: dict = Depends(get_current_user)):
    """Get receipt details (Owner or Admin)."""
    try:
        from app.firebase_db import get_receipt
        receipt = get_receipt(receipt_id)
        if not receipt:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found")

        is_admin = session.get("role") in ["admin", "superadmin"]
        if not is_admin and str(receipt.get("user_id") or receipt.get("telegram_id", "")) not in (session.get("user_id"), session.get("telegram_id"), session.get("uid")):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: You do not own this receipt.")

        return receipt
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{receipt_id}/verify")
async def verify_receipt(receipt_id: str, verified: bool, notes: str = "", admin_id: str = Depends(require_admin)):
    """Verify receipt (Authenticated admin only)"""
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
async def get_ride_receipts(ride_id: str, admin_id: str = Depends(require_admin)):
    """Get all receipts for a ride (Admin only)."""
    try:
        receipts = ReceiptService.get_ride_receipts(ride_id)
        return {"success": True, "receipts": receipts, "count": len(receipts)}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{receipt_id}/digital")
async def get_digital_receipt(
    receipt_id: str,
    ride_id: str,
    telegram_id: Optional[str] = None,
    session: dict = Depends(get_current_user)
):
    """Generate digital receipt to show driver (Owner or Admin only)."""
    try:
        user_id = session["user_id"]
        digital_receipt = ReceiptService.generate_digital_receipt(receipt_id, ride_id, user_id)
        if not digital_receipt:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Receipt not found")
        return {"success": True, "receipt": digital_receipt}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
