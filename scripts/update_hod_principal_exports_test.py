with open("tests/test_hod_principal_exports.py", "r", encoding="utf-8") as f:
    content = f.read()

target = '# =============================================================================\r\n# 3. Principal Panel Reports Exports'
if target not in content:
    target = '# =============================================================================\n# 3. Principal Panel Reports Exports'

new_tests = '''# =============================================================================
# 2B. Super Admin: Support & Helpdesk Tickets Exports
# =============================================================================

def test_super_admin_export_support_tickets_excel(tokens):
    resp = client.get("/api/v1/admin/export/support-tickets/excel", headers=tokens["admin"])
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    assert "support_tickets" in resp.headers["content-disposition"].lower()
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    assert wb.active is not None
    assert wb.active.max_row >= 4


def test_super_admin_export_support_tickets_pdf(tokens):
    resp = client.get("/api/v1/admin/export/support-tickets/pdf", headers=tokens["admin"])
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/pdf")
    assert resp.content.startswith(b"%PDF-")
    assert len(resp.content) > 1000


def test_super_admin_export_support_tickets_filters(tokens):
    resp = client.get("/api/v1/admin/export/support-tickets/excel?status=NEW&priority=NORMAL", headers=tokens["admin"])
    assert resp.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    assert wb.active is not None


# =============================================================================
# 3. Principal Panel Reports Exports'''

content = content.replace(target, new_tests)

with open("tests/test_hod_principal_exports.py", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(content)

print("Updated tests/test_hod_principal_exports.py")
