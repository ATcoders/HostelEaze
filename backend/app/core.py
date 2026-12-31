import os, threading, queue
from dotenv import load_dotenv
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from fastapi import Depends, HTTPException, Request, APIRouter
from argon2 import PasswordHasher
import jwt
from .models import (
    Assignment,
    Audit,
    Block,
    Claim,
    Floor,
    Member,
    Note,
    Policy,
    Room,
    User,
)

load_dotenv()
env = os.getenv
DEV = env("DEV_MODE") == "true"
SECRET = env("JWT_SECRET", "")
ORIGIN = env("ORIGIN", "").rstrip("/")
if len(SECRET) < 40 or not ORIGIN or (not DEV and not ORIGIN.startswith("https://")):
    raise RuntimeError("Set JWT_SECRET and ORIGIN in .env")
engine = create_engine(
    env("DATABASE_URL"),
    pool_pre_ping=True,
    isolation_level="READ COMMITTED",
    hide_parameters=True,
)
Session = sessionmaker(engine, expire_on_commit=False)
hasher = PasswordHasher()
events = queue.SimpleQueue()
inventory_cache = {}
cache_guard = threading.Lock()
TEMP = "TEMPORARILY_RESERVED"
OK = "CONFIRMED"


def check(condition, msg="Not permitted", code=409):
    if not condition:
        raise HTTPException(code, msg)


def lock(s):
    return s.scalar(select(Policy).where(Policy.id == 1).with_for_update())


def db(request: Request):
    with Session() as s:
        if request.method != "GET" and not request.url.path.startswith("/api/auth/"):
            lock(s)
        yield s


def audit(s, u, msg):
    s.add(Audit(actor=u.id if u else None, action=msg))


def notify(s, uid, msg):
    s.add(Note(user=uid, message=msg))
    s.info.setdefault("users", set()).add(uid)


def changed(s, block):
    s.info.setdefault("blocks", set()).add(block)


def save(s, u, msg=None):
    if msg:
        audit(s, u, msg)
    s.commit()
    if s.info.get("blocks"):
        with cache_guard:
            inventory_cache.clear()
    if s.info:
        events.put(s.info.copy())


def identity(s, token):
    try:
        data = jwt.decode(
            token,
            SECRET,
            algorithms=["HS256"],
            options={"require": ["exp", "sub", "v"]},
        )
        u = s.get(User, int(data["sub"]))
        if u and u.enabled and u.version == data["v"]:
            return u
    except jwt.InvalidTokenError:
        pass


def current(request: Request, s=Depends(db)):
    u = identity(s, request.cookies.get("session", ""))
    check(u, "Sign in again", 401)
    return u


def staff(u=Depends(current)):
    check(u.role in ("warden", "admin"), "Staff only", 403)
    return u


def admin(u=Depends(current)):
    check(u.role == "admin", "Administrator only", 403)
    return u


def student(u=Depends(current)):
    check(u.role == "student", "Students only", 403)
    return u


def scope(u):
    if u.role == "student":
        return Block.category == u.category
    if u.role == "warden":
        return Block.id.in_(select(Assignment.block).where(Assignment.user == u.id))
    return True


def allow(s, u, bid, permission=None):
    check(
        s.scalar(select(Block.id).where(Block.id == bid, scope(u))),
        "Outside assigned blocks",
        403,
    )
    if permission and u.role == "warden":
        check(
            s.scalar(
                select(getattr(Assignment, permission)).where(
                    Assignment.user == u.id, Assignment.block == bid
                )
            ),
            "Permission denied",
            403,
        )


def find(s, model, id):
    obj = s.get(model, id)
    check(obj, "Record not found", 404)
    return obj


def place(s, rid):
    r = find(s, Room, rid)
    f = find(s, Floor, r.floor)
    return r, f, find(s, Block, f.block)


def person(u):
    return dict(id=u.id, name=u.name, enrollment=u.enrollment)


def profile(u):
    return dict(
        **person(u),
        email=u.email,
        category=u.category,
        role=u.role,
        enabled=u.enabled,
        registered=bool(u.password or u.microsoft_oid)
    )


def iso(t):
    return t.isoformat() + "Z" if t else None


def active(s, uid):
    return s.scalar(select(Claim).filter_by(user=uid, active=1))


def member(s, uid):
    return s.scalar(select(Member).filter_by(user=uid))
