# HostelEase — Smart Hostel Room Allocation System

HostelEase is a web application for managing university hostel rooms and students. It replaces manual spreadsheets with a shared system for **students, wardens, and administrators**.

Students can find rooms and book available seats. Wardens can check and confirm bookings. Administrators manage hostels, users, policies, and reports.

> **Project status:** The app and Microsoft sign-in integration are implemented. The Microsoft login feature is on the `feature/microsoft-sso` branch. **Real university Microsoft sign-in is not active until the college registers the application in Microsoft Entra and it is tested with real accounts.** Do not treat the demo as a production deployment.

## 1. What can HostelEase do?

| User | Main features |
| --- | --- |
| **Student** | Sign in, browse blocks/floors/rooms, see free seats, reserve a seat, create or join a group of three, view booking status, cancel an eligible temporary booking. |
| **Warden** | View assigned hostel blocks, check student identity, verify pending bookings, confirm allocations, make permitted manual allocations, and view reports. |
| **Administrator** | Manage blocks, floors, rooms, students, wardens, permissions, booking rules, imports, exports, audit logs, and dashboards. |

Other features:

- **Three seats per room.** Admins can set a lower usable capacity when needed.
- **Group booking.** Three students can join a group and request a room together.
- **Automatic expiry.** Unconfirmed temporary reservations expire after **120 hours (5 days)**. The backend checks for expired bookings every five seconds.
- **Live updates.** WebSockets notify the frontend when relevant booking data changes.
- **Import and export.** Admins can import student records and allocations from CSV/XLSX; authorized staff can export reports to Excel.
- **Role-based permissions.** Users only see and change data allowed by their role and, for wardens, assigned blocks.
- **Microsoft 365 sign-in.** The feature branch supports university single-tenant Microsoft Entra login, after IT configuration.

## 2. Technology stack

| Part | Technology | Why it is used |
| --- | --- | --- |
| Frontend | **React 19** | Builds the student, warden, and admin screens. |
| Frontend build tool | **Vite 7** | Runs the frontend during development and builds it for deployment. |
| Routing | **React Router 7** | Moves between pages without reloading the whole site. |
| API requests | **Axios** | Connects React to the backend. |
| Charts | **Chart.js** | Displays booking and occupancy statistics. |
| Icons | **Lucide React** | Provides interface icons. |
| Styling | **CSS** | Controls the website's appearance. |
| Backend | **Python 3.12 + FastAPI** | Handles requests, login, permissions, and booking rules. |
| API server | **Uvicorn** | Runs the FastAPI application. |
| Database | **MySQL 8.4** | Stores students, rooms, bookings, groups, and history. |
| Database access | **SQLAlchemy 2 + PyMySQL** | Reads and writes MySQL records. |
| Password security | **Argon2** | Hashes passwords used by development accounts. |
| Sessions | **PyJWT + HttpOnly cookies** | Keeps users signed in securely. |
| University login | **Microsoft Entra ID / OpenID Connect** | Verifies university Microsoft accounts. |
| Scheduled tasks | **APScheduler** | Expires old bookings and runs periodic checks. |
| Excel files | **openpyxl** | Reads and creates XLSX files. |
| Live notifications | **WebSockets** | Tells the interface to refresh when records change. |

**Architecture:** React frontend → FastAPI backend → MySQL database. The browser does not connect directly to MySQL. The backend checks permissions and booking rules before changing records.

## 3. Project folders

