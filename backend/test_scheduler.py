"""Run on a fresh disposable demo, separately from test_workflow.py."""

import time
from io import BytesIO
from datetime import timedelta
from openpyxl import Workbook
from fastapi.testclient import TestClient
from app.main import app
from app.models import Reservation, now
from app.core import Session, ORIGIN
from test_workflow import login, call


def past(id):
    with Session.begin() as s:
        s.get(Reservation, id).expires_at = now() - timedelta(seconds=1)


def run():
    root = login("admin")
    wb = Workbook()
    wb.active.append(["block", "floor", "room", "seat", "enrollment"])
    wb.active.append(["C1", 1, 102, 2, "UNI005"])
    stream = BytesIO()
    wb.save(stream)
    args = dict(
        content=stream.getvalue(), headers={"content-type": "application/octet-stream"}
    )
    url = "/api/admin/import/allocations"
    preview = root.post(url, **args).json()
    assert preview["valid"] == 1, preview
    assert not call(root, "records")
    assert (
        root.post(url, params={"preview": preview["preview"]}, **args).json()["valid"]
        == 1
    )
    student = login("s1")
    rid = call(student, "book", dict(room=1, seat=1))["id"]
    past(rid)
    with TestClient(app, headers={"origin": ORIGIN}) as live:
        assert call(student, "home")["history"][0]["status"] == "EXPIRED"
        rid = call(student, "book", dict(room=1, seat=1))["id"]
        past(rid)
        for _ in range(15):
            if call(student, "home")["history"][0]["status"] == "EXPIRED":
                break
            time.sleep(1)
        else:
            raise AssertionError("Background job did not release the reservation")
    print("PASS XLSX preview and import, startup recovery and scheduled expiry")


if __name__ == "__main__":
    run()
