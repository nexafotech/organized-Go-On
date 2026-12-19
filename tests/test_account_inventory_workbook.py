import pytest
pytestmark = pytest.mark.institutional

"""
Automated Pytest for Account Inventory and Credential Access Excel Workbook.
"""

import os
import openpyxl
from app.core.database import SessionLocal
from app.models.user import User

WORKBOOK_PATH = os.path.abspath(r"reports/go-On_Complete_Account_Inventory_and_Credential_Access.xlsx")
pytestmark = [
    pytest.mark.institutional,
    pytest.mark.skipif(
        not os.path.exists(WORKBOOK_PATH),
        reason="Missing fixture: reports/go-On_Complete_Account_Inventory_and_Credential_Access.xlsx",
    ),
]

def test_workbook_file_exists():
    assert os.path.exists(WORKBOOK_PATH), f"Workbook not found at {WORKBOOK_PATH}"
    assert os.path.getsize(WORKBOOK_PATH) > 20000

def test_workbook_sheets():
    wb = openpyxl.load_workbook(WORKBOOK_PATH, read_only=True)
    expected_sheets = [
        "Account Inventory",
        "Administrator Accounts",
        "Account Access & Recovery",
        "Data Quality & Exceptions",
        "Summary"
    ]
    for s in expected_sheets:
        assert s in wb.sheetnames, f"Missing sheet: {s}"
    wb.close()

def test_sheet1_user_count_matches_db():
    wb = openpyxl.load_workbook(WORKBOOK_PATH, data_only=True)
    ws = wb["Account Inventory"]
    
    db = SessionLocal()
    try:
        user_count = db.query(User).count()
    finally:
        db.close()

    sheet_rows = 0
    for r in range(5, ws.max_row + 1):
        if ws.cell(row=r, column=1).value is not None:
            sheet_rows += 1

    assert sheet_rows == user_count, f"Row count {sheet_rows} != db count {user_count}"
    wb.close()

def test_no_secrets_leaked():
    wb = openpyxl.load_workbook(WORKBOOK_PATH, data_only=True)
    forbidden = ["$2b$", "$2a$", "sha256", "secret_key", "Bearer ey", "dev-secret-key"]
    for name in wb.sheetnames:
        sheet = wb[name]
        for row in sheet.iter_rows(values_only=True):
            for cell_val in row:
                if cell_val is not None:
                    c_str = str(cell_val)
                    for f in forbidden:
                        assert f not in c_str, f"Found secret pattern '{f}' in sheet {name}"
    wb.close()

def test_summary_kpis():
    wb = openpyxl.load_workbook(WORKBOOK_PATH, data_only=True)
    ws = wb["Summary"]
    assert ws["C5"].value == 442
    assert ws["E5"].value == 115
    wb.close()
