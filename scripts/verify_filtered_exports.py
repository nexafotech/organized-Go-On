import os
import requests
import openpyxl
import pdfplumber

API_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "12345678"})
token = login_resp.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

print("1. Verifying Excel Export for Absent-only filter...")
resp_abs = requests.get(f"{API_URL}/api/v1/hod/reports/attendance/excel?from_date=2026-10-24&to_date=2026-10-24&status=Absent", headers=headers)
assert resp_abs.status_code == 200
abs_excel_path = os.path.join(ARTIFACT_DIR, "hod_attendance_export_absent_only.xlsx")
with open(abs_excel_path, "wb") as f:
    f.write(resp_abs.content)

wb = openpyxl.load_workbook(abs_excel_path)
ws_det = wb["Detailed Records"]
# max_row = Title + Filter Info + Blank + Header (4 rows) + 1 record = 5 rows
print(f"   Max row in absent-only Excel: {ws_det.max_row} (expected 5)")
assert ws_det.max_row == 5
print(f"   Record row: {[cell.value for cell in ws_det[5]]}")
assert ws_det[5][8].value == "ABSENT"

print("2. Verifying PDF Export for Search 'Abishek'...")
resp_search = requests.get(f"{API_URL}/api/v1/hod/reports/attendance/pdf?from_date=2026-10-24&to_date=2026-10-24&search=Abishek", headers=headers)
assert resp_search.status_code == 200
search_pdf_path = os.path.join(ARTIFACT_DIR, "hod_attendance_export_search_abishek.pdf")
with open(search_pdf_path, "wb") as f:
    f.write(resp_search.content)

with pdfplumber.open(search_pdf_path) as pdf:
    print(f"   PDF pages: {len(pdf.pages)}")
    text = pdf.pages[0].extract_text()
    assert "ABISHEK" in text.upper()
    print("   Verified student name 'ABISHEK' in PDF text!")

print("3. Verifying Excel Export for Confirmed Substitutions only...")
resp_conf_sub = requests.get(f"{API_URL}/api/v1/hod/reports/substitutions/excel?status=CONFIRMED", headers=headers)
assert resp_conf_sub.status_code == 200
conf_sub_excel_path = os.path.join(ARTIFACT_DIR, "hod_substitutions_export_confirmed_only.xlsx")
with open(conf_sub_excel_path, "wb") as f:
    f.write(resp_conf_sub.content)

wb_sub = openpyxl.load_workbook(conf_sub_excel_path)
ws_sub = wb_sub["Faculty Substitutions"]
# Header (4 rows) + 1 record = 5 rows
print(f"   Max row in confirmed-only substitutions Excel: {ws_sub.max_row} (expected 5)")
assert ws_sub.max_row == 5
print(f"   Sub record row: {[cell.value for cell in ws_sub[5]]}")
assert ws_sub[5][7].value == "CONFIRMED"

print("\nALL FILTERED EXPORT INSPECTIONS PASSED WITH 100% FIDELITY!")
