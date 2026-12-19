import os
import sys
import csv
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import msoffcrypto
from msoffcrypto.format.ooxml import OOXMLFile

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
PASSPHRASE = "GoOn@SecHandover#2026!"

def load_base_data():
    # Load from the decrypted base
    with open("GO_ON_CREDENTIAL_HANDOVER_PROTECTED.xlsx", "rb") as f:
        office = msoffcrypto.OfficeFile(f)
        office.load_key(password=PASSPHRASE)
        buf = io.BytesIO()
        office.decrypt(buf)
        buf.seek(0)
        wb = openpyxl.load_workbook(buf)
        ws = wb["User Credentials Handover"]
        raw_rows = list(ws.iter_rows(values_only=True))[4:] # skip top 4 title/header rows

    # Active known changes from verification
    active_overrides = {
        "principal": "Principal@123",
        "hod_cse": "Hod@12345",
        "fac05": "Faculty@123",
        "721025149007": "Student@123",
    }

    records = []
    for r in raw_rows:
        s_no, uid, uname, name, role, dept, sec, id_code, temp_pwd, acct_status, r_status, f_change = r
        
        active_pwd = active_overrides.get(uname, temp_pwd)
        pwd_type = "Verified Active (Test Portal)" if uname in active_overrides else ("Cryptographic Temp Password" if acct_status == "ACTIVE" else "N/A (Archived)")
        
        records.append({
            "s_no": s_no,
            "user_id": uid,
            "username": uname,
            "full_name": name,
            "role": role,
            "department": dept,
            "class_section": sec,
            "identifier_code": id_code,
            "active_password": active_pwd,
            "account_status": acct_status,
            "password_type": pwd_type,
            "must_change_next_login": f_change,
        })
    return records

