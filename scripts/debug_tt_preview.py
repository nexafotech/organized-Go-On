import sys
sys.path.insert(0, '.')
import json
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.database import Base
from app.models.academic import Period
from app.services.college_importer import (
    import_class_sections, import_subjects, import_faculty, import_timetable
)

engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
Base.metadata.create_all(bind=engine)
Session = sessionmaker(bind=engine)
db = Session()

# Add periods
for i in range(1, 8):
    db.add(Period(period_number=i, name=f"Period {i}", start_time=f"{8+i}:00", end_time=f"{9+i}:00"))
db.commit()

# 1. Classes & Subjects
with open("docs/bulk_import_validation/go_on_subjects_classes_import_valid.json", "r") as f:
    sc = json.load(f)
import_class_sections(db, sc["classes"], dry_run=False)
import_subjects(db, sc["subjects"], dry_run=False)

# 2. Faculty
with open("docs/bulk_import_validation/go_on_faculty_import_valid.json", "r") as f:
    fac = json.load(f)
import_faculty(db, fac, dry_run=False)

# 3. Timetable preview
with open("docs/bulk_import_validation/go_on_timetable_import_valid.json", "r") as f:
    tt = json.load(f)

res = import_timetable(db, tt, dry_run=True)
print("Timetable preview res:")
print("  success:", res.get("success"))
print("  can_import:", res.get("can_import"))
print("  valid_count:", res.get("valid_count"))
print("  error_count:", res.get("error_count"))
print("  errors:", res.get("errors")[:3])
print("  first 2 preview records:", res.get("records")[:2])
