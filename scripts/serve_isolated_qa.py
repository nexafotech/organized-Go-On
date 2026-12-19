"""Serve isolated synthetic FastAPI backend on 127.0.0.1:18221 for QA verification."""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

db_path = os.path.join(ROOT, "tmp_db", "wp03_qa.sqlite").replace("\\", "/")
os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
os.environ["ALLOW_NOTIFICATION_SIMULATION"] = "true"
os.environ["ENVIRONMENT"] = "development"

if "attendance_system.db" in os.environ["DATABASE_URL"].lower():
    raise SystemExit("REFUSED: protected DB")

from sqlalchemy import text
from app.core.database import engine, SessionLocal, init_db
from app.core.security import get_password_hash
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
from app.models.policy import AttendancePolicy

with engine.connect() as conn:
    rows = conn.execute(text("PRAGMA database_list")).fetchall()
    print(f"QA_SERVER_DB={rows}", flush=True)

init_db(bind_engine=engine)
db = SessionLocal()
try:
    if db.query(User).count() == 0:
        pw_hash = get_password_hash("SyntheticTest#2026")
        admin = User(username="admin", email="admin@synthetic.local", hashed_password=pw_hash, role=UserRole.ADMIN, is_active=True, session_token="")
        principal = User(username="principal01", email="principal01@synthetic.local", hashed_password=pw_hash, role=UserRole.PRINCIPAL, is_active=True, session_token="")
        hod_u = User(username="hod01", email="hod01@synthetic.local", hashed_password=pw_hash, role=UserRole.HOD, is_active=True, session_token="")
        fac1_u = User(username="fac01", email="fac01@synthetic.local", hashed_password=pw_hash, role=UserRole.FACULTY, is_active=True, session_token="")
        db.add_all([admin, principal, hod_u, fac1_u])
        db.flush()
        hod_f = Faculty(user_id=hod_u.id, employee_id="SYN-HOD01", full_name="Synthetic HOD", department="CSE")
        fac1 = Faculty(user_id=fac1_u.id, employee_id="SYN-FAC01", full_name="Synthetic Faculty 1", department="CSE")
        db.add_all([hod_f, fac1])
        cls = ClassSection(name="SYN-CSE-3A", grade_level="Year 3", academic_year="2026-2027")
        db.add(cls)
        db.flush()
        for i in range(1, 7):
            su = User(username=f"syn00{i}", email=f"syn00{i}@synthetic.local", hashed_password=pw_hash, role=UserRole.STUDENT, is_active=True, session_token="")
            db.add(su)
            db.flush()
            db.add(Student(user_id=su.id, roll_number=f"SYN00{i}", full_name=f"Synthetic Student {i}", class_id=cls.id, department="CSE", semester="Semester 5"))
        subj1 = Subject(code="SYN101", name="Synthetic Networks")
        p1 = Period(period_number=1, name="Period 1", start_time="08:00", end_time="08:55")
        db.add_all([subj1, p1])
        db.flush()
        a1 = FacultyAssignment(faculty_id=fac1.id, subject_id=subj1.id, class_id=cls.id)
        db.add(a1)
        db.flush()
        for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"):
            db.add(TimetableEntry(day_of_week=day, period_id=p1.id, assignment_id=a1.id, room="Lab-1"))
        db.add(AttendancePolicy(is_active=True))
        db.commit()
finally:
    db.close()

from fastapi.staticfiles import StaticFiles
from starlette.routing import Mount
from app.main import app

web_dir = os.path.join(ROOT, "mobile", "build", "web")
if os.path.isdir(web_dir):
    app.routes.insert(0, Mount("/app", app=StaticFiles(directory=web_dir, html=True), name="qa_web"))

if os.environ.get("GOON_QA_FORCE_ENROLLMENT_503") == "1":
    from app.engines.recognition.factory import RecognitionEngineFactory
    class _UnavailableEngine:
        is_available = False
        model_name = "unavailable"
        embedding_dimension = 512
    RecognitionEngineFactory.get_engine = staticmethod(lambda: _UnavailableEngine())

import uvicorn
uvicorn.run(app, host="127.0.0.1", port=18221, log_level="warning")
