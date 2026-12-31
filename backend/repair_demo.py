"""Repair missing DEV accounts without deleting existing reservations or changing identities.

Run from backend with DEV_MODE=true and a demo-mode database:
    .venv\Scripts\python repair_demo.py
To intentionally reset only known demo account passwords:
    .venv\Scripts\python repair_demo.py --reset-demo-passwords
"""
import sys
from sqlalchemy import select
from app.core import DEV, Session, hasher, env
from app.models import User, Assignment, Block, Policy

if not DEV:
    raise SystemExit("Refusing to modify non-development environment.")
reset = "--reset-demo-passwords" in sys.argv
password = "CampusDemo!26"
accounts = [
    ("admin@campus.edu", "Campus Admin", "admin", None, None),
    ("warden@campus.edu", "Meera Joshi", "warden", None, None),
]
names = ["Aarav Sharma", "Kabir Singh", "Vikram Rao", "Isha Patel",
         "Dev Kumar", "Neel Shah", "Anika Roy", "Rohan Jain"]
for idx, name in enumerate(names, 1):
    accounts.append((f"s{idx}@campus.edu", name, "student",
                     f"UNI00{idx}", "girls" if idx in (4, 7) else "boys"))

with Session.begin() as s:
    policy = s.get(Policy, 1)
    if not policy or not policy.demo:
        raise SystemExit("Demo database policy missing or not marked as demo. Refusing changes.")
    for email, name, role, enrollment, category in accounts:
        row = s.scalar(select(User).where(User.email == email).with_for_update())
        if row and (row.role != role or (enrollment and row.enrollment != enrollment)):
            raise SystemExit(f"Existing {email} has a different role or enrollment; manual review required.")
        if not row:
            row = User(email=email, name=name, role=role, enrollment=enrollment,
                       category=category, password=None)
            s.add(row)
            print("Created:", email)
        # UNI008 remains deliberately unregistered unless resetting for the demo.
        if reset or (row.password is None and email != "s8@campus.edu"):
            row.password = hasher.hash(password)
            row.version = (row.version or 0) + 1
            print("Set demo password:", email)
        s.flush()
        if role == "warden":
            for block in s.scalars(select(Block).where(Block.name.in_(["C1", "C2"]))):
                if not s.scalar(select(Assignment.id).where(Assignment.user == row.id, Assignment.block == block.id)):
                    s.add(Assignment(user=row.id, block=block.id))
    print("Finished. Password for demo accounts:", password)
    if not reset:
        print("Existing passwords were preserved. Use --reset-demo-passwords if an existing account still rejects login.")