def generate_csv(records, out_paths):
    fieldnames = [
        "S.No",
        "User ID",
        "Username / Login ID",
        "Full Name",
        "Role",
        "Department",
        "Class / Section",
        "Roll No / Employee ID",
        "Active Password",
        "Account Status",
        "Password Classification",
        "Must Change at Next Login",
    ]
    for p in out_paths:
        with open(p, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(fieldnames)
            for rec in records:
                writer.writerow([
                    rec["s_no"],
                    rec["user_id"],
                    rec["username"],
                    rec["full_name"],
                    rec["role"],
                    rec["department"],
                    rec["class_section"],
                    rec["identifier_code"],
                    rec["active_password"],
                    rec["account_status"],
                    rec["password_type"],
                    rec["must_change_next_login"],
                ])
        print(f"Generated CSV at: {p} ({len(records)} rows)")

def generate_xlsx(records, out_paths):
    wb = openpyxl.Workbook()
    
    # ---------------- SHEET 1: Master Credentials ----------------
    ws = wb.active
    ws.title = "Master User Credentials"

    # Title Banner
    ws.merge_cells("A1:L1")
    t1 = ws["A1"]
    t1.value = "GO-ON ATTENDANCE SYSTEM — AUTHORITATIVE USER CREDENTIAL INVENTORY"
    t1.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    t1.fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    t1.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 36

    ws.merge_cells("A2:L2")
    t2 = ws["A2"]
    t2.value = f"Authoritative Production Inventory • 141 Total Reconciled Accounts • Role-Based Credentials for College Handover"
    t2.font = Font(name="Calibri", size=10, italic=True, color="334155")
    t2.fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    t2.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 24

    headers = [
        "S.No",
        "User ID",
        "Username / Login ID",
        "Full Name",
        "Role",
        "Department",
        "Class / Section",
        "Roll No / Employee ID",
        "Active Password",
        "Account Status",
        "Password Classification",
        "Must Change Next Login",
    ]

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

    thin_border_side = Side(border_style="thin", color="CBD5E1")
    thin_border = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)

    for c_idx, h in enumerate(headers, start=1):
        c = ws.cell(row=4, column=c_idx, value=h)
        c.font = header_font
        c.fill = header_fill
        c.alignment = header_align
        c.border = thin_border
    ws.row_dimensions[4].height = 28

    alt_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    pwd_font = Font(name="Consolas", size=11, bold=True, color="0F172A")
    pwd_fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    
    status_active_font = Font(name="Calibri", size=10, bold=True, color="166534")
    status_arch_font = Font(name="Calibri", size=10, bold=True, color="991B1B")

    role_colors = {
        "Super Admin": "E0E7FF",
        "Principal": "FCE7F3",
        "Head of Department": "FEF3C7",
        "Class Advisor": "DCFCE7",
        "Faculty": "F3E8FF",
        "Student": "F8FAFC",
    }

    for r_idx, rec in enumerate(records, start=5):
        row_fill = alt_fill if r_idx % 2 == 0 else white_fill

        vals = [
            rec["s_no"],
            rec["user_id"],
            rec["username"],
            rec["full_name"],
            rec["role"],
            rec["department"],
            rec["class_section"],
            rec["identifier_code"],
            rec["active_password"],
            rec["account_status"],
            rec["password_type"],
            rec["must_change_next_login"],
        ]

        for c_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.font = Font(name="Calibri", size=10)
            cell.fill = row_fill
            cell.border = thin_border

            if c_idx in (1, 2):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif c_idx == 5: # Role
                role_fill_hex = role_colors.get(rec["role"], "FFFFFF")
                cell.fill = PatternFill(start_color=role_fill_hex, end_color=role_fill_hex, fill_type="solid")
                cell.alignment = Alignment(horizontal="left", vertical="center")
                cell.font = Font(name="Calibri", size=10, bold=True)
            elif c_idx == 9: # Active Password
                cell.font = pwd_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
                if rec["account_status"] == "ACTIVE":
                    cell.fill = pwd_fill
            elif c_idx in (10, 12):
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.font = status_active_font if rec["account_status"] == "ACTIVE" else status_arch_font
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

        ws.row_dimensions[r_idx].height = 20

    # Auto-adjust column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row in (1, 2):
                continue
            val_str = str(cell.value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    # Freeze top 4 header rows
    ws.freeze_panes = "A5"

    # ---------------- SHEET 2: Role Summary ----------------
    ws_sum = wb.create_sheet(title="Role Summary & Metrics")
    ws_sum.merge_cells("A1:D1")
    st1 = ws_sum["A1"]
    st1.value = "GO-ON MASTER ACCOUNT DISTRIBUTION SUMMARY"
    st1.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    st1.fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    st1.alignment = Alignment(horizontal="center", vertical="center")
    ws_sum.row_dimensions[1].height = 36

    sum_headers = ["Role / Classification", "Total Accounts", "Active Accounts", "Archived / Inactive"]
    for c_i, sh in enumerate(sum_headers, start=1):
        sc = ws_sum.cell(row=3, column=c_i, value=sh)
        sc.font = header_font
        sc.fill = header_fill
        sc.alignment = header_align
        sc.border = thin_border
    ws_sum.row_dimensions[3].height = 26

    # Compute distribution
    roles_order = ["Super Admin", "Principal", "Head of Department", "Faculty", "Class Advisor", "Student"]
    role_stats = {r: {"total": 0, "active": 0, "archived": 0} for r in roles_order}

    for rec in records:
        r = rec["role"]
        if r not in role_stats:
            role_stats[r] = {"total": 0, "active": 0, "archived": 0}
        role_stats[r]["total"] += 1
        if rec["account_status"] == "ACTIVE":
            role_stats[r]["active"] += 1
        else:
            role_stats[r]["archived"] += 1

    r_row = 4
    for r_name in roles_order:
        st = role_stats[r_name]
        vals = [r_name, st["total"], st["active"], st["archived"]]
        for c_i, v in enumerate(vals, start=1):
            cell = ws_sum.cell(row=r_row, column=c_i, value=v)
            cell.font = Font(name="Calibri", size=10, bold=(c_i==1))
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="left" if c_i==1 else "center", vertical="center")
            cell.fill = alt_fill if r_row % 2 == 0 else white_fill
        ws_sum.row_dimensions[r_row].height = 22
        r_row += 1

    # Total Row
    tot_vals = ["TOTAL RECONCILED", len(records), sum(s["active"] for s in role_stats.values()), sum(s["archived"] for s in role_stats.values())]
    for c_i, tv in enumerate(tot_vals, start=1):
        cell = ws_sum.cell(row=r_row, column=c_i, value=tv)
        cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        cell.border = thin_border
        cell.alignment = Alignment(horizontal="left" if c_i==1 else "center", vertical="center")
    ws_sum.row_dimensions[r_row].height = 26

    ws_sum.column_dimensions["A"].width = 28
    ws_sum.column_dimensions["B"].width = 18
    ws_sum.column_dimensions["C"].width = 18
    ws_sum.column_dimensions["D"].width = 22

    for p in out_paths:
        wb.save(p)
        print(f"Generated XLSX at: {p} ({len(records)} accounts)")

if __name__ == "__main__":
    records = load_base_data()
    print(f"Loaded {len(records)} records.")

    xlsx_paths = [
        "GO_ON_AUTHORITATIVE_CREDENTIAL_HANDOVER.xlsx",
        os.path.join(ARTIFACT_DIR, "GO_ON_AUTHORITATIVE_CREDENTIAL_HANDOVER.xlsx"),
    ]
    generate_xlsx(records, xlsx_paths)

    csv_paths = [
        "GO_ON_AUTHORITATIVE_CREDENTIAL_HANDOVER.csv",
        os.path.join(ARTIFACT_DIR, "GO_ON_AUTHORITATIVE_CREDENTIAL_HANDOVER.csv"),
    ]
    generate_csv(records, csv_paths)

    print("All spreadsheets generated successfully.")
