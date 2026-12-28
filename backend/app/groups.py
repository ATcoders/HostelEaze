from .models import Invite, Member, Team, User
from .core import (
    APIRouter,
    Depends,
    active,
    check,
    db,
    find,
    member,
    notify,
    person,
    save,
    select,
    student,
)
from pydantic import BaseModel, Field
from typing import Literal

router = APIRouter()


def available(s, u):
    check(
        u
        and u.role == "student"
        and u.enabled
        and u.password
        and not member(s, u.id)
        and not active(s, u.id),
        "Student is unavailable",
    )


def members(s, tid):
    return list(
        s.scalars(
            select(User)
            .join(Member, Member.user == User.id)
            .where(Member.team == tid)
            .order_by(Member.id)
        )
    )


def pending(s, tid):
    return list(s.scalars(select(Invite).filter_by(team=tid, state="pending")))


def join(s, u, team):
    available(s, u)
    s.add(Member(user=u.id, team=team.id))
    for inv in s.scalars(select(Invite).filter_by(user=u.id, state="pending")):
        inv.state = "closed"
        notify(s, s.get(Team, inv.team).creator, f"{u.name} is unavailable.")


def dissolve(s, t):
    t.state = "closed"
    for inv in pending(s, t.id):
        inv.state = "closed"
    for m in s.scalars(select(Member).filter_by(team=t.id)):
        notify(s, m.user, "Your room group was closed.")
        s.delete(m)


def groups(s, u):
    m = member(s, u.id)
    team = s.get(Team, m.team) if m else None
    return dict(
        team=(
            dict(
                id=team.id,
                creator=team.creator,
                state=team.state,
                members=[person(x) for x in members(s, team.id)],
                pending=[person(s.get(User, i.user)) for i in pending(s, team.id)],
            )
            if team
            else None
        ),
        invitations=[
            dict(id=i.id, creator=person(s.get(User, s.get(Team, i.team).creator)))
            for i in s.scalars(select(Invite).filter_by(user=u.id, state="pending"))
        ],
    )


def lookup(s, enrollment):
    return s.scalar(
        select(User).filter_by(
            enrollment=enrollment.strip().upper(), role="student", enabled=True
        )
    )


@router.get("/lookup")
def search(enrollment: str, s=Depends(db), u=Depends(student)):
    v = lookup(s, enrollment)
    check(v, "No eligible student", 404)
    check(v.category == u.category and u.id != v.id, "No eligible student", 404)
    available(s, v)
    return person(v)


class GroupAction(BaseModel):
    action: Literal["create", "invite", "accept", "reject", "leave"]
    enrollment: str = Field(default="", max_length=40)
    invitation: int = 0


@router.post("/group")
def group(p: GroupAction, s=Depends(db), u=Depends(student)):
    m = member(s, u.id)
    if p.action == "create":
        t = Team(creator=u.id, state="open")
        s.add(t)
        s.flush()
        join(s, u, t)
    elif p.action in ("accept", "reject"):
        i = find(s, Invite, p.invitation)
        check(i.user == u.id and i.state == "pending", "Invitation unavailable")
        t = find(s, Team, i.team)
        check(t.state == "open", "Group locked")
        i.state = p.action + "ed"
        if p.action == "accept":
            check(
                len(members(s, t.id)) < 3
                and u.category == s.get(User, t.creator).category,
                "Group unavailable",
            )
            join(s, u, t)
        notify(s, t.creator, f"{u.name} {i.state} your invitation.")
    else:
        check(m, "Create a group first")
        t = find(s, Team, m.team)
        check(t.state == "open", "Group locked")
        if p.action == "leave":
            if t.creator == u.id:
                dissolve(s, t)
            else:
                s.delete(m)
                notify(s, t.creator, f"{u.name} left the group.")
        else:
            check(t.creator == u.id, "Creator only", 403)
            v = lookup(s, p.enrollment)
            available(s, v)
            inv = pending(s, t.id)
            check(
                v.category == u.category
                and len(members(s, t.id)) + len(inv) < 3
                and all(i.user != v.id for i in inv),
                "No invitation slot or duplicate invitation",
            )
            s.add(Invite(user=v.id, team=t.id, state="pending"))
            notify(s, v.id, f"{u.name} invited you to a room group.")
    save(s, u, f"Group {t.id} • {p.action}")
