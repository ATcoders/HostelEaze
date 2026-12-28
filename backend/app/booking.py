from datetime import timedelta
from .models import Assignment, Bed, Claim, Policy, Reservation, Team, now
from .core import (
    APIRouter,
    Depends,
    OK,
    Session,
    TEMP,
    active,
    allow,
    audit,
    changed,
    check,
    current,
    db,
    find,
    iso,
    lock,
    member,
    notify,
    place,
    save,
    select,
)
from pydantic import BaseModel, Field
from typing import Literal
from .groups import dissolve, lookup, members

router = APIRouter()


def wardens(s, bid, msg):
    for uid in s.scalars(select(Assignment.user).filter_by(block=bid)):
        notify(s, uid, msg)


def claims(s, r):
    return list(s.scalars(select(Claim).filter_by(reservation=r.id)))


def close(s, r, status, reason):
    r.status = status
    r.reason = reason
    room, f, b = place(s, r.room)
    for c in claims(s, r):
        c.active = None
        notify(
            s,
            c.user,
            f"{b.name} · {room.number} reservation {status.lower()}. {reason}",
        )
    if r.team:
        dissolve(s, find(s, Team, r.team))
    changed(s, b.id)


def sweep():
    with Session() as s:
        lock(s)
        stamp = now()
        due = (
            select(Reservation)
            .where(
                Reservation.status == TEMP,
                (Reservation.expires_at <= stamp)
                | (
                    (Reservation.expires_at <= stamp + timedelta(hours=24))
                    & ~Reservation.reminded
                ),
            )
            .with_for_update()
        )
        for r in s.scalars(due):
            if r.expires_at <= stamp:
                close(s, r, "EXPIRED", "Verification deadline passed.")
                audit(s, None, f"Expired reservation {r.id}")
            else:
                room, f, b = place(s, r.room)
                r.reminded = True
                msg = f"{b.name} · {room.number} reservation #{r.id} expires within 24 hours. Verification is pending."
                wardens(s, b.id, msg)
                for c in claims(s, r):
                    notify(s, c.user, msg)
        save(s, None)


class Booking(BaseModel):
    room: int
    seat: int | None = Field(default=None, ge=1, le=3)
    group: bool = False
    enrollment: str = Field(default="", max_length=40)


def reserve(s, u, p):
    room, f, b = place(s, p.room)
    manual = u.role != "student"
    allow(s, u, b.id, "manual" if manual else None)
    policy = s.get(Policy, 1)
    check(room.enabled and (manual or policy.booking), "Booking is closed")
    team = None
    if p.group:
        m = member(s, u.id)
        check(not manual and m and p.seat is None, "Invalid group request")
        team = find(s, Team, m.team)
        people = members(s, team.id)
        check(
            team.creator == u.id and team.state == "open" and len(people) == 3,
            "Three accepted members and group creator required",
        )
        team.state = "locked"
    else:
        v = lookup(s, p.enrollment) if manual else u
        check(
            v and p.seat and not member(s, v.id),
            "Choose an eligible individual student and seat",
        )
        people = [v]
    beds = list(
        s.scalars(
            select(Bed)
            .where(Bed.room == room.id, Bed.number <= room.capacity)
            .order_by(Bed.number)
            .with_for_update()
        )
    )
    if not p.group:
        beds = [x for x in beds if x.number == p.seat]
    check(len(beds) == len(people), "Room capacity mismatch")
    check(
        not s.scalar(
            select(Claim.id).where(
                Claim.bed.in_([x.id for x in beds]), Claim.active == 1
            )
        ),
        "Seat no longer available",
    )
    stamp = now()
    r = Reservation(
        room=room.id,
        team=team.id if team else None,
        kind="group" if team else "individual",
        status=OK if manual else TEMP,
        reserved_at=stamp,
        expires_at=None if manual else stamp + timedelta(hours=120),
        confirmed_at=stamp if manual else None,
    )
    s.add(r)
    s.flush()
    for v, bed in zip(people, beds):
        check(
            v.enabled and v.category == b.category and not active(s, v.id),
            "Student ineligible or already allocated",
        )
        s.add(
            Claim(
                user=v.id,
                bed=bed.id,
                reservation=r.id,
                verified_by=u.id if manual else None,
                verified_at=stamp if manual else None,
            )
        )
        notify(
            s,
            v.id,
            f"{b.name} · room {room.number} · seat {bed.number} "
            + (
                "allocated."
                if manual
                else f"reserved ({r.kind}). Visit your warden within five days."
            ),
        )
    if not manual:
        wardens(
            s,
            b.id,
            f"New {r.kind} reservation #{r.id} · {b.name} room {room.number}. Awaiting verification.",
        )
    changed(s, b.id)
    audit(s, u, f"Created {r.status} #{r.id} in {b.name}/{room.number}")
    return r


@router.post("/book")
def book(p: Booking, s=Depends(db), u=Depends(current)):
    r = reserve(s, u, p)
    save(s, u)
    return dict(id=r.id, expires=iso(r.expires_at))


class Decision(BaseModel):
    action: Literal["verify", "confirm", "cancel"]
    claim: int = 0
    reason: str = Field(default="", max_length=250)


@router.post("/reservations/{id}")
def decide(id: int, p: Decision, s=Depends(db), u=Depends(current)):
    r = s.scalar(select(Reservation).filter_by(id=id).with_for_update())
    override = r and r.status == OK and u.role == "admin" and p.action == "cancel"
    check(
        override or (r and r.status == TEMP and r.expires_at > now()),
        "Reservation no longer pending",
    )
    room, f, b = place(s, r.room)
    cs = claims(s, r)
    if u.role == "student":
        check(
            p.action == "cancel" and not r.team and cs[0].user == u.id,
            "Not permitted",
            403,
        )
    allow(
        s, u, b.id, "cancel" if p.action == "cancel" and u.role != "student" else None
    )
    if p.action == "cancel":
        check(p.reason.strip(), "Provide a cancellation reason")
        close(s, r, "CANCELLED", p.reason)
    elif p.action == "verify":
        c = next((c for c in cs if c.id == p.claim), None)
        check(c and not c.verified_at, "Check member identity")
        c.verified_at = now()
        c.verified_by = u.id
    else:
        if not r.team:
            cs[0].verified_by = u.id
            cs[0].verified_at = now()
        count = sum(bool(c.verified_at) for c in cs)
        check(
            count == len(cs) or (count and s.get(Policy, 1).partial),
            "Verify every group member first",
        )
        r.status = OK
        r.confirmed_at = now()
        for c in cs:
            notify(
                s, c.user, f"Allocation confirmed for {b.name} · room {room.number}."
            )
    changed(s, b.id)
    save(s, u, f"{p.action} #{id} member {p.claim} {p.reason}")
