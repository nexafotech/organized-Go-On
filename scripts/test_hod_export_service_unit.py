import sys, os
sys.path.insert(0, os.path.abspath('.'))
from app.core.database import SessionLocal
import app.services.hod_export_service as hes
from openpyxl import load_workbook
import pdfplumber
import io

db = SessionLocal()
dept = "CSE Cyber Security"

print("1. Testing build_hod_attendance_dataset...")
att_data = hes.build_hod_attendance_dataset(db, dept, from_date="2026-10-24", to_date="2026-10-24")
print(f"   Records: {att_data['records_count']}, Students: {att_data['total_students']}, Sessions: {att_data['total_sessions']}, Rate: {att_data['attendance_rate']}%")
assert att_data['records_count'] == 190
assert att_data['total_students'] == 63

print("2. Testing build_hod_substitutions_dataset...")
sub_data = hes.build_hod_substitutions_dataset(db, dept)
print(f"   Substitutions: {sub_data['records_count']}")
assert sub_data['records_count'] == 4

print("3. Testing export_hod_attendance_excel...")
xlsx_bytes = hes.export_hod_attendance_excel(db, dept, from_date="2026-10-24", to_date="2026-10-24")
wb = load_workbook(io.BytesIO(xlsx_bytes))
print(f"   Excel sheets: {wb.sheetnames}, size: {len(xlsx_bytes)} bytes")
assert "Report Summary" in wb.sheetnames and "Detailed Records" in wb.sheetnames

print("4. Testing export_hod_attendance_pdf...")
pdf_bytes = hes.export_hod_attendance_pdf(db, dept, from_date="2026-10-24", to_date="2026-10-24")
with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
    print(f"   PDF pages: {len(pdf.pages)}, size: {len(pdf_bytes)} bytes")
    assert len(pdf.pages) >= 1

print("5. Testing export_hod_substitutions_excel...")
sub_xlsx = hes.export_hod_substitutions_excel(db, dept)
wb_sub = load_workbook(io.BytesIO(sub_xlsx))
print(f"   Sub Excel sheets: {wb_sub.sheetnames}, size: {len(sub_xlsx)} bytes")
assert "Faculty Substitutions" in wb_sub.sheetnames

print("6. Testing export_hod_substitutions_pdf...")
sub_pdf = hes.export_hod_substitutions_pdf(db, dept)
with pdfplumber.open(io.BytesIO(sub_pdf)) as pdf:
    print(f"   Sub PDF pages: {len(pdf.pages)}, size: {len(sub_pdf)} bytes")
    assert len(pdf.pages) >= 1

db.close()
print("ALL HOD EXPORT SERVICE TESTS PASSED!")
