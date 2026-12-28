"""Integration test for a newly seeded, disposable MySQL campus only."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from fastapi.testclient import TestClient
from app.main import app
from app.models import Reservation, now
from app.core import DEV, OK, ORIGIN, Session, TEMP, env
from app.booking import sweep

if not DEV or env("ALLOW_TEST_WRITES") != "yes":
    raise SystemExit("Use a disposable demo database and set ALLOW_TEST_WRITES=yes")


def call(c, path, p=None, expected=200):
    r = c.get("/api/" + path) if p is None else c.post("/api/" + path, json=p)
    assert r.status_code == expected, (path, r.status_code, r.text[:500])
    return r.json()


def login(name):
    c = TestClient(app, headers={"origin": ORIGIN})
    call(c, "auth/login", dict(email=name + "@campus.edu", password="CampusDemo!26"))
    return c


def expire(id):
    with Session.begin() as s:
        s.get(Reservation, id).expires_at = now() - timedelta(seconds=1)
    sweep()


def run():
    a, b, c, d, e, w, root = map(
        login, ["s1", "s2", "s3", "s4", "s5", "warden", "admin"]
    )
    call(a, "admin/people?role=student", expected=403)
    call(w, "rooms/25", expected=403)
    call(d, "rooms/1", expected=403)
    assert len(call(root, "home")["blocks"]) == 18
    with ThreadPoolExecutor(2) as pool:
        results = list(
            pool.map(lambda v: v.post("/api/book", json=dict(room=1, seat=1)), [a, b])
        )
    assert sorted(x.status_code for x in results) == [200, 409], [
        (x.status_code, x.text) for x in results
    ]
    owner = [a, b][[x.status_code for x in results].index(200)]
    rid = call(owner, "home")["history"][0]["id"]
    call(owner, "book", dict(room=1, seat=2), 409)
    call(owner, "group", dict(action="create"), 409)
    call(owner, "reservations/" + str(rid), dict(action="cancel", reason="test"))
    print("PASS concurrent claim, access control and single reservation")
    call(a, "group", dict(action="create"))
    for index, client in [(2, b), (3, c)]:
        call(a, "group", dict(action="invite", enrollment="UNI00" + str(index)))
        inv = call(client, "home")["invitations"][0]
        call(client, "group", dict(action="accept", invitation=inv["id"]))
    call(b, "book", dict(room=1, group=True), 409)
    solo = call(e, "book", dict(room=1, seat=2))
    call(a, "book", dict(room=1, group=True), 409)
    assert sum(x["status"] == "free" for x in call(a, "rooms/1")[0]["seats"]) == 2
    expire(solo["id"])
    group = call(a, "book", dict(room=1, group=True))
    expire(group["id"])
    assert all(x["status"] == "free" for x in call(a, "rooms/1")[0]["seats"])
    assert all(call(v, "home")["team"] == None for v in (a, b, c))
    print("PASS atomic conflict and expiry")
    for index, client in enumerate([a, b, c], 1):
        if index == 1:
            call(a, "group", dict(action="create"))
            continue
        call(a, "group", dict(action="invite", enrollment="UNI00" + str(index)))
        call(
            client,
            "group",
            dict(
                action="accept", invitation=call(client, "home")["invitations"][0]["id"]
            ),
        )
    rid = call(a, "book", dict(room=1, group=True))["id"]
    url = "reservations/" + str(rid)
    call(w, url, dict(action="confirm"), 409)
    rows = call(w, "records?status=" + TEMP)
    assert len(rows) == 3
    for r in rows:
        call(w, url, dict(action="verify", claim=r["claim"]))
    call(w, url, dict(action="confirm"))
    expire(rid)
    assert call(c, "home")["history"][0]["status"] == OK
    call(a, url, dict(action="cancel", reason="test"), 409)
    print("PASS physical verification, permanence")
    p = dict(email="s8@campus.edu", enrollment="UNI008")
    token = call(e, "auth/register", p)["developmentCode"]
    call(e, "auth/verify", dict(**p, otp=token, password="CampusDemo!26"))
    v = login("s8")

    def upload(mode, content, preview=""):
        r = root.post(
            "/api/admin/import/" + mode,
            content=content,
            params=dict(preview=preview),
            headers={"content-type": "application/octet-stream"},
        )
        assert r.status_code == 200, r.text
        return r.json()

    for mode, content in [
        (
            "students",
            b"name,email,enrollment,category\nNew Student,new@campus.edu,NEW01,boys\nNew Student,new@campus.edu,NEW01,boys",
        ),
        (
            "allocations",
            b"block,floor,room,seat,enrollment\nC1,1,101,1,UNI005\nC1,1,102,1,UNI005",
        ),
    ]:
        pre = upload(mode, content)
        assert pre["valid"] == 1, pre
        assert upload(mode, content, pre["preview"])["valid"] == 1
    call(v, "book", dict(room=2, seat=2))
    assert w.get("/api/export").content[:2] == b"PK"
    print("PASS registration, imports, export and partially occupied room")


if __name__ == "__main__":
    run()


def test_inventory():
    root = login("admin")

    def change(kind, expected=200, **fields):
        return call(root, "admin/structure", dict(kind=kind, **fields), expected)

    change("block", name="TEST")
    block = call(root, "home")["blocks"][-1]
    change("floor", parent=block["id"], name="2")
    f = call(root, "home")["blocks"][-1]["floors"][0]
    change("room", parent=f["id"], name="201", capacity=2)
    room = call(root, "rooms/" + str(f["id"]))[0]
    assert room["seats"][2]["status"] == "disabled"
    call(root, "book", dict(room=room["id"], seat=3, enrollment="UNI006"), 409)
    change("floor", id=f["id"], remove=True)
    assert not call(root, "home")["blocks"][-1]["floors"]
    print("PASS new inventory, capacity and unused floor removal")


if __name__ == "__main__":
    test_inventory()
