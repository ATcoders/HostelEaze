"""Operator-only migration for the existing seeded administrator email.

Use on the secured backend host with approved university IT authorization.
This script NEVER creates new admins or changes the admin's role.
Example: python set_admin_email.py admin@university.edu
"""
import sys
from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select
from app.core import Session
from app.models import User

if len(sys.argv) != 2:
    raise SystemExit("Usage: python set_admin_email.py VERIFIED_ADMIN_EMAIL")
try:
    new_email = str(TypeAdapter(EmailStr).validate_python(sys.argv[1])).lower()
except ValidationError as e:
    raise SystemExit("Invalid email address") from e

with Session.begin() as session:
    admin = session.scalar(select(User).where(User.role == "admin").with_for_update())
    if not admin:
        raise SystemExit("No administrator record found. Follow the setup guide.")
    existing = session.scalar(select(User.id).where(User.email == new_email, User.id != admin.id))
    if existing:
        raise SystemExit("This institutional email is already assigned to another account.")
    print(f"Current admin: {admin.email}; requested verified address: {new_email}")
    if input("Type the full new email to authorize this change: ").strip().lower() != new_email:
        raise SystemExit("Cancelled: identity not confirmed")
    admin.email = new_email
    admin.microsoft_oid = None
    admin.version = (admin.version or 0) + 1
    print("Administrator email updated. Existing sessions invalidated. Sign in using Microsoft.")
