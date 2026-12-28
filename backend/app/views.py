from sqlalchemy import case, and_
from .models import Bed, Block, Claim, Floor, Note, Policy, Reservation, Room, User, now
from .core import (
    APIRouter,
    Depends,
    OK,
    TEMP,
    allow,
    cache_guard,
    current,
    db,
    find,
    func,
    inventory_cache,
    iso,
    person,
    profile,
    save,
    scope,
    select,
    staff,
)
from datetime import timedelta
from .groups import groups

router = APIRouter()


def inventory(s, u):
    # Students in the same category share an identical, anonymous floor summary.
    if u.role != "student":
        return aggregate(s, u)
    with cache_guard:
        if u.category not in inventory_cache:
            inventory_cache[u.category] = aggregate(s, u)
        return inventory_cache[u.category]


def aggregate(s, u):
    def total(cond):
        return func.sum(case((cond, 1), else_=0))

    q = (
        select(
            Block,
            Floor,
            func.count(func.distinct(Room.id)),
            func.count(Bed.id),
            total(Reservation.status == TEMP),
            total(Reservation.status == OK),
            total(Room.enabled & (Bed.number <= Room.capacity) & Claim.id.is_(None)),
            total(
                (Reservation.status == TEMP)
                & (Reservation.expires_at <= now() + timedelta(days=1))
            ),
            total((Reservation.status == TEMP) & Claim.verified_at.is_(None)),
        )
        .select_from(Block)
        .outerjoin(Floor, Floor.block == Block.id)
        .outerjoin(Room, Room.floor == Floor.id)
        .outerjoin(Bed, Bed.room == Room.id)
        .outerjoin(Claim, and_(Claim.bed == Bed.id, Claim.active == 1))
        .outerjoin(Reservation, Reservation.id == Claim.reservation)
        .where(scope(u))
        .group_by(Block.id, Floor.id)
        .order_by(Block.id, Floor.number)
    )
    blocks = {}
    for b, f, *nums in s.execute(q):
        row = blocks.setdefault(
            b.id, dict(id=b.id, name=b.name, category=b.category, floors=[])
        )
        stats = dict(
            zip(
                ("rooms", "total", "held", "confirmed", "free", "expiring", "pending"),
                map(int, nums),
            )
        )
        for k, n in stats.items():
            row[k] = row.get(k, 0) + n
        if f:
            row["floors"].append(dict(id=f.id, number=f.number, **stats))
    return list(blocks.values())


@router.get("/home")
def home(s=Depends(db), u=Depends(current)):
    notes = s.scalars(
        select(Note).filter_by(user=u.id).order_by(Note.id.desc()).limit(100)
    )
    result = dict(
        user=profile(u),
        blocks=inventory(s, u),
        policy=s.get(Policy, 1),
        notes=[
            dict(message=n.message, id=n.id, unread=n.unread, created=iso(n.created))
            for n in notes
        ],
        unread=s.scalar(select(func.count(Note.id)).filter_by(user=u.id, unread=True)),
    )
    if u.role == "student":
        result.update(groups(s, u), history=records(s, u))
    if u.role == "admin":
        result["breakdown"] = [
            dict(kind=k, status=st, count=n)
            for k, st, n in s.execute(
                select(Reservation.kind, Reservation.status, func.count()).group_by(
                    Reservation.kind, Reservation.status
                )
            )
        ]
    return result


@router.post("/read")
def read(s=Depends(db), u=Depends(current)):
    s.query(Note).filter_by(user=u.id, unread=True).update({"unread": False})
    save(s, u)


@router.get("/rooms/{floor}")
def layout(floor: int, s=Depends(db), u=Depends(current)):
    f = find(s, Floor, floor)
    allow(s, u, f.block)
    q = (
        select(Room, Bed, Reservation.status, User)
        .select_from(Room)
        .join(Bed, Bed.room == Room.id)
        .outerjoin(Claim, and_(Claim.bed == Bed.id, Claim.active == 1))
        .outerjoin(Reservation, Reservation.id == Claim.reservation)
        .outerjoin(User, User.id == Claim.user)
        .where(Room.floor == floor)
        .order_by(func.length(Room.number), Room.number, Bed.number)
    )
    rooms = {}
    for r, bed, st, v in s.execute(q):
        entry = rooms.setdefault(
            r.id,
            dict(
                id=r.id,
                number=r.number,
                enabled=r.enabled,
                capacity=r.capacity,
                seats=[],
            ),
        )
        entry["seats"].append(
            dict(
                number=bed.number,
                status=st
                or ("free" if r.enabled and bed.number <= r.capacity else "disabled"),
                student=person(v) if v and u.role != "student" else None,
            )
        )
    return list(rooms.values())


def records(
    s, u, block=0, floor=0, enrollment="", status="", room="", offset=0, limit=None
):
    q = (
        select(Reservation, Claim, User, Bed, Room, Floor, Block)
        .select_from(Reservation)
        .join(Claim, Claim.reservation == Reservation.id)
        .join(User, Claim.user == User.id)
        .join(Bed, Bed.id == Claim.bed)
        .join(Room, Room.id == Reservation.room)
        .join(Floor, Floor.id == Room.floor)
        .join(Block, Block.id == Floor.block)
    )
    if u.role == "student":
        q = q.where(User.id == u.id)
    else:
        q = q.where(scope(u))
    if block:
        q = q.where(Block.id == block)
    if floor:
        q = q.where(Floor.id == floor)
    if status:
        q = q.where(Reservation.status == status)
    if enrollment:
        q = q.where(User.enrollment == enrollment.strip())
    if room:
        q = q.where(Room.number == room.strip())
    q = q.order_by(Reservation.id.desc(), Claim.id).offset(max(0, offset)).limit(limit)
    return [
        dict(
            id=r.id,
            claim=c.id,
            kind=r.kind,
            name=v.name,
            enrollment=v.enrollment,
            block=b.name,
            floor=f.number,
            room=x.number,
            seat=bed.number,
            status=r.status,
            booked=iso(r.reserved_at),
            expires=iso(r.expires_at),
            verified=iso(c.verified_at),
            confirmed=iso(r.confirmed_at),
            reason=r.reason,
        )
        for r, c, v, bed, x, f, b in s.execute(q)
    ]


@router.get("/records")
def get_records(
    block: int = 0,
    floor: int = 0,
    enrollment: str = "",
    status: str = "",
    room: str = "",
    offset: int = 0,
    s=Depends(db),
    u=Depends(staff),
):
    return records(s, u, block, floor, enrollment, status, room, offset, 100)
