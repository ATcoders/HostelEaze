# HostelEase

> **Microsoft Entra / Outlook sign-in:** This feature branch adds university single-tenant SSO. See [MICROSOFT_SSO.md](MICROSOFT_SSO.md) for Entra app registration, secure configuration, existing-MySQL migration, and a safe fix for demo invalid-credentials errors. Production Microsoft sign-in needs real university IT approval and credentials; it is not available merely by running the code.

HostelEase runs a React/Vite portal and a FastAPI service backed by MySQL. The three portals share one sign-in page. The API decides which records each user can access. All included names and campus.edu identities are fictional test data.

## Start locally on Windows

Install Python 3.12 with the Windows py launcher, Node.js 22.12+ or 24 with npm, and MySQL Community Server 8.4 with a running local service at 127.0.0.1 port 3306. Use a new database for the demo. Extract the ZIP, open Command Prompt inside the extracted hostel-system folder, and run these lines in order.

```cmd
cd backend
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python setup_demo.py
cd ..\frontend
npm ci
cd ..
start.cmd
```

After updating an existing checkout to the Microsoft feature branch, back up the database and run `cd backend` followed by `.venv\Scripts\python migrate_microsoft.py` once before starting the server. You can repair incomplete sample accounts with `.venv\Scripts\python repair_demo.py`; reset existing fictional demo passwords only with the explicit `--reset-demo-passwords` flag, never in production.

The setup script prompts once for the local MySQL root password. It creates a dedicated hostel user, hostelease database, generated password and signing key in backend\.env, tables, sample accounts and campus. It refuses to overwrite an existing configuration, database or user. It does not store the root password. Keep .env private. If seeding stops after .env is created, fix the reported issue and retry `.venv\Scripts\python seed.py --campus` in backend.

