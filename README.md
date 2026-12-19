# go-On — AI Face Attendance & College Management System

A modular, production-grade institutional attendance and management platform built with **FastAPI**, **SQLAlchemy 2.0**, **SQLite/PostgreSQL**, **Bcrypt**, **JWT/Session Cookies**, **Admin Web UI**, **Cross-Platform Flutter Mobile Client**, and **Zoho Catalyst AppSail Cloud Deployment**.

> [!NOTE]
> **COMPREHENSIVE DOCUMENTATION HUB**:
> - 🚀 **Quickstart & Deployment**: [docs/STEP_BY_STEP_SETUP_AND_DEPLOYMENT.md](docs/STEP_BY_STEP_SETUP_AND_DEPLOYMENT.md)
> - 🏗️ **Architecture & Structure**: [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md)
> - ☁️ **Deployment Runbook**: [docs/DEPLOYMENT_RUNBOOK.md](docs/DEPLOYMENT_RUNBOOK.md)
> - 🧪 **Test Execution Matrix**: [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md)
> - 🛡️ **Security & Biometric Privacy**: [docs/SECURITY_AND_DATA_HANDLING.md](docs/SECURITY_AND_DATA_HANDLING.md)
> - ⚙️ **Operations & Maintenance**: [docs/OPERATIONS_AND_MAINTENANCE.md](docs/OPERATIONS_AND_MAINTENANCE.md)
> - 📜 **Changelog & Releases**: [docs/CHANGELOG.md](docs/CHANGELOG.md)
> - 📋 **Final Project Sign-Off Report**: [docs/FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md)

---

## 📊 System Status & Quality Metrics

- **Backend Pytest Suite**: **38 / 38 Passing (100%)** (Includes 5,000-student scale and SCRFD-10G/ArcFace verification)
- **Flutter Mobile Suite**: **203 / 203 Passing (100%)** (Static analysis: 0 errors, 0 warnings)
- **Verified Hardware**: Samsung Galaxy S24 (`SM-S921E`)
- **Cloud Deployment Target**: Zoho Catalyst AppSail (Python 3.11, 2048 MB RAM)
- **Active Database**: SQLite `attendance_system.db` (28.2 MB, 21 tables, 721 users, 387 students, 142 faculty)

---

## 🏗️ Architecture Overview

The system follows a clean multi-tier modular architecture:

```text
┌──────────────────────────────────────────────────────────┐
│              Modern Web Client (HTML5/CSS/JS)            │
└────────────────────────────┬─────────────────────────────┘
                             │ REST API / Session Cookies
┌────────────────────────────▼─────────────────────────────┐
│                 FastAPI REST Backend (/api/v1)           │
├──────────────┬──────────────┬──────────────┬─────────────┤
│  Auth/RBAC   │  Timetable   │  Attendance  │ Recognition │
│   Service    │    Engine    │    Engine    │ Interface   │
└──────────────┴──────┬───────┴──────┬───────┴──────┬──────┘
                      │              │              │
┌─────────────────────▼──────────────▼──────────────▼──────┐
│           SQLAlchemy ORM 2.0 (SQLite / PostgreSQL)       │
└──────────────────────────────────────────────────────────┘
```

### Components
- **Frontend**: Single Page Application with role-based navigation, responsive sidebar, dynamic data tables, modal dialogs, and persistent session management.
- **Backend**: FastAPI RESTful API (`/api/v1`) with role-based access control (RBAC) enforced server-side.
- **Database**: SQLite (development) / PostgreSQL (production) with SQLAlchemy 2.0 ORM and Alembic migrations.
- **Auth**: Bcrypt password hashing, short-lived JWT access tokens, and HttpOnly session cookies for browser refresh & close/reopen persistence.
- **Recognition Engine Layer**: Pluggable `BaseRecognitionEngine` service interface separating computer vision logic from core attendance workflows.
- **Timetable Engine**: Database-driven active & upcoming class resolution based on server time and configurable period timings.

---

## 📁 Folder Structure

```text
Attendance_Marker/
├── app/
│   ├── api/                        # REST API Routers (/auth, /admin, /faculty)
│   │   ├── deps.py                 # DB and RBAC dependencies
│   │   ├── auth.py                 # Authentication endpoints
│   │   ├── admin.py                # Admin CRUD management APIs
│   │   └── faculty.py               # Faculty personalized schedule APIs
│   ├── core/
│   │   ├── config.py               # Settings & environment variables
│   │   ├── database.py             # SQLAlchemy engine & session setup
│   │   └── security.py             # Password hashing (bcrypt) & JWT management
│   ├── engines/
│   │   ├── timetable_engine.py     # Active/upcoming class schedule resolver
│   │   └── recognition/            # Pluggable Recognition Service Interface
│   │       ├── base.py             # Abstract Base Class (BaseRecognitionEngine)
│   │       └── local_dlib.py       # Dlib / face_recognition wrapper
│   ├── models/                     # SQLAlchemy ORM Entities
│   │   ├── user.py                 # User & Faculty models
│   │   ├── academic.py             # ClassSection, Subject, Period, Assignment, Timetable
│   │   ├── student.py              # Student model
│   │   ├── attendance.py           # ClassSession, AttendanceRecord, FaceEmbedding
│   │   └── audit.py                # AuditLog model
│   ├── schemas/                    # Pydantic validation schemas
│   ├── static/                     # CSS stylesheets & JS client application
│   └── templates/                  # HTML web client template (index.html)
├── alembic/                        # Alembic database migration scripts
├── dataset/                        # Preserved student face image dataset
├── attendance_marker.py            # Preserved prototype webcam script
├── attendance_manager.py            # Preserved prototype CSV logging script
├── encode_faces.py                 # Preserved prototype face encoding script
├── timetable.py                    # Preserved prototype timetable script
├── seed_db.py                      # Database initialization & seeding script
├── test_milestone1.py              # Automated test suite
└── main.py                         # Application main entry point
```