```text
HostelEaze/
├── backend/
│   ├── app/
│   │   ├── main.py          # API server, routes, live updates
│   │   ├── auth.py          # Local login and registration
│   │   ├── microsoft.py     # Microsoft Entra sign-in
│   │   ├── models.py        # Database tables
│   │   ├── booking.py       # Seat booking and expiry rules
│   │   ├── groups.py        # Student groups
│   │   ├── admin.py         # Admin and warden operations
│   │   ├── views.py         # Dashboards and reports
│   │   └── sheets.py        # CSV/XLSX import and export
│   ├── requirements.txt
│   ├── setup_demo.py        # First-time local demo setup
│   ├── seed.py              # Create initial database data
│   ├── migrate_microsoft.py # Add Microsoft account ID column
│   ├── repair_demo.py       # Repair missing demo accounts
│   └── .env.example         # Example private settings
├── frontend/
│   ├── src/
│   │   ├── Auth.jsx         # Sign-in page
│   │   ├── Dashboard.jsx    # Dashboards
│   │   ├── Explorer.jsx     # Room browsing and booking
│   │   ├── Management.jsx   # Staff management screens
│   │   ├── ui.jsx           # Shared UI and API helpers
│   │   └── main.jsx         # React entry point
│   └── package.json
├── samples/                 # Example import files
├── start.cmd                # Starts local backend and frontend
├── MICROSOFT_SSO.md         # Full Microsoft setup instructions
└── README.md
```

## 4. Run the project on Windows (first time)

### Step 1 — Install these programs

- **Python 3.12** (include the Windows `py` launcher)
- **Node.js 22.12+** (Node 22 LTS or Node 24) and npm
- **MySQL Community Server 8.4** running on `127.0.0.1:3306`
- **Git**, if you want to clone or update the repository

Use an **empty local MySQL database** for the demo. The setup script creates the project's database and database user. You will need the MySQL root password once.

### Step 2 — Download the code

Open **Command Prompt (CMD)** and run:

```cmd
git clone -b feature/microsoft-sso https://github.com/ATcoders/HostelEaze.git
cd HostelEaze
```

If you already downloaded the project, do not clone it again. See **Section 5**.

### Step 3 — Install backend packages

Run these commands inside the project folder:

```cmd
cd backend
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

### Step 4 — Create the demo database

```cmd
.venv\Scripts\python setup_demo.py
```

Enter your **local MySQL root password** when prompted. The script creates a demo database, application database user, sample hostels, students, and `backend\.env` configuration.

**Important:** `setup_demo.py` is only for the first installation. It will not overwrite an existing `.env` or database. Do not delete a working database to rerun it.

### Step 5 — Install frontend packages

```cmd
cd ..\frontend
npm ci
cd ..
```

### Step 6 — Start HostelEase

```cmd
start.cmd
```

Open **http://localhost:5173** in your browser. Leave the terminal windows open while using the app.

- Website: http://localhost:5173
- Backend API documentation (development only): http://127.0.0.1:8000/docs

To stop the app, press **Ctrl+C** in the running terminal windows.

**If `start.cmd` does not work**, open two CMD windows in the project root and run:

Backend:

```cmd
cd backend
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```cmd
cd frontend
npm run dev
```

## 5. Already installed HostelEase? Update it safely

Do not run the first-time setup again. Back up your MySQL database before applying a schema change.

From the existing repository folder:

```cmd
git fetch origin
git switch feature/microsoft-sso
cd backend
.venv\Scripts\python migrate_microsoft.py
.venv\Scripts\python repair_demo.py
cd ..
start.cmd
```

If the feature branch is not available locally, use:

```cmd
git switch --track origin/feature/microsoft-sso
```

If you have uncommitted local changes, save or commit them before switching branches. The migration adds a nullable Microsoft account ID to existing users. It does not replace your reservations.

## 6. Demo login details

The fictional accounts below are for **local testing only**, not real university Microsoft accounts.

| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@campus.edu` | `CampusDemo!26` |
| Warden | `warden@campus.edu` | `CampusDemo!26` |
| Student | `s1@campus.edu` | `CampusDemo!26` |
| Student | `s2@campus.edu` | `CampusDemo!26` |
| Student | `s3@campus.edu` | `CampusDemo!26` |

There are also more sample students. `s8@campus.edu` starts as an unregistered demo student so you can test registration.

**If you see “Invalid credentials”:**

1. Confirm that the backend started successfully and that you are using a demo database with `DEV_MODE=true`.
2. From the `backend` folder, run `.venv\Scripts\python repair_demo.py`.
3. Try `s1@campus.edu` with `CampusDemo!26`.
4. If an **existing fictional demo account** still has a different password, and this is a disposable demo database, run `.venv\Scripts\python repair_demo.py --reset-demo-passwords`.

Never use the reset command on a real university database.

## 7. How to test room booking

**Individual booking:** Sign in as `s1@campus.edu`, choose an available seat, and reserve it. Sign out. Sign in as the warden, open pending verification, check the student, and confirm the allocation.

**Group booking:** Sign in as a student, create a group, and invite two students using their enrollment numbers. Each invited student signs in and accepts. The group creator chooses an available room with three seats. The warden checks the group members and confirms the booking.

Bookings that are not confirmed within **five days** expire automatically.

## 8. Microsoft Outlook / Microsoft 365 login

**Current state:** The code is included, but real sign-in requires a university-approved Microsoft Entra application. Personal `outlook.com` accounts are not automatically eligible.

The process works like this:

1. The student clicks **Sign in with Microsoft**.
2. Microsoft verifies the university account.
3. HostelEase checks that the account matches an **enabled student or staff member already in the university directory**.
4. HostelEase opens the correct dashboard using the role stored in its database.

Microsoft sign-in **does not automatically register new students** or make someone an admin. Existing university records and permissions remain the source of truth.

The university IT team must register an application in **Microsoft Entra admin center**, choose **Single tenant**, configure a Web redirect URL, and provide these values through a private environment configuration:

```env
ENTRA_TENANT_ID=YOUR-TENANT-GUID
ENTRA_CLIENT_ID=YOUR-APPLICATION-GUID
ENTRA_CLIENT_SECRET=YOUR-SECRET-VALUE
ENTRA_REDIRECT_URI=http://localhost:5173/api/auth/microsoft/callback
```

These belong in **`backend/.env`**, never in GitHub or screenshots. The secret is the **client secret value**, not the secret ID.

For every setup step, read **[MICROSOFT_SSO.md](MICROSOFT_SSO.md)**.

In production, the website and callback must use **HTTPS**, the database must contain real verified university users, and the system must be tested with real accounts before opening it to students.

## 9. Import students and existing allocations

The administrator can upload **CSV** or **XLSX** files.

**Student directory file** must contain:

```csv
name,email,enrollment,category
```

Category must be `boys` or `girls`. Email and enrollment should match the university's official records.

**Existing allocations file** must contain:

```csv
block,floor,room,seat,enrollment
```

Import students **before** importing allocations. The relevant hostel blocks and rooms must already exist.

- Use **Students** to import the directory.
- Use **Reservations** to import occupied seats.
- Preview the rows first, review errors, and then confirm the import.
- Upload up to **5,000 rows per batch**.
- Export authorized allocation reports to Excel from the staff reports screen.

Example files are in the `samples` folder. Exports may contain private student data; keep them secure.

## 10. Important booking rules

- Each room has **three physical seats**. Admins can reduce usable capacity.
- A student can have only one active seat allocation.
- Student groups contain up to **three members**.
- The backend checks seat availability and permissions before saving.
- A booking must be verified by authorized staff before it becomes confirmed.
- Unconfirmed reservations expire after **120 hours**.
- Wardens can manage only their assigned hostel blocks.
- Confirmed allocations can only be released through permitted staff/admin workflows.
- Booking history is preserved for auditing.

## 11. Configuration and security

The backend reads private settings from `backend/.env`. Start from `backend/.env.example` only when creating a separate environment.

| Setting | Purpose |
| --- | --- |
| `DATABASE_URL` | Connection to MySQL. |
| `JWT_SECRET` | Signs HostelEase sessions. Use a strong random secret. |
| `DEV_MODE` | `true` for local demo; `false` for production. |
| `ORIGIN` | Exact website address, such as `http://localhost:5173`. |
| `ADMIN_EMAIL` | Initial admin email when first creating the database. |
| `ENTRA_TENANT_ID` | University Microsoft tenant ID. |
| `ENTRA_CLIENT_ID` | Registered Microsoft application ID. |
| `ENTRA_CLIENT_SECRET` | Private Microsoft application secret value. |
| `ENTRA_REDIRECT_URI` | Exact Microsoft sign-in callback URL. |
| `ALLOW_PASSWORD_LOGIN` | Optional legacy password login in production; leave `false` for SSO-only use. |
| `ALLOW_EMAIL_REGISTRATION` | Optional legacy OTP registration in production; leave `false` for SSO-only use. |