Open [http://localhost:5173](http://localhost:5173) once both processes are ready. Use localhost consistently because the API checks the browser origin. The development API schema is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Submit changes through the frontend. Restart with start.cmd. Stop both processes with Ctrl+C in their windows.

Alternatively, start the services separately from the project root in two CMD windows.

```cmd
cd backend
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```cmd
cd frontend
npm run dev
```

### Demo sign-in

All pre-registered demo accounts use **CampusDemo!26**. Use separate browser profiles or private sessions for different users. Ordinary tabs share a login cookie.

| Account | Purpose |
| --- | --- |
| admin@campus.edu | All blocks, policy, users, imports, audit, charts |
| warden@campus.edu | Blocks C1 and C2 only |
| s1@campus.edu, s2@campus.edu, s3@campus.edu | Boys’ group test with UNI001, UNI002, UNI003 |
| s4@campus.edu, s7@campus.edu | Girls’ hostel eligibility |
| s5@campus.edu, s6@campus.edu | Additional individual bookings |
| s8@campus.edu | Unregistered entry UNI008. Register, copy the development code on screen and choose a password. |

For a quick demonstration, reserve seat 1 in C1 on floor 1 as s1. Open that room as s2 and choose seat 2. Sign in as the warden, open Pending Verification, check the identity and confirm. For a group test start with three free students, create a group, invite two by exact enrollment, accept in their accounts, then use the creator to reserve an empty room. Staff verify each member before confirming once for all three.

## Campus and allocation rules

- The optional seed creates 12 C blocks, 6 G blocks, 12 floors per block and 20 rooms per floor. This gives 216 floors, 4,320 rooms and 12,960 physical seats. Omit --campus for empty inventory. All navigation comes from the database.
- Use Hostel Management to add or edit blocks, floors and rooms. Every room has three physical bed records. Setting capacity to one or two disables the highest-numbered seats. A room with fewer than three usable seats cannot take a group. Floors with history cannot be deleted. Disable unused rooms to preserve history.
- Directory gender eligibility is represented by the official boys or girls hostel category. Students cannot self-select it. The directory, including exact official email and enrollment, is the source of truth. Review records before enabling registration. Changes to a student's email require new verification.
- A student may leave an open group. A creator can dissolve an open group. Once booked, staff cancellation releases all three seats and closes the group. Individual students can cancel their own temporary seat. Only an admin can exceptionally release a confirmed allocation with a recorded reason. This releases the entire reservation. Reassign via the room panel.
- Staff manual allocation creates a permanent seat after identity verification. Existing directory entries can be allocated before first login. The admin policy switch pauses student bookings only. Optional partial verification lets staff confirm the whole group after at least one check. The default requires three checks. All unconfirmed members expire together either way.
- Times are stored in UTC and displayed in the browser's local timezone. The server sets the actual deadline at commit preparation. The UI preview estimates it. The expiry task checks on startup and every five seconds, sends one reminder within the final 24 hours and releases expired claims. A deadline immediately blocks confirmation. Seat availability can lag until the next successful sweep. Clocks on the database and API hosts should be synchronized.
- Block occupancy means confirmed seats divided by physical seats. Reserved seats appear separately. Pending and expiring counters count seats, including each group member. Charts count bookings once per group when comparing individual and group totals. Disabled seats do not count as free.

## Workbook migration

Import the directory under Students, then allocations under Reservations. Try samples/students.csv and samples/allocations.csv in that order. Files must be UTF-8 CSV or XLSX with the first row as headers on the active worksheet. Keep columns within the first 12 positions. Use text for zero-padded identifiers and fixed values instead of formulas. No merged cells. Convert one-room-per-row sheets into one row per occupied seat. Skip vacant seats. Use batches of at most 5,000 rows, 5 MB per upload, 25 MB uncompressed.

| File | Required headers | Meaning |
| --- | --- | --- |
| Directory | name, email, enrollment, category | Category is boys or girls. Enrollment accepts letters, numbers, underscores and hyphens. |
| Occupants | block, floor, room, seat, enrollment | Existing inventory, physical seat number 1–3 and a directory student. |

Preview simulates the writes in a rolled-back transaction. Review each row, then import valid rows. The API rechecks the file and results, skips conflicts and rejects a changed preview. No import overwrites a confirmed allocation. IDs may have gaps after previews. Large imports serialize other booking changes, so schedule them outside peak booking times.

The staff reports screen exports all matching rows to XLSX, including rows beyond the current page. Filter by status, block, floor, room or exact enrollment. Select Confirmed for current permanent allocations, Pending for holds or All for history. Exports include personal information and should be stored privately.

## Implementation notes

- backend/app/models.py defines SQLAlchemy tables, indexes, foreign keys and checks. seed.py uses metadata.create_all on a fresh database. This is initial creation, not an upgrade process. Plan reviewed migrations for future schema changes.
- users combines account and directory fields. assignments is the warden-to-block permission table. members holds active group membership. reservations stores lifecycle and team identity. reservation_beds stores both active claims and historical seat associations. CONFIRMED is the permanent allocation state.
- MySQL InnoDB transactions use READ COMMITTED. A locked policy row serializes non-authentication mutations and the scheduler, and the booking path locks room beds in numerical order. Unique (bed, active) and (user, active) keys use 1 for live claims and NULL for history. A unique user key enforces one current group. The booking service checks exact membership, capacity and eligibility before committing all three claims. Restrict direct table writes since cross-row rules depend on this transaction path.
- Argon2 passwords, expiring OTP challenges, two-hour JWTs in HttpOnly SameSite cookies, origin validation, session version checks and role checks are implemented. Logout invalidates other sessions for that user. In production the cookie requires HTTPS. Use a single origin for the portal, API and WebSocket.
- After commits, the WebSocket sends refresh signals without student details. Authorized HTTP queries refresh visible data. The client also reconnects and refreshes periodically. Student inventory summaries share a per-category cache invalidated on inventory changes. Run one API worker per database with this implementation.
- The React entry point is frontend/src/main.jsx. Dashboard.jsx contains role overviews, groups and charts. Explorer.jsx handles booking and inventory. Management.jsx handles staff workflows. ui.jsx holds shared UI and API helpers.

## Integration tests

Run only against a freshly seeded, disposable demo database. This script creates real reservations, changes expiry timestamps, registers a student and writes import records. Do not run it against a working pilot database. Start with an unused demo setup, stop the API and run from the project root.

```cmd
cd backend
set ALLOW_TEST_WRITES=yes
.venv\Scripts\python test_workflow.py
set ALLOW_TEST_WRITES=
```

Use a separate fresh demo for each additional test. With the same ALLOW_TEST_WRITES flag, run `.venv\Scripts\python test_scheduler.py` to check XLSX, startup recovery and scheduled expiration. For the optional browser test, run both services on a fresh demo, then in backend run the following.

```cmd
set ALLOW_TEST_WRITES=yes
.venv\Scripts\python -m pip install playwright
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\python browser_smoke.py
set ALLOW_TEST_WRITES=
```

For a frontend release build run these commands from the project root.

```cmd
cd frontend
npm ci
npm run build
```

## Separate production installation

1. Use a clean checkout and a new, isolated MySQL instance or schema. Keep DEV_MODE=false from the first seed. The app checks the database mode marker. Never reuse demo accounts or secrets.
2. Create the virtual environment and install requirements as above. In backend run the following commands to prepare local configuration. Replace CHANGE_PASSWORD in init.sql and .env with the same strong generated alphanumeric database password. Replace REPLACE in .env with the generated signing secret. Adjust schema, host and grant scope as needed. Keep edited files outside version control.

```cmd
copy .env.example .env
.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(48))"
notepad .env
notepad init.sql
mysql -u root -p < init.sql
```

3. Follow MICROSOFT_SSO.md to register a university single-tenant Entra application and configure the actual tenant ID, application client ID, secret and HTTPS redirect URI. Set ADMIN_EMAIL to the real administrator **before the first seed** (changing the .env value later does not update an existing admin record). Set ORIGIN to the exact public HTTPS origin without a trailing slash and DEV_MODE=false. Configure SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD and SMTP_FROM only if you explicitly enable legacy email OTP registration; Microsoft sign-in does not require SMTP. Run `.venv\Scripts\python seed.py --campus` and supply a unique admin password when prompted. Revoke runtime CREATE, REFERENCES and INDEX grants after setup. Use TLS for remote MySQL.
4. Serve frontend/dist on an HTTPS server with SPA fallback to index.html. Proxy /api/ to Uvicorn on loopback and support WebSocket upgrade on /api/live. Preserve Origin. Only trust forwarded client IP headers from the controlled proxy. Configure request size limits, security headers, watchdog restarts and a monitored health check. Do not expose Vite to the internet.
5. Test email delivery, verify assigned blocks and sign-off policy, reconcile imports against source totals, and test backup restoration. Restrict export access and retention, centralize logs, monitor expiry failures and review authentication and privacy with campus IT before release.
6. Load-test realistic shared-campus traffic before opening admissions. Current in-process limits are 30 authentication requests and 1,200 other HTTP requests per client IP per minute. Tune for campus NAT and use a trusted edge limiter. The global mutation lock favors correctness over throughput. Measure lock waits and WebSocket fan-out. Multi-worker deployment needs shared invalidation, rate limiting, and scheduler coordination first.

This distribution was exercised on Linux with MySQL 8.4 and browser automation. Windows CMD setup, university SMTP, real spreadsheets, backup recovery and peak traffic require staging validation.
