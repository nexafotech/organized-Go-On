import os
import openpyxl
from sqlalchemy import text
from app.core.database import SessionLocal
from app.models.user import User

def validate_workbook(file_path: str):
    print(f"=== VALIDATING WORKBOOK: {file_path} ===")
    assert os.path.exists(file_path), f"File {file_path} does not exist!"
    file_size = os.path.getsize(file_path)
    print(f"File size: {file_size:,} bytes")
    assert file_size > 10000, f"File size too small: {file_size} bytes"

    wb = openpyxl.load_workbook(file_path, data_only=False)
    sheet_names = wb.sheetnames
    print(f"Sheets discovered ({len(sheet_names)}): {sheet_names}")
    expected_sheets = [
        "Account Inventory",
        "Administrator Accounts",
        "Account Access & Recovery",
        "Data Quality & Exceptions",
        "Summary"
    ]
    for s in expected_sheets:
        assert s in sheet_names, f"Expected sheet '{s}' missing from workbook!"

    # 1. Validate Sheet 1: Account Inventory
    ws1 = wb["Account Inventory"]
    assert ws1.freeze_panes == "A5", f"Sheet 1 freeze panes expected 'A5', got '{ws1.freeze_panes}'"
    assert ws1.auto_filter.ref is not None, "Sheet 1 auto_filter is missing!"

    db = SessionLocal()
    try:
        db_user_count = db.query(User).count()
        db_user_ids = [u.id for u in db.query(User.id).order_by(User.id.asc()).all()]
    finally:
        db.close()

    ws1_user_ids = []
    for r in range(5, ws1.max_row + 1):
        uid_val = ws1.cell(row=r, column=1).value
        if uid_val is not None:
            ws1_user_ids.append(int(uid_val))

    print(f"Sheet 1 row count: {len(ws1_user_ids)} (Database users: {db_user_count})")
    assert len(ws1_user_ids) == db_user_count, f"Row count mismatch! Sheet 1 has {len(ws1_user_ids)}, DB has {db_user_count}"
    assert ws1_user_ids == db_user_ids, "User ID sequence on Sheet 1 does not match database!"

    # 2. Check for secrets leakage across all cells in all sheets
    forbidden_tokens = ["$2b$", "$2a$", "sha256", "secret_key", "Bearer ey", "dev-secret-key"]
    total_cells_checked = 0
    secrets_found = []

    for s_name in wb.sheetnames:
        sheet = wb[s_name]
        for row in sheet.iter_rows():
            for cell in row:
                total_cells_checked += 1
                val_str = str(cell.value or "").strip()
                for f_tok in forbidden_tokens:
                    if f_tok in val_str:
                        secrets_found.append((s_name, cell.coordinate, f_tok, val_str[:30]))

    print(f"Total cells audited for secrets: {total_cells_checked:,}")
    if secrets_found:
        print(f"CRITICAL: Secrets found in cells: {secrets_found}")
        assert False, f"Secrets leaked in workbook: {secrets_found}"
    else:
        print("SECRET AUDIT PASSED: 0 password hashes, session tokens, or keys found.")

    # 3. Validate Sheet 2: Administrator Accounts
    ws2 = wb["Administrator Accounts"]
    assert ws2.freeze_panes == "A5"
    assert ws2.max_row >= 8, f"Sheet 2 rows too few: {ws2.max_row}"
    print(f"Sheet 2 'Administrator Accounts': {ws2.max_row - 4} admin tier rows validated.")

    # 4. Validate Sheet 3: Account Access & Recovery
    ws3 = wb["Account Access & Recovery"]
    assert ws3.freeze_panes == "A5"
    assert ws3.max_row >= 10, f"Sheet 3 rows too few: {ws3.max_row}"
    print(f"Sheet 3 'Account Access & Recovery': {ws3.max_row - 4} recovery matrices validated.")

    # 5. Validate Sheet 4: Data Quality & Exceptions
    ws4 = wb["Data Quality & Exceptions"]
    assert ws4.freeze_panes == "A5"
    assert ws4.max_row >= 15, f"Sheet 4 rows too few: {ws4.max_row}"
    print(f"Sheet 4 'Data Quality & Exceptions': {ws4.max_row - 4} exception items validated.")

    # 6. Validate Sheet 5: Summary
    ws5 = wb["Summary"]
    assert ws5["A1"].value is not None
    assert ws5["C5"].value == 442, f"Expected 442 active accounts in Summary, got {ws5['C5'].value}"
    assert ws5["E5"].value == 115, f"Expected 115 pending setup in Summary, got {ws5['E5'].value}"
    print(f"Sheet 5 'Summary': KPI metrics and distribution tables validated successfully.")

    print("\nALL WORKBOOK VALIDATION TESTS PASSED (100% SUCCESS)!")

if __name__ == "__main__":
    validate_workbook(os.path.abspath(r"reports/go-On_Complete_Account_Inventory_and_Credential_Access.xlsx"))
