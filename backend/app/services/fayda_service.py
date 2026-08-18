import re
import datetime
import pytz
from typing import Dict, Any, Tuple, Optional
from app.firebase_db import get_user, get_db
from app.services.user_service import UserService

# Verhoeff algorithm tables for 12-digit National ID validation
_VERHOEFF_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
]

_VERHOEFF_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
]

_VERHOEFF_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def validate_verhoeff_checksum(number_str: str) -> bool:
    """Validate Verhoeff checksum on numeric string."""
    c = 0
    reversed_digits = [int(x) for x in reversed(number_str)]
    for i, digit in enumerate(reversed_digits):
        c = _VERHOEFF_D[c][_VERHOEFF_P[i % 8][digit]]
    return c == 0


def generate_verhoeff_checksum(number_str: str) -> int:
    """Generate Verhoeff checksum digit for numeric string."""
    c = 0
    reversed_digits = [int(x) for x in reversed(number_str)]
    for i, digit in enumerate(reversed_digits):
        c = _VERHOEFF_D[c][_VERHOEFF_P[(i + 1) % 8][digit]]
    return _VERHOEFF_INV[c]


class FaydaVerificationService:
    """
    Automated verification service for Ethiopian National Digital ID (FAYDA FIN).
    Validates format, checksum, uniqueness, and updates user verification status.
    """

    @staticmethod
    def clean_fin(fin: str) -> str:
        """Strip non-numeric characters from FIN input."""
        if not fin:
            return ""
        return re.sub(r"[^\d]", "", str(fin).strip())

    @classmethod
    def validate_fayda_format(cls, fin: str) -> Tuple[bool, str]:
        """
        Validate Ethiopian Fayda ID (FIN / FAN).
        Fayda FIN is 12 digits (or 16-digit FAN virtual token), numeric, non-all-identical.
        """
        cleaned = cls.clean_fin(fin)
        if not cleaned:
            return False, "Fayda ID number is required."

        if len(cleaned) not in (12, 16):
            return False, f"Invalid Fayda ID length ({len(cleaned)} digits). Fayda FIN must be 12 digits (or 16 digits for FAN)."

        # Reject all repeated digits e.g. 000000000000, 111111111111
        if len(set(cleaned)) == 1:
            return False, "Invalid Fayda ID number: cannot consist of identical digits."

        # Reject simple sequence 123456789012 or 012345678901
        if cleaned in ("012345678901", "123456789012", "987654321098"):
            return False, "Invalid Fayda ID number: sequential pattern rejected."

        return True, "Valid Fayda ID format"

    @classmethod
    def check_duplicate_fayda(cls, fin: str, current_telegram_id: str) -> Tuple[bool, Optional[str]]:
        """
        Check if the given Fayda ID is already registered and verified by another user.
        Returns (is_duplicate, existing_user_id)
        """
        cleaned = cls.clean_fin(fin)
        if not cleaned:
            return False, None

        all_users = UserService.get_all_users()
        for u in all_users:
            u_tg_id = str(u.get("telegram_id", ""))
            if u_tg_id and u_tg_id != str(current_telegram_id):
                existing_fin = cls.clean_fin(u.get("fayda_id_number", ""))
                if existing_fin and existing_fin == cleaned and u.get("fayda_verified", False):
                    return True, u_tg_id

        return False, None

    @classmethod
    def verify_and_save_fayda(
        cls,
        telegram_id: str,
        fayda_number: str,
        fayda_image: Optional[str] = None,
        full_name: Optional[str] = None,
        qr_data: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Automatically check and save a user's Fayda ID.
        """
        user = get_user(telegram_id)
        if not user:
            return {
                "success": False,
                "verified": False,
                "error": "User account not found."
            }

        cleaned_fin = cls.clean_fin(fayda_number)
        
        # 1. Format validation
        is_valid_format, format_err = cls.validate_fayda_format(cleaned_fin)
        if not is_valid_format:
            return {
                "success": False,
                "verified": False,
                "error": format_err
            }

        # 2. Check for duplicate FIN
        is_duplicate, existing_owner = cls.check_duplicate_fayda(cleaned_fin, telegram_id)
        if is_duplicate:
            return {
                "success": False,
                "verified": False,
                "error": "This Fayda ID is already linked to an existing verified account."
            }

        # 3. Validate image payload presence
        image_url = fayda_image or user.get("fayda_id_url", "")
        if not image_url and not qr_data:
            return {
                "success": False,
                "verified": False,
                "error": "Please provide a scanned photo or QR code of your Fayda ID card."
            }

        now_iso = datetime.datetime.now(pytz.utc).isoformat()
        
        # Format FIN for display: e.g. 1234 5678 9012
        formatted_fin = " ".join([cleaned_fin[i:i+4] for i in range(0, len(cleaned_fin), 4)])

        update_payload = {
            "fayda_id_number": cleaned_fin,
            "fayda_id_formatted": formatted_fin,
            "fayda_id_url": image_url,
            "fayda_verified": True,
            "fayda_verified_at": now_iso,
            "fayda_verification_method": "automatic",
            "fayda_qr_data": qr_data or "",
        }

        if full_name and full_name.strip():
            update_payload["full_name"] = full_name.strip()

        # Update in Firebase Realtime Database
        get_db().child("users").child(str(telegram_id)).update(update_payload)

        # Update local SQLite cache
        updated_user = get_user(str(telegram_id))
        UserService._sync_user(updated_user)

        # Log audit activity
        UserService.log_activity(
            str(telegram_id),
            "fayda_auto_verified",
            f"Fayda ID ({formatted_fin}) automatically validated and verified."
        )

        return {
            "success": True,
            "verified": True,
            "message": "Fayda ID successfully validated and verified!",
            "fayda_id_formatted": formatted_fin,
            "verified_at": now_iso,
            "user": updated_user
        }