Local demo login is available when `DEV_MODE=true`. Production should use a new database, real university records, HTTPS, and institution-approved Entra configuration.

Security features include hashed development passwords, signed sessions in HttpOnly cookies, role checks, booking transaction locks, and Microsoft token validation. These safeguards do **not** replace a real production security review.

## 12. Run tests

**Backend checks** (from the `backend` folder):

```cmd
.venv\Scripts\python -m unittest discover -s tests -v
```

**Frontend production build** (from the `frontend` folder):

```cmd
npm ci
npm run build
```

The feature branch also includes GitHub Actions to check Python code and build the frontend.

There are separate integration scripts such as `test_workflow.py` and `test_scheduler.py`. **They change real database records.** Run them only on a new disposable demo database, never on your university or pilot data.

For example, from `backend` on a fresh disposable demo database:

```cmd
set ALLOW_TEST_WRITES=yes
.venv\Scripts\python test_workflow.py
set ALLOW_TEST_WRITES=
```

Passing automated tests does **not** prove that a real university Microsoft sign-in works; that requires an authorized Entra tenant and staging tests.

## 13. Production deployment checklist

Before a college starts using HostelEase:

1. Create a **separate production MySQL database**. Do not reuse the demo database or sample accounts.
2. Configure `DEV_MODE=false`, a strong `JWT_SECRET`, real administrator identity, and private database credentials.
3. Register the application in the college's **single-tenant Microsoft Entra** directory.
4. Set the public **HTTPS** origin and matching Entra callback.
5. Import and verify the official student and staff directory.
6. Test student, warden, and admin sign-in with real authorized accounts.
7. Test bookings, cancellation, expiry, permissions, Excel imports, and database backup restoration.
8. Serve the built React frontend through HTTPS and route `/api` and WebSocket requests to FastAPI.
9. Set up monitoring, backups, access restrictions, and a security/privacy review.
10. Load-test the system before allowing large numbers of students to book at once.

**Deployment limitation:** The current scheduler, WebSocket notifications, and rate limits use in-process state. Run **one backend worker** unless you redesign those parts to share state across workers.

## 14. Common problems

| Problem | What to check |
| --- | --- |
| `vite is not recognized` | Run `npm ci` in `frontend` and retry. |
| `No module named ...` | Run `.venv\Scripts\python -m pip install -r requirements.txt` in `backend`. |
| Database connection error | Check that MySQL is running and `DATABASE_URL` is correct. |
| `Invalid credentials` | Check demo setup and use `repair_demo.py` as explained above. |
| Microsoft button is disabled | Check Entra settings in `backend/.env` and restart the backend. |
| Microsoft says account not authorized | Check that the real Microsoft username/email matches an enabled university directory record. |
| Missing `microsoft_oid` column | Back up the database, then run `migrate_microsoft.py`. |
| Port 5173 or 8000 already in use | Stop the previous frontend/backend process before restarting. |

## 15. Repository and documentation

- **GitHub:** https://github.com/ATcoders/HostelEaze
- **Microsoft SSO branch:** https://github.com/ATcoders/HostelEaze/tree/feature/microsoft-sso
- **Microsoft setup guide:** [MICROSOFT_SSO.md](MICROSOFT_SSO.md)
- **SSO pull request:** https://github.com/ATcoders/HostelEaze/pull/1

**Note:** The Microsoft SSO work is currently on a separate branch and draft pull request, not merged into `main`. This keeps the original version safe while the university configuration and real-account testing are completed.
