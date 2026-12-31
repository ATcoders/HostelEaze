"""Safety tests that do not require a live Entra tenant or database connection."""
import os
import unittest
from unittest.mock import patch
from urllib.parse import urlparse, parse_qs

os.environ.setdefault("DEV_MODE", "true")
os.environ.setdefault("JWT_SECRET", "x" * 48)
os.environ.setdefault("ORIGIN", "http://localhost:5173")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://hostel:unused@127.0.0.1/hostelease")
from app.microsoft import validate_claims, start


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

    def test_start_uses_tenant_endpoint_pkce_and_http_only_state(self):
        with patch("app.microsoft.settings_valid", return_value=True), \
             patch("app.microsoft.TENANT", self.TENANT), \
             patch("app.microsoft.CLIENT", "33333333-3333-4333-8333-333333333333"), \
             patch("app.microsoft.REDIRECT", "http://localhost:5173/api/auth/microsoft/callback"):
            response = start()
        target = urlparse(response.headers["location"])
        params = parse_qs(target.query)
        self.assertEqual(target.hostname, "login.microsoftonline.com")
        self.assertIn(self.TENANT, target.path)
        self.assertEqual(params["response_type"], ["code"])
        self.assertEqual(params["code_challenge_method"], ["S256"])
        self.assertEqual(params["scope"], ["openid profile email"])
        self.assertTrue(params["state"][0])
        self.assertTrue(params["nonce"][0])
        self.assertIn("httponly", response.headers["set-cookie"].lower())
        self.assertIn("samesite=lax", response.headers["set-cookie"].lower())

    def test_rejects_missing_identity(self):
        from unittest.mock import patch
        with patch("app.microsoft.TENANT", self.TENANT):
            data = self.claims()
            data.pop("oid")
            with self.assertRaises(ValueError):
                validate_claims(data, "nonce-value")


if __name__ == "__main__":
    unittest.main()
