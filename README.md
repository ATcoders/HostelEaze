<div align="center">

# 🏠 HostelEase
### Smart Hostel Room Allocation & Management

**From spreadsheets and paperwork to a smarter hostel experience.**

A full-stack university hostel management system where students book rooms, wardens verify allocations, and administrators manage the entire campus — all in one place.

**React • FastAPI • MySQL • Real-time updates**

[🚀 Quick Start](#-quick-start) · [✨ Features](#-features) · [🧰 Tech Stack](#-tech-stack) · [🧪 Demo](#-try-the-demo) · [📖 How It Works](#-how-it-works)

</div>

---

## 💡 Why HostelEase?

Imagine hundreds of students arriving for hostel allotment. Staff are updating Excel sheets, students are asking which rooms are available, and two people may accidentally be assigned the same bed.

**HostelEase brings the whole process online.**

- 🛏️ **Students** can explore rooms and request a bed without standing in a queue.
- 🛡️ **Wardens** can verify student details and confirm bookings for their assigned blocks.
- 📊 **Administrators** can see occupancy, manage hostel buildings, and import existing records.
- ⏳ **The system** automatically releases unconfirmed reservations when their time runs out.

> **Project status:** This README describes the current **`main` branch**. University Microsoft Entra SSO is being developed separately on [`feature/microsoft-sso`](https://github.com/ATcoders/HostelEaze/tree/feature/microsoft-sso); it is **not included in `main`**.

## ✨ Features

<table>
<tr><td width="33%" valign="top">

### 🎓 Student Portal
- Browse blocks, floors, and rooms
- See available and occupied seats
- Reserve an individual seat
- Invite friends to form a group of three
- Track booking and verification status
- Cancel eligible temporary bookings

</td><td width="33%" valign="top">

### 🛡️ Warden Portal
- Access assigned hostel blocks
- Review pending reservations
- Verify student identities
- Confirm eligible allocations
- Allocate seats manually
- View permitted reports

</td><td width="33%" valign="top">

### ⚙️ Admin Portal
- Manage blocks, floors, and rooms
- Maintain student and warden records
- Assign wardens to blocks
- Configure booking policies
- Import CSV and Excel files
- Export reports and review activity

</td></tr>
</table>

### ⚡ More than a booking form

| Feature | What it means |
|---|---|
| 🔄 **Live availability** | The interface refreshes when hostel records change. |
| 🔒 **No double booking** | Database transactions and unique constraints protect active bed assignments. |
| 👥 **Group rooms** | Three students can reserve a suitable room together. |
| ⏱️ **Automatic expiry** | Temporary reservations have a 120-hour deadline by default. |
| 📈 **Occupancy analytics** | Staff can track confirmed, reserved, and available seats. |
| 📂 **Excel migration** | Existing student and allocation records can be imported and reviewed before saving. |
| 🔐 **Role-based access** | Students, wardens, and admins have different permissions. |

## 🧰 Tech Stack

<div align="center">

| Layer | Technologies |
|:---:|---|
| **Frontend** | ![React](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white) ![Vite](https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white) ![JavaScript](https://img.shields.io/badge/JavaScript-ES_Modules-F7DF1E?logo=javascript&logoColor=black) |
| **UI & Data** | React Router · Axios · Chart.js · Lucide React · CSS |
| **Backend** | ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white) · Uvicorn |
| **Database** | ![MySQL](https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&logoColor=white) · SQLAlchemy · PyMySQL |
| **Authentication** | Argon2 · JWT · HttpOnly cookies · Development OTP |
| **Background & Live** | APScheduler · WebSockets |
| **Files** | openpyxl · CSV / XLSX |

</div>

### 🏗️ Architecture at a glance

```mermaid
flowchart TD
    A["🎓 Student"] --> UI["⚛️ React + Vite"]
    B["🛡️ Warden"] --> UI
    C["⚙️ Administrator"] --> UI
    UI --> API["🚀 FastAPI Backend"]
    API --> AUTH["🔐 Login & Permissions"]
    API --> BOOK["🛏️ Booking & Group Logic"]
    API --> DATA[("🗄️ MySQL")]
    API --> LIVE["🔄 WebSocket Updates"]
    API --> JOBS["⏱️ APScheduler"]
    JOBS --> DATA
    BOOK --> DATA
```

**In simple words:** React shows the website. FastAPI checks every request and applies booking rules. MySQL stores the records. WebSockets help the page stay up to date, while APScheduler handles expiring bookings.

## 📸 Screenshots

Screenshots can be added here after capturing the actual application. Suggested views:

| Student Dashboard | Room Explorer | Warden Verification | Admin Dashboard |
|:---:|:---:|:---:|:---:|
| Student overview | Blocks, floors and seats | Pending requests | Occupancy and management |

> No sample screenshots are included yet. Use real application screenshots rather than mockups when documenting the finished UI.

## 🚀 Quick Start

**Recommended for:** Windows 10/11 and a local development database.

### 1. Install prerequisites

- **Python 3.12** with the `py` launcher
- **Node.js 22.12+** (or Node 24) with npm
- **MySQL Community Server 8.4**, running locally on port `3306`
- **Git** to clone the repository

### 2. Get the project

```cmd
git clone https://github.com/ATcoders/HostelEaze.git
cd HostelEaze
```

### 3. Set up the backend

```cmd
cd backend
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python setup_demo.py
```

The setup script asks for your **local MySQL root password**. It creates the demo database, sample campus, users, and private `backend\.env` file.

> **Already installed?** Do not rerun `setup_demo.py` or delete your existing database. It is designed for first-time setup only.

### 4. Set up the frontend

```cmd
cd ..\frontend
npm ci
cd ..
```

### 5. Launch the application 🎉

```cmd
start.cmd
```

| Service | Address |
|---|---|
| 🌐 **Website** | [http://localhost:5173](http://localhost:5173) |
| ⚙️ **API documentation** | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |

Keep the command windows open. Use **Ctrl+C** to stop the servers.

<details>
<summary><strong>▶️ Prefer starting the frontend and backend separately?</strong></summary>

Open two CMD windows from the project root.

**Backend:**
```cmd
cd backend
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Frontend:**
```cmd
cd frontend
npm run dev
```

</details>

## 🧪 Try the Demo

All demo accounts below use the password **`CampusDemo!26`**.

| Role | Login | What to try |
|---|---|---|
| 👑 Admin | `admin@campus.edu` | View all blocks, settings, imports, and charts |
| 🛡️ Warden | `warden@campus.edu` | Verify requests for blocks C1 and C2 |
| 🎓 Student 1 | `s1@campus.edu` | Book an individual seat |
| 🎓 Student 2 | `s2@campus.edu` | Join a group or book another seat |
| 🎓 Student 3 | `s3@campus.edu` | Try group booking |

The sample directory also contains more students, including `s8@campus.edu`, who can be used to test development registration.

### 🎯 A 2-minute walkthrough

1. Sign in as **Student 1** and reserve an available seat in block C1.
2. Sign out and sign in as the **Warden**.
3. Open pending verification, check the student's identity, and confirm the booking.
4. Sign in as **Admin** to view the updated hostel data.

**Tip:** Use separate browser profiles or private windows to test multiple roles. Tabs in the same browser profile share the login cookie.

## 📖 How It Works

```mermaid
flowchart LR
    A["🔎 Explore Rooms"] --> B["🛏️ Choose Seat"]
    B --> C["⏳ Temporary Reservation"]
    C --> D{"🛡️ Warden Verification"}
    D -->|Approved| E["✅ Confirmed Allocation"]
    C -->|Deadline passes| F["♻️ Seat Released"]
```

**Individual booking:** A student requests an available seat. Staff verify the request. Once confirmed, the seat becomes a permanent allocation until an authorized change is made.

**Group booking:** One student invites two others by enrollment number. After they accept, the creator can reserve a room with three usable seats. Staff then verify the group.

**Automatic expiry:** The default reservation period is **120 hours (5 days)**. The server checks for expired bookings on startup and approximately every five seconds. Unconfirmed seats are released when their reservation expires.

### 🏫 Example campus size

The optional demo campus contains:

<div align="center">

| 🏢 Blocks | 🏬 Floors | 🚪 Rooms | 🛏️ Beds |
|:---:|:---:|:---:|:---:|
| **18** | **216** | **4,320** | **12,960** |

</div>

These are **sample database records**, not a limit on the application. Administrators can change hostel inventory through the management interface.

## 📥 Import Existing Excel Data

You don't have to enter every student or allocation manually.

| Import | Required columns |
|---|---|
| **Student directory** | `name, email, enrollment, category` |
| **Existing allocations** | `block, floor, room, seat, enrollment` |

- Import students first, then allocations.
- Use **CSV (UTF-8)** or **XLSX**.
- Preview records and review conflicts before importing.
- Use batches of up to **5,000 rows**.
- Staff can export permitted allocation reports to Excel.

Sample files are available in the `samples/` folder. Student data and exports should be handled privately.

## 📁 Project Structure

```text
HostelEaze/
├── backend/
│   ├── app/
│   │   ├── main.py       # API entry point
│   │   ├── auth.py       # Authentication
│   │   ├── booking.py    # Seat reservations
│   │   ├── groups.py     # Group bookings
│   │   ├── admin.py      # Staff management
│   │   ├── models.py     # Database models
│   │   ├── sheets.py     # Excel import/export
│   │   └── views.py      # Dashboards and reports
│   ├── setup_demo.py     # One-time demo setup
│   ├── seed.py           # Initial database records
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── Auth.jsx
│   │   ├── Dashboard.jsx
│   │   ├── Explorer.jsx
│   │   ├── Management.jsx
│   │   └── main.jsx
│   └── package.json
├── samples/
├── start.cmd
└── README.md
```

## 🔐 Security & Data Protection

HostelEase uses multiple safeguards:

- **Role checks:** Students, wardens, and administrators have separate permissions.
- **Restricted warden access:** Wardens only manage blocks assigned to them.
- **Password hashing:** Development passwords are stored using Argon2 hashes.
- **Protected sessions:** Signed JWTs are stored in HttpOnly cookies.
- **Database transactions:** Booking operations use locks and uniqueness checks to prevent conflicting active reservations.
- **Audit history:** Important staff actions are recorded.
- **Official directory:** Student enrollment, email, and hostel category come from administrator-managed records.

**Note:** Demo credentials and sample records must never be used for a real college deployment.

## 🧪 Testing

### Build the frontend

```cmd
cd frontend
npm ci
npm run build
```

### Run backend integration checks

The repository includes `test_workflow.py`, `test_scheduler.py`, and optional `browser_smoke.py`.

⚠️ **These tests change database records. Run them only on a fresh, disposable demo database — never on live student data.**

For example, from the `backend` directory:

```cmd
set ALLOW_TEST_WRITES=yes
.venv\Scripts\python test_workflow.py
set ALLOW_TEST_WRITES=
```

For browser tests, see the Playwright setup in the existing test scripts. Microsoft SSO testing is handled separately on its feature branch.

## 🌍 Production Readiness

This project is suitable for local development and controlled pilot testing. A real university rollout needs more work:

- [ ] Use a new production MySQL database and real student directory.
- [ ] Replace demo users and credentials.
- [ ] Set `DEV_MODE=false` and use secure private environment variables.
- [ ] Configure SMTP if using the current email/OTP registration flow.
- [ ] Serve the frontend and API through HTTPS.
- [ ] Test imports, permissions, backup restoration, and expiry behavior.
- [ ] Monitor errors, scheduled jobs, and database performance.
- [ ] Load-test before large student booking windows.
- [ ] Complete institution-approved Microsoft SSO configuration and validation if adopting the feature branch.

**Scaling note:** The current `main` implementation uses in-process WebSocket notifications, scheduling, and rate limiting. Run one API worker per database until shared coordination is implemented.

## 🗺️ Roadmap

- [x] Student, warden, and admin portals
- [x] Individual and group bookings
- [x] Automatic reservation expiry
- [x] Live interface updates
- [x] Excel import and export
- [x] Occupancy dashboards
- [ ] Merge and validate university Microsoft Entra SSO
- [ ] Test with real university directory data
- [ ] Complete staging security and performance review
- [ ] Prepare production hosting and monitoring

## 🤝 Project Links

- **Repository:** [ATcoders/HostelEaze](https://github.com/ATcoders/HostelEaze)
- **Microsoft SSO work:** [Feature branch](https://github.com/ATcoders/HostelEaze/tree/feature/microsoft-sso)
- **Review SSO changes:** [Pull request #1](https://github.com/ATcoders/HostelEaze/pull/1)

---

<div align="center">

### 🏠 HostelEase
**Less paperwork. Better room allocation. A simpler hostel experience.**

Built as a full-stack university hostel management project.

</div>
