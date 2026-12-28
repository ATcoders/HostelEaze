from io import BytesIO, StringIO
import csv, zipfile, hashlib
from fastapi import Body, Response
from sqlalchemy.exc import IntegrityError
from pydantic import ValidationError
from openpyxl import Workbook, load_workbook
from .models import Block, Floor, Room
from .core import (
    APIRouter,
    Depends,
    HTTPException,
    admin,
    check,
    db,
    save,
    select,
    staff,
)
from typing import Literal
from .booking import Booking, reserve
from .admin import Directory, update_student
from .views import records

router = APIRouter()


def parse(data, mode):
    try:
        if data.startswith(b"PK"):
            with zipfile.ZipFile(BytesIO(data)) as z:
                check(
                    sum(i.file_size for i in z.infolist()) < 25000000,
                    "Workbook too large",
                )
            book = load_workbook(
                BytesIO(data), read_only=True, data_only=True, keep_links=False
            )
            rows = book.active.iter_rows(values_only=True, max_col=12, max_row=5002)
        else:
            rows = csv.reader(StringIO(data.decode("utf-8-sig")))
        keys = [str(x or "").strip().lower() for x in next(rows)]
        fields = (
            ("name", "email", "enrollment", "category")
            if mode == "students"
            else ("block", "floor", "room", "seat", "enrollment")
        )
        check(
            all(keys.count(k) == 1 for k in fields),
            "Required columns: " + ", ".join(fields),
        )
        out = []
        for n, row in enumerate(rows, 2):
            check(n <= 5001, "Use batches of 5,000 rows or fewer")
            if any(row):
                vals = dict(
                    zip(keys, [str(v if v is not None else "").strip() for v in row])
                )
                out.append((n, {k: vals.get(k, "") for k in fields}))
        check(out, "No data found")
        return out
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Cannot read file. Use UTF-8 CSV or XLSX.")


@router.post("/admin/import/{mode}")
def upload(
    mode: Literal["students", "allocations"],
    data: bytes = Body(media_type="application/octet-stream"),
    preview: str = "",
    s=Depends(db),
    u=Depends(admin),
):
    rows = parse(data, mode)
    result = []
    valid = 0
    for n, row in rows:
        try:
            with s.begin_nested():
                if mode == "students":
                    update_student(s, Directory(**row))
                else:
                    rid = s.scalar(
                        select(Room.id)
                        .join(Floor, Floor.id == Room.floor)
                        .join(Block, Block.id == Floor.block)
                        .where(
                            Block.name == row["block"],
                            Floor.number == int(row["floor"]),
                            Room.number == row["room"],
                        )
                    )
                    check(rid, "Unknown room")
                    check(row["enrollment"], "Missing enrollment")
                    reserve(
                        s,
                        u,
                        Booking(
                            room=rid,
                            seat=int(row["seat"]),
                            enrollment=row["enrollment"],
                        ),
                    )
            valid += 1
            error = ""
        except (ValidationError, ValueError, OverflowError):
            error = "Invalid field format"
        except IntegrityError:
            error = "Duplicate or conflicting record"
        except HTTPException as e:
            error = e.detail
        result.append(dict(row=n, **row, error=error))
    digest = hashlib.sha256((mode + str(result)).encode()).hexdigest()
    if preview:
        check(digest == preview, "Data changed. Preview again.")
        save(s, u, f"Imported {valid} {mode}")
    else:
        s.rollback()
    return dict(rows=result, valid=valid, preview=digest)


@router.get("/export")
def export(
    block: int = 0,
    floor: int = 0,
    enrollment: str = "",
    status: str = "",
    room: str = "",
    s=Depends(db),
    u=Depends(staff),
):
    data = records(s, u, block, floor, enrollment, status, room)
    book = Workbook(write_only=True)
    ws = book.create_sheet("Allocations")
    ws.append(list(data[0]) if data else ["No matches"])
    for row in data:
        ws.append(
            [
                (
                    "'" + v
                    if isinstance(v, str)
                    and v.lstrip().startswith(("=", "+", "-", "@"))
                    else v
                )
                for v in row.values()
            ]
        )
    buf = BytesIO()
    book.save(buf)
    save(s, u, f"Exported {len(data)} rows")
    return Response(
        buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=allocations.xlsx"},
    )
