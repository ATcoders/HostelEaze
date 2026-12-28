from app.models import Assignment, Base, Bed, Block, Floor, Policy, Room, User
from app.core import DEV, Session, engine, env, hasher, select
from getpass import getpass
import sys

Base.metadata.create_all(engine)
with Session.begin() as s:
    if not s.get(Policy, 1):
        s.add(Policy(id=1, demo=DEV))
    elif s.get(Policy, 1).demo != DEV:
        raise RuntimeError("Use separate development and production databases")
    if not s.scalar(select(User.id).filter_by(role="admin")):
        pw = "CampusDemo!26" if DEV else getpass("New administrator password: ")
        if len(pw) < 12:
            raise ValueError("Use at least 12 characters")
        s.add(
            User(
                email=env("ADMIN_EMAIL").lower(),
                name="Campus Admin",
                role="admin",
                password=hasher.hash(pw),
            )
        )
    if "--campus" in sys.argv and not s.scalar(select(Block.id)):
        for prefix, count, category in [("C", 12, "boys"), ("G", 6, "girls")]:
            for i in range(1, count + 1):
                b = Block(name=f"{prefix}{i}", category=category)
                s.add(b)
                s.flush()
                for n in range(1, 13):
                    f = Floor(block=b.id, number=n)
                    s.add(f)
                    s.flush()
                    s.execute(
                        Room.__table__.insert(),
                        [
                            dict(floor=f.id, number=str(n * 100 + j))
                            for j in range(1, 21)
                        ],
                    )
                ids = s.scalars(
                    select(Room.id)
                    .join(Floor, Floor.id == Room.floor)
                    .where(Floor.block == b.id)
                )
                s.execute(
                    Bed.__table__.insert(),
                    [dict(room=r, number=i) for r in ids for i in (1, 2, 3)],
                )
    if DEV and not s.scalar(select(User.id).filter_by(email="warden@campus.edu")):
        for i, name in enumerate(
            [
                "Aarav Sharma",
                "Kabir Singh",
                "Vikram Rao",
                "Isha Patel",
                "Dev Kumar",
                "Neel Shah",
                "Anika Roy",
                "Rohan Jain",
            ],
            1,
        ):
            s.add(
                User(
                    name=name,
                    email=f"s{i}@campus.edu",
                    role="student",
                    category="girls" if i in (4, 7) else "boys",
                    enrollment=f"UNI00{i}",
                    password=hasher.hash("CampusDemo!26") if i != 8 else None,
                )
            )
        w = User(
            name="Meera Joshi",
            role="warden",
            email="warden@campus.edu",
            password=hasher.hash("CampusDemo!26"),
        )
        s.add(w)
        s.flush()
        for id in s.scalars(select(Block.id).where(Block.name.in_(["C1", "C2"]))):
            s.add(Assignment(user=w.id, block=id))
print("Initialized")