---

## 🔑 Demo Credentials

After running `seed_db.py`, the following demo accounts are available:

| Role | Username / Email | Password | Scope |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin` or `admin123` | `admin123` | Full system access & Admin Panel |
| **Faculty** | `faculty` or `faculty@college.edu` | `faculty123` | Personalized Timetable & Active Class |

---

## ⚡ Installation & Setup Instructions

### 1. Prerequisites
- Python 3.10+ (Tested on Python 3.13)
- `pip` or `venv`

### 2. Environment Setup
```bash
# Clone/navigate to project folder
cd /home/kali/Downloads/Attendance_Marker

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r dataset/requirements.txt
pip install fastapi uvicorn sqlalchemy alembic pydantic pyjwt passlib bcrypt python-multipart jinja2 httpx email-validator
```

### 3. Database Initialization & Seeding
```bash
# Seed default admin, faculty, classes, subjects, periods, timetable, and dataset students
python seed_db.py
```

### 4. Database Migrations
```bash
# Generate migration revision (if model changes occur)
alembic revision --autogenerate -m "Migration description"

# Apply migrations
alembic stamp head
```

### 5. Running the Application
```bash
# Start development server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Open your browser and navigate to **`http://localhost:8000`** to access the web application.
API Documentation is available at **`http://localhost:8000/docs`**.

---

## 🔐 Authentication & Session Design

1. **Password Security**: Passwords are standardly hashed using `bcrypt`. Plaintext passwords are never stored or logged.
2. **Persistent Login**:
   - Upon successful login, the server issues a JWT token and sets a secure HttpOnly session cookie (`attendance_session`).
   - Reopening the browser or refreshing the page triggers a lightweight call to `/api/v1/auth/me`, restoring the authenticated session seamlessly.
3. **Role-Based Authorization (RBAC)**:
   - Server-side dependencies (`require_admin`, `require_faculty`) intercept every API request.
   - Faculty users attempting to invoke `/api/v1/admin/*` endpoints receive an HTTP `403 Forbidden` error.

---

## ⚙️ Configuring College Timetables via Admin Panel

All faculty schedules, subject catalogues, class sections, and period timings are **database-driven** and fully configurable through the Admin Panel UI without code modification:

1. **Configure Period Timings**: Go to **Period Timings** tab -> Add slot (e.g. Period 1: 09:10 - 10:00).
2. **Add Subjects**: Go to **Subjects** tab -> Register subject code and name.
3. **Add Classes/Sections**: Go to **Classes / Sections** tab -> Create target class section (e.g. CSE-3A).
4. **Create Faculty Assignments**: Go to **Faculty Assignments** tab -> Assign Faculty + Subject + Class Section.
5. **Set Timetable**: Go to **Master Timetable** tab -> Assign Day + Period Slot + Faculty Assignment.

---

## 🔐 Required Production Environment Variables (Names Only)

Never commit real secret values or `.env` files. Inject these via your cloud platform (e.g. Zoho Catalyst AppSail):

| Variable | Purpose | Example Format (Placeholder) |
|---|---|---|
| `ENVIRONMENT` | Runtime mode (`production` enables fail-fast checks, `Secure` cookies, HSTS) | `production` |
| `SECRET_KEY` | JWT signing key (min 32 random chars, high entropy) | `<random-48-byte-urlsafe-string>` |
| `DATABASE_URL` | Persistent managed database connection URI (`/tmp/` rejected in prod) | `postgresql+psycopg2://<user>:<pass>@<host>:5432/<db>` |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated exact HTTPS origins allowed for cookie-auth writes | `https://<web-domain>` |
| `CORS_ORIGINS` | Comma-separated exact HTTPS origins allowed by CORS | `https://<web-domain>` |
| `FIREBASE_CREDENTIALS_JSON` | Rotated Firebase Admin SDK JSON (or `GOOGLE_APPLICATION_CREDENTIALS` path) | `{"type":"service_account",...}` |
| `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` | Rotated Web Push VAPID key pair | `<base64url-key>` |
| `VAPID_CLAIMS_SUB` | Contact URI for Web Push VAPID claims | `mailto:admin@<college-domain>` |
| `ALLOW_MOCK_FACE_ENGINE` | Must stay unset / `false` in production | `false` |

Verify before launch:
```bash
ENVIRONMENT=production python scripts/verify_prod_readiness.py
```

---

## 🧪 Running Automated Tests

```bash
python test_milestone1.py
```
Outputs `Ran 13 tests ... OK`.
