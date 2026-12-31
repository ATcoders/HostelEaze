from .models import (
    Assignment,
    Audit,
    Bed,
    Block,
    Claim,
    Floor,
    Policy,
    Reservation,
    Room,
    User,
)
from .core import (
    APIRouter,
    Depends,
    OK,
    TEMP,
    active,
    admin,
    changed,
    check,
    db,
    find,
    hasher,
    DEV,
    iso,
    member,
    profile,
    save,
    select,
)
from pydantic import BaseModel, Field
from typing import Literal
from pydantic import EmailStr

router = APIRouter(prefix="/admin", dependencies=[Depends(admin)])
Category = Literal["boys", "girls"]


class Structure(BaseModel):
    kind: Literal["block", "floor", "room"]
    id: int = 0
    parent: int = 0
    name: str = Field(default="", max_length=20, pattern=r"^[A-Za-z0-9_-]*$")
    category: Category = "boys"
    enabled: bool = True
    capacity: Literal[1, 2, 3] = 3
    remove: bool = False


@router.post("/structure")
def structure(p: Structure, s=Depends(db), u=Depends(admin)):
    model = {"block": Block, "floor": Floor, "room": Room}[p.kind]
    x = find(s, model, p.id) if p.id else model()
    check(p.name or p.remove, "Enter a name or number")
    if p.remove:
        check(p.id and model == Floor, "Only empty floors can be removed")
        room_ids = select(Room.id).filter_by(floor=x.id)
        check(
            not s.scalar(select(Reservation.id).where(Reservation.room.in_(room_ids))),
            "Floor contains reservation history. Disable the rooms instead.",
        )
        s.query(Bed).filter(Bed.room.in_(room_ids)).delete(synchronize_session=False)
        s.query(Room).filter_by(floor=x.id).delete(synchronize_session=False)
        bid = x.block
        s.delete(x)
    elif model == Block:
        if p.id and p.category != x.category:
            check(
                not s.scalar(
                    select(Reservation.id)
                    .join(Room, Room.id == Reservation.room)
                    .join(Floor, Floor.id == Room.floor)
                    .where(Floor.block == x.id, Reservation.status.in_([TEMP, OK]))
                ),
                "Block has active occupants",
            )
        x.name = p.name.upper()
        x.category = p.category
        s.add(x)
        s.flush()
        bid = x.id
    elif model == Floor:
        check(p.name.isdigit() and 1 <= int(p.name) <= 999, "Use floor 1–999")
        if not p.id:
            x.block = find(s, Block, p.parent).id
        x.number = int(p.name)
        bid = x.block
        s.add(x)
    else:
        if not p.id:
            x.floor = find(s, Floor, p.parent).id
        if p.id and not p.enabled:
            check(
                not s.scalar(
                    select(Reservation.id).where(
                        Reservation.room == x.id, Reservation.status.in_([TEMP, OK])
                    )
                ),
                "Room has active occupants",
            )
        if p.id and p.capacity < x.capacity:
            check(
                not s.scalar(
                    select(Claim.id)
                    .join(Bed, Bed.id == Claim.bed)
                    .where(Bed.room == x.id, Bed.number > p.capacity, Claim.active == 1)
                ),
                "Cannot disable a claimed seat",
            )
        x.capacity = p.capacity
        x.number = p.name
        x.enabled = p.enabled
        s.add(x)
        s.flush()
        bid = s.get(Floor, x.floor).block
        if not p.id:
            s.add_all([Bed(room=x.id, number=i) for i in (1, 2, 3)])
    changed(s, bid)
    save(s, u, f"Inventory {p.model_dump()}")


class Directory(BaseModel):
    id: int = 0
    name: str = Field(min_length=2, max_length=80, pattern=r"^[\w .'-]+$")
    email: EmailStr
    enrollment: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")
    category: Category
    enabled: bool = True


def update_student(s, p):
    v = find(s, User, p.id) if p.id else User(role="student")
    check(v.role == "student", "Invalid student")
    if p.id:
        if v.category != p.category or not p.enabled:
            check(
                not active(s, v.id) and not member(s, v.id),
                "Release membership or allocation first",
            )
        if v.email != p.email.lower():
            v.password = None
            v.otp = None
            v.microsoft_oid = None
        v.version += 1
    v.name = p.name
    v.enrollment = p.enrollment.upper()
    v.category = p.category
    v.email = p.email.lower()
    v.enabled = p.enabled
    s.add(v)
    s.flush()
    return v


@router.post("/students")
def student_save(p: Directory, s=Depends(db), u=Depends(admin)):
    v = update_student(s, p)
    save(s, u, f"Student updated {v.id}")


class Warden(BaseModel):
    id: int = 0
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    enabled: bool = True
    blocks: list[int]
    manual: bool = True
    cancel: bool = True
    password: str = Field(default="", max_length=128)


@router.post("/wardens")
def warden_save(p: Warden, s=Depends(db), u=Depends(admin)):
    v = find(s, User, p.id) if p.id else User(role="warden", version=0)
    check(v.role == "warden", "Invalid warden")
    if p.password:
        check(DEV, "Password accounts are only available in development")
        check(len(p.password) >= 12, "Use at least 12 characters")
        v.password = hasher.hash(p.password)
    elif not p.id and DEV:
        check(False, "Set a development password for the new warden")
    v.version += 1
    if p.id and v.email != p.email.lower():
        v.microsoft_oid = None
    v.enabled = p.enabled
    v.name = p.name
    v.email = p.email.lower()
    s.add(v)
    s.flush()
    s.query(Assignment).filter_by(user=v.id).delete()
    for bid in set(p.blocks):
        s.add(Assignment(user=v.id, block=bid, manual=p.manual, cancel=p.cancel))
    save(s, u, f"Warden {v.id} blocks {p.blocks}"[:490])


@router.get("/people")
def people(
    role: Literal["student", "warden"], q: str = "", offset: int = 0, s=Depends(db)
):
    users = s.scalars(
        select(User)
        .where(
            User.role == role,
            (
                User.name.contains(q)
                | User.enrollment.contains(q)
                | User.email.contains(q)
            ),
        )
        .order_by(User.id)
        .offset(max(offset, 0))
        .limit(100)
    )
    out = []
    for v in users:
        row = profile(v)
        if role == "warden":
            a = list(s.scalars(select(Assignment).filter_by(user=v.id)))
            row.update(
                blocks=[x.block for x in a],
                manual=all(x.manual for x in a),
                cancel=all(x.cancel for x in a),
            )
        out.append(row)
    return out


class Settings(BaseModel):
    booking: bool
    partial: bool


@router.post("/policy")
def policy(p: Settings, s=Depends(db), u=Depends(admin)):
    x = s.get(Policy, 1)
    x.booking = p.booking
    x.partial = p.partial
    save(s, u, f"Policy {p.model_dump()}")


@router.get("/audit")
def logs(offset: int = 0, s=Depends(db)):
    return [
        dict(id=x.id, actor=x.actor, action=x.action, created=iso(x.created))
        for x in s.scalars(
            select(Audit).order_by(Audit.id.desc()).offset(max(offset, 0)).limit(100)
        )
    ]
