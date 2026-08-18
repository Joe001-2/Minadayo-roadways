import unittest
import sys
import os

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.fayda_service import FaydaVerificationService, validate_verhoeff_checksum, generate_verhoeff_checksum

class TestFaydaVerification(unittest.TestCase):
    def test_verhoeff_checksum(self):
        base_11_digits = "12345678901"
        check_digit = generate_verhoeff_checksum(base_11_digits)
        full_12_digits = base_11_digits + str(check_digit)
        self.assertTrue(validate_verhoeff_checksum(full_12_digits))

    def test_fayda_fin_format_validation(self):
        valid, msg = FaydaVerificationService.validate_fayda_format("4582 9183 0192")
        self.assertTrue(valid)

        valid_fan, _ = FaydaVerificationService.validate_fayda_format("4582918301925678")
        self.assertTrue(valid_fan)

        invalid_len, msg = FaydaVerificationService.validate_fayda_format("12345678")
        self.assertFalse(invalid_len)

        invalid_identical, _ = FaydaVerificationService.validate_fayda_format("111111111111")
        self.assertFalse(invalid_identical)

        invalid_empty, _ = FaydaVerificationService.validate_fayda_format("")
        self.assertFalse(invalid_empty)

    def test_fayda_clean_fin(self):
        self.assertEqual(FaydaVerificationService.clean_fin(" 1234-5678-9012 "), "123456789012")
        self.assertEqual(FaydaVerificationService.clean_fin("FIN: 9988 7766 5544"), "998877665544")

if __name__ == "__main__":
    unittest.main()
