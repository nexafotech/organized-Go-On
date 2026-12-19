# 1. Fix app/services/admin_export_service.py
with open("app/services/admin_export_service.py", "r", encoding="utf-8") as f:
    code = f.read()

payload_functions = '''

# 20. Principal Management
def _build_principal_management_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(User, Faculty)
        .outerjoin(Faculty, Faculty.user_id == User.id)
        .filter(User.role == UserRole.PRINCIPAL)
    )

    inst_filter = params.get("institution")
    if inst_filter and inst_filter.strip():
        query = query.filter(Faculty.department == inst_filter.strip())

    search_filter = params.get("search")
    if search_filter and search_filter.strip():
        s = f"%{search_filter.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(User.username).like(s),
                func.lower(User.email).like(s),
                func.lower(Faculty.full_name).like(s),
                func.lower(Faculty.employee_id).like(s),
                func.lower(Faculty.department).like(s),
            )
        )

    principals = query.order_by(User.id.asc()).all()

    headers = [
        "User ID",
        "Full Name",
        "Employee ID",
        "Username",
        "Institution / College",
        "Email",
        "Phone",
        "Status",
        "Created At",
    ]

    rows = []
    for idx, (u, f) in enumerate(principals, 1):
        status_str = "ACTIVE" if u.is_active else "INACTIVE"
        rows.append([
            u.id,
            f.full_name if f else "—",
            f.employee_id if f else "—",
            u.username,
            f.department if f and f.department else "Main Campus",
            u.email or "—",
            f.phone if f and f.phone else "—",
            status_str,
            _format_dt(u.created_at, False),
        ])

    meta["Total Principals"] = str(len(rows))
    meta["Active Principals"] = str(sum(1 for r in rows if r[7] == "ACTIVE"))
    if inst_filter:
        meta["Filter Institution"] = inst_filter

    return AdminExportPayload(
        page="principal-management",
        title="go-On Super Admin — Principal Accounts & Institutional Scope",
        filename_prefix="go_on_principal_accounts",
        meta=meta,
        tables=[
            ExportTable(
                title="Institutional Principal Accounts",
                headers=headers,
                rows=rows,
                alignments=["center", "left", "center", "left", "left", "left", "center", "center", "center"],
                identifier_col_indices={0, 2}
            )
        ],
        is_landscape=True
    )


# 21. HOD Management
def _build_hod_management_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(User, Faculty)
        .outerjoin(Faculty, Faculty.user_id == User.id)
        .filter(User.role == UserRole.HOD)
    )

    dept_filter = params.get("department")
    if dept_filter and dept_filter.strip():
        query = query.filter(Faculty.department == dept_filter.strip())

    search_filter = params.get("search")
    if search_filter and search_filter.strip():
        s = f"%{search_filter.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(User.username).like(s),
                func.lower(User.email).like(s),
                func.lower(Faculty.full_name).like(s),
                func.lower(Faculty.employee_id).like(s),
                func.lower(Faculty.department).like(s),
            )
        )

    hods = query.order_by(User.id.asc()).all()

    headers = [
        "User ID",
        "Full Name",
        "Employee ID",
        "Username",
        "Assigned Department",
        "Email",
        "Phone",
        "Status",
        "Created At",
    ]

    rows = []
    for idx, (u, f) in enumerate(hods, 1):
        status_str = "ACTIVE" if u.is_active else "INACTIVE"
        rows.append([
            u.id,
            f.full_name if f else "—",
            f.employee_id if f else "—",
            u.username,
            f.department if f and f.department else "—",
            u.email or "—",
            f.phone if f and f.phone else "—",
            status_str,
            _format_dt(u.created_at, False),
        ])

    meta["Total HODs"] = str(len(rows))
    meta["Active HODs"] = str(sum(1 for r in rows if r[7] == "ACTIVE"))
    if dept_filter:
        meta["Filter Department"] = dept_filter

    return AdminExportPayload(
        page="hod-management",
        title="go-On Super Admin — Head of Department (HOD) Accounts",
        filename_prefix="go_on_hod_accounts",
        meta=meta,
        tables=[
            ExportTable(
                title="Departmental HOD Accounts",
                headers=headers,
                rows=rows,
                alignments=["center", "left", "center", "left", "left", "left", "center", "center", "center"],
                identifier_col_indices={0, 2}
            )
        ],
        is_landscape=True
    )
'''

if "def _build_principal_management_payload(" not in code:
    code += payload_functions
    with open("app/services/admin_export_service.py", "w", encoding="utf-8") as f:
        f.write(code)
    print("Appended _build_principal_management_payload to admin_export_service.py")
else:
    print("Already in admin_export_service.py")


# 2. Fix router dependencies in app/api/principal.py
with open("app/api/principal.py", "r", encoding="utf-8") as f:
    p_code = f.read()

p_code = p_code.replace(
    'router = APIRouter(prefix="/principal", tags=["Principal Dashboard"], dependencies=[Depends(require_principal)])',
    'router = APIRouter(prefix="/principal", tags=["Principal Dashboard"], dependencies=[Depends(require_principal_or_admin)])'
)

with open("app/api/principal.py", "w", encoding="utf-8") as f:
    f.write(p_code)
print("Updated APIRouter dependencies in principal.py")


# 3. Fix router dependencies in app/api/hod.py
with open("app/api/hod.py", "r", encoding="utf-8") as f:
    h_code = f.read()

h_code = h_code.replace(
    'router = APIRouter(prefix="/hod", tags=["HOD Department Operations"], dependencies=[Depends(require_hod)])',
    'router = APIRouter(prefix="/hod", tags=["HOD Department Operations"], dependencies=[Depends(require_hod_or_admin)])'
)

with open("app/api/hod.py", "w", encoding="utf-8") as f:
    f.write(h_code)
print("Updated APIRouter dependencies in hod.py")
