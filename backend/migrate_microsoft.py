"""Idempotent, non-destructive schema upgrade for existing HostelEase databases.

Run from backend directory with .env configured:
    .venv\Scripts\python migrate_microsoft.py

Back up the database before schema changes. Never runs automatically on server boot.
"""
from sqlalchemy import inspect, text
from app.core import engine

inspector = inspect(engine)
if "users" not in inspector.get_table_names():
    raise SystemExit("No users table. Initialize the database with seed.py first.")
columns = {c["name"] for c in inspector.get_columns("users")}
if "microsoft_oid" not in columns:
    with engine.begin() as connection:
        connection.execute(text(
            "ALTER TABLE users ADD COLUMN microsoft_oid VARCHAR(36) NULL UNIQUE"
        ))
    print("Added users.microsoft_oid (unique, nullable).")
else:
    indexes = inspector.get_indexes("users") + inspector.get_unique_constraints("users")
    if not any("microsoft_oid" in (index.get("column_names") or []) and index.get("unique", True) for index in indexes):
        with engine.begin() as connection:
            connection.execute(text("CREATE UNIQUE INDEX uq_users_microsoft_oid ON users (microsoft_oid)"))
        print("Added unique Microsoft object ID index.")
    else:
        print("Microsoft schema already up to date.")
print("Migration finished. Existing users and reservations are preserved.")
