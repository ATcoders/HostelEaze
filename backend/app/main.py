import asyncio, time, contextlib
from collections import Counter
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError, OperationalError
from apscheduler.schedulers.background import BackgroundScheduler
from . import auth, microsoft, admin as management, groups, booking, views, sheets
from .models import Block, Policy
from .core import DEV, ORIGIN, Request, Session, env, events, identity, scope, select

clients = {}


async def publish():
    while True:
        await asyncio.sleep(0.2)
        blocks = set()
        users = set()
        while not events.empty():
            e = events.get()
            blocks.update(e.get("blocks", ()))
            users.update(e.get("users", ()))
        for ws, (uid, allowed) in list(clients.items()):
            if uid in users or allowed.intersection(blocks):
                try:
                    await asyncio.wait_for(ws.send_text("refresh"), 2)
                except Exception:
                    clients.pop(ws, None)


@contextlib.asynccontextmanager
async def lifespan(app):
    if not DEV and env("ALLOW_EMAIL_REGISTRATION", "false").lower() == "true" and not all(
        env(k) for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM")
    ):
        raise RuntimeError("Configure SMTP to enable email registration")
    if not DEV and not microsoft.settings_valid():
        raise RuntimeError("Configure valid single-tenant Microsoft Entra settings")
    with Session() as s:
        if s.get(Policy, 1).demo != DEV:
            raise RuntimeError("Database mode mismatch")
    booking.sweep()
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        booking.sweep, "interval", seconds=5, max_instances=1, coalesce=True
    )
    scheduler.start()
    task = asyncio.create_task(publish())
    try:
        yield
    finally:
        task.cancel()
        scheduler.shutdown()


app = FastAPI(
    title="HostelEase",
    lifespan=lifespan,
    docs_url="/docs" if DEV else None,
    redoc_url=None,
    openapi_url="/openapi.json" if DEV else None,
)
for module in (auth, microsoft, management, groups, booking, views, sheets):
    app.include_router(module.router, prefix="/api")
limits = Counter()
minute = 0


@app.middleware("http")
async def guard(request: Request, call_next):
    global minute
    bucket = int(time.time() / 60)
    if bucket != minute:
        minute = bucket
        limits.clear()
    path = request.url.path
    login = path.startswith("/api/auth/")
    key = (request.client.host, login)
    limits[key] += 1
    if limits[key] > (30 if login else 1200):
        return JSONResponse({"detail": "Try again in a minute"}, 429)
    if request.method != "GET" and request.headers.get("origin") != ORIGIN:
        return JSONResponse({"detail": "Invalid request origin"}, 403)
    length = request.headers.get("content-length", "0")
    if (
        not length.isdigit()
        or int(length) > 5_000_000
        or "transfer-encoding" in request.headers
    ):
        return JSONResponse({"detail": "Maximum upload is 5 MB"}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, e):
    err = e.errors()[0]
    return JSONResponse({"detail": str(err["loc"][-1]) + " • " + err["msg"]}, 422)


@app.exception_handler(IntegrityError)
@app.exception_handler(OperationalError)
async def conflict(request, e):
    return JSONResponse(
        {"detail": "Conflict or database unavailable. Refresh and retry."}, 409
    )


def audience(token):
    with Session() as s:
        u = identity(s, token)
        if u:
            return u.id, set(s.scalars(select(Block.id).where(scope(u))))


@app.websocket("/api/live")
async def live(ws: WebSocket):
    if ws.headers.get("origin") != ORIGIN:
        await ws.close()
        return
    token = ws.cookies.get("session", "")
    who = await asyncio.to_thread(audience, token)
    if not who:
        await ws.close()
        return
    await ws.accept()
    clients[ws] = who
    try:
        while True:
            try:
                await asyncio.wait_for(ws.receive_text(), timeout=30)
                break
            except asyncio.TimeoutError:
                pass
            if ws not in clients or not (
                who := await asyncio.to_thread(audience, token)
            ):
                break
            clients[ws] = who
            await ws.send_text("ping")
    except (WebSocketDisconnect, RuntimeError, OSError):
        pass
    finally:
        clients.pop(ws, None)
        with contextlib.suppress(Exception):
            await ws.close()
