from datetime import datetime, timezone
from sqlalchemy import (
    Column as C,
    Integer as I,
    String as S,
    Boolean as B,
    ForeignKey,
    DateTime as D,
    UniqueConstraint as Unique,
    CheckConstraint as Check,
    Index,
)
from sqlalchemy.orm import DeclarativeBase


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


class Base(DeclarativeBase):
    pass


def pk():
    return C(I, primary_key=True)


def fk(table, nullable=False, unique=False):
    return C(I, ForeignKey(table + ".id"), index=True, nullable=nullable, unique=unique)


def label(n=80):
    return C(S(n), nullable=False)


def flag(value=True):
    return C(B, default=value, nullable=False)


class User(Base):
    __tablename__ = "users"
    id = pk()
    email = C(S(254), unique=True, nullable=False)
    name = label()
    role = label(10)
    password = C(S(255))
    microsoft_oid = C(S(36), unique=True, nullable=True)
    enabled = flag()
    version = C(I, default=0)
    enrollment = C(S(40), unique=True)
    category = C(S(8))
    otp = C(S(128))
    until = C(D)
    tries = C(I, default=0)
    __table_args__ = (
        Check("role in ('student','warden','admin')"),
        Check("role!='student' or (enrollment is not null and category is not null)"),
    )


class Block(Base):
    __tablename__ = "blocks"
    id = pk()
    name = C(S(40), unique=True, nullable=False)
    category = label(8)


class Assignment(Base):
    __tablename__ = "assignments"
    id = pk()
    user = fk("users")
    block = fk("blocks")
    cancel = flag()
    manual = flag()
    __table_args__ = (Unique("user", "block"),)


class Floor(Base):
    __tablename__ = "floors"
    id = pk()
    block = fk("blocks")
    number = C(I, nullable=False)
    __table_args__ = (Unique("block", "number"),)


class Room(Base):
    __tablename__ = "rooms"
    id = pk()
    floor = fk("floors")
    number = label(20)
    enabled = flag()
    capacity = C(I, nullable=False, default=3)
    __table_args__ = (
        Unique("floor", "number"),
        Check("capacity between 1 and 3"),
    )


class Bed(Base):
    __tablename__ = "beds"
    id = pk()
    room = fk("rooms")
    number = C(I, nullable=False)
    __table_args__ = (Unique("room", "number"), Check("number between 1 and 3"))


class Team(Base):
    __tablename__ = "teams"
    id = pk()
    creator = fk("users")
    state = label(12)


class Member(Base):
    __tablename__ = "members"
    id = pk()
    team = fk("teams")
    user = fk("users", unique=True)


class Invite(Base):
    __tablename__ = "invitations"
    id = pk()
    team = fk("teams")
    user = fk("users")
    state = label(12)


class Reservation(Base):
    __tablename__ = "reservations"
    id = pk()
    room = fk("rooms")
    team = fk("teams", True, True)
    kind = label(12)
    status = label(30)
    reserved_at = C(D, default=now, nullable=False)
    expires_at = C(D)
    confirmed_at = C(D)
    reason = C(S(250))
    reminded = flag(False)
    __table_args__ = (
        Index("ix_due", "status", "expires_at"),
        Check("status in ('TEMPORARILY_RESERVED','CONFIRMED','EXPIRED','CANCELLED')"),
        Check(
            "(kind='group' and team is not null) or (kind='individual' and team is null)"
        ),
        Check("status!='TEMPORARILY_RESERVED' or expires_at is not null"),
    )


class Claim(Base):
    __tablename__ = "reservation_beds"
    id = pk()
    reservation = fk("reservations")
    user = fk("users")
    bed = fk("beds")
    active = C(I, default=1)
    verified_by = fk("users", True)
    verified_at = C(D)
    __table_args__ = (
        Unique("user", "active"),
        Unique("bed", "active"),
        Unique("reservation", "user"),
        Unique("reservation", "bed"),
        Check("active=1 or active is null"),
    )


class Note(Base):
    __tablename__ = "notifications"
    id = pk()
    user = fk("users")
    message = label(500)
    created = C(D, default=now)
    unread = flag()


class Audit(Base):
    __tablename__ = "audit_logs"
    id = pk()
    actor = fk("users", True)
    action = label(500)
    created = C(D, default=now)


class Policy(Base):
    __tablename__ = "policies"
    id = pk()
    booking = flag()
    partial = flag(False)
    demo = flag(False)
