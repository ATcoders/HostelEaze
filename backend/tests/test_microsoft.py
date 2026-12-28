"""Safety tests that do not require a live Entra tenant or database connection."""
import os
import unittest

os.environ.setdefault("DEV_MODE", "true")
os.environ.setdefault("JWT_SECRET", "x" * 48)
os.environ.setdefault("ORIGIN", "http://localhost:5173")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://hostel:unused@127.0.0.1/hostelease")
from app.microsoft import validate_claims


class MicrosoftClaimsTests(unittest.TestCase):
    OID = "22222222-2222-4222-8222-222222222222"
    TENANT = "11111111-1111-4111-8111-111111111111"

    def claims(self):
        return dict(nonce="nonce-value", tid=self.TENANT, oid=self.OID, preferred_username="student@college.edu")

    def test_requires_configured_tenant(self):
        from unittest.mock import patch
        with patch("app.microsoft.TENANT", self.TENANT):
            self.assertEqual(validate_claims(self.claims(), "nonce-value"),
                             (self.OID, "student@college.edu"))

    def test_rejects_nonce_mismatch(self):
        from unittest.mock import patch
        with patch("app.microsoft.TENANT", self.TENANT):
            with self.assertRaises(ValueError):
                validate_claims(self.claims(), "wrong-nonce")

    def test_rejects_foreign_tenant(self):
        from unittest.mock import patch
        with patch("app.microsoft.TENANT", "99999999-9999-4999-8999-999999999999"):
            with self.assertRaises(ValueError):
                validate_claims(self.claims(), "nonce-value")

    def test_rejects_missing_identity(self):
        from unittest.mock import patch
        with patch("app.microsoft.TENANT", self.TENANT):
            data = self.claims()
            data.pop("oid")
            with self.assertRaises(ValueError):
                validate_claims(data, "nonce-value")


if __name__ == "__main__":
    unittest.main()
