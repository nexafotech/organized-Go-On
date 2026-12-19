"""
Patches admin_export_service.py, admin_export.py, admin_app.js, and admin_panel.html
to fully support 'support-tickets', 'principal-management', and 'hod-management'.
"""

# 1. Patch app/services/admin_export_service.py
with open("app/services/admin_export_service.py", "r", encoding="utf-8") as f:
    srv_code = f.read()

# Add import if missing
if "from app.models.hod import SupportTicket" not in srv_code:
    import_target = "from app.engines.attendance_engine import resolve_attendance_marker"
    import_repl = "from app.engines.attendance_engine import resolve_attendance_marker\r\nfrom app.models.hod import SupportTicket, TicketPriority, TicketStatus"
    srv_code = srv_code.replace(import_target, import_repl, 1)

# Add dispatch to build_export_payload
dispatch_target = 'elif page_norm in ("hod-management", "hod_management", "hod", "hods"):\r\n        return _build_hod_management_payload(db, params, meta)'
if dispatch_target not in srv_code:
    dispatch_target = 'elif page_norm in ("hod-management", "hod_management", "hod", "hods"):\n        return _build_hod_management_payload(db, params, meta)'

dispatch_repl = dispatch_target + '\r\n    elif page_norm in ("support-tickets", "support_tickets", "tickets", "ticket", "support", "helpdesk"):\r\n        return _build_support_tickets_payload(db, params, meta)'

if "support-tickets" not in srv_code:
    srv_code = srv_code.replace(dispatch_target, dispatch_repl, 1)

# Add _build_support_tickets_payload at the end of srv_code
support_tickets_builder = '''

# 22. Support & Helpdesk Tickets
def _build_support_tickets_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    query = (
        db.query(SupportTicket, User, Faculty)
        .outerjoin(User, User.id == SupportTicket.created_by_user_id)
        .outerjoin(Faculty, Faculty.user_id == User.id)
    )

    search_filter = params.get("search")
    if search_filter and search_filter.strip():
        s = f"%{search_filter.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(SupportTicket.ticket_number).like(s),
                func.lower(SupportTicket.title).like(s),
                func.lower(SupportTicket.department).like(s),
                func.lower(SupportTicket.institution).like(s),
                func.lower(SupportTicket.category).like(s),
            )
        )

    role_filter = params.get("role")
    if role_filter and role_filter.strip():
        query = query.filter(SupportTicket.creator_role == role_filter.strip().upper())

    status_filter = params.get("status")
    if status_filter and status_filter.strip():
        query = query.filter(SupportTicket.status == status_filter.strip().upper())

    priority_filter = params.get("priority")
    if priority_filter and priority_filter.strip():
        query = query.filter(SupportTicket.priority == priority_filter.strip().upper())

    dept_filter = params.get("department")
    if dept_filter and dept_filter.strip():
        query = query.filter(SupportTicket.department == dept_filter.strip())

    inst_filter = params.get("institution")
    if inst_filter and inst_filter.strip():
        query = query.filter(SupportTicket.institution == inst_filter.strip())

    tickets = query.order_by(SupportTicket.created_at.desc()).all()

    headers = [
        "Ticket #",
        "Institution",
        "Department",
        "Title & Description",
        "Category",
        "Priority",
        "Status",
        "Requester & Role",
        "Created At",
        "Last Updated",
    ]

    rows = []
    open_count = 0
    resolved_count = 0

    for t, u, f in tickets:
        status_val = t.status.value if hasattr(t.status, "value") else str(t.status)
        priority_val = t.priority.value if hasattr(t.priority, "value") else str(t.priority)
        category_val = t.category or "General Query"

        if status_val in ("NEW", "OPEN", "IN_PROGRESS", "WAITING_FOR_HOD", "WAITING_FOR_PRINCIPAL"):
            open_count += 1
        elif status_val in ("RESOLVED", "CLOSED"):
            resolved_count += 1

        # Requester display
        if f and f.full_name:
            requester_str = f"{f.full_name} ({t.creator_role})"
        elif u and u.username:
            requester_str = f"{u.username} ({t.creator_role})"
        elif t.created_by_user_id:
            requester_str = f"User #{t.created_by_user_id} ({t.creator_role})"
        else:
            requester_str = f"Unknown ({t.creator_role})"

        desc_snippet = t.title
        if t.description:
            desc_snippet = f"{t.title} — {t.description[:80]}..." if len(t.description) > 80 else f"{t.title} — {t.description}"

        rows.append([
            t.ticket_number,
            t.institution or "Main Campus",
            t.department or "—",
            desc_snippet,
            category_val,
            priority_val,
            status_val,
            requester_str,
            _format_dt(t.created_at, True),
            _format_dt(t.updated_at, True),
        ])

    meta["Total Tickets"] = str(len(rows))
    meta["Open / In Progress"] = str(open_count)
    meta["Resolved / Closed"] = str(resolved_count)

    if search_filter:
        meta["Filter Search"] = search_filter
    if status_filter:
        meta["Filter Status"] = status_filter
    if priority_filter:
        meta["Filter Priority"] = priority_filter
    if dept_filter:
        meta["Filter Department"] = dept_filter

    return AdminExportPayload(
        page="support-tickets",
        title="go-On Super Admin — Support & Helpdesk Inbox",
        filename_prefix="go_on_support_tickets",
        meta=meta,
        tables=[
            ExportTable(
                title="Support & Helpdesk Tickets Roster",
                headers=headers,
                rows=rows,
                alignments=["center", "left", "left", "left", "center", "center", "center", "left", "center", "center"],
                identifier_col_indices={0}
            )
        ],
        is_landscape=True
    )
'''

if "_build_support_tickets_payload" not in srv_code:
    srv_code = srv_code.strip() + support_tickets_builder + "\r\n"

with open("app/services/admin_export_service.py", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(srv_code)

print("Updated app/services/admin_export_service.py")


# 2. Patch app/api/admin_export.py
with open("app/api/admin_export.py", "r", encoding="utf-8") as f:
    api_code = f.read()

# Ensure SUPPORTED_PAGES has support-tickets
supported_pages_additions = '''    "support-tickets",
    "support_tickets",
    "tickets",
    "support",
    "helpdesk",
    "principal-management",
    "principal_management",
    "principals",
    "principal",
    "hod-management",
    "hod_management",
    "hods",
    "hod",'''

if '"support-tickets"' not in api_code:
    api_code = api_code.replace('"hod_management",', '"hod_management",\r\n' + supported_pages_additions)

# Ensure PAGE_ALIASES has all variations
page_aliases_additions = '''    # Support tickets variations
    "support-tickets": "support-tickets",
    "support_tickets": "support-tickets",
    "supporttickets": "support-tickets",
    "tickets": "support-tickets",
    "ticket": "support-tickets",
    "support": "support-tickets",
    "helpdesk": "support-tickets",
    "help-desk": "support-tickets",

    # Principal & HOD management variations
    "principals": "principal-management",
    "principal": "principal-management",
    "principal_management": "principal-management",
    "principal-management": "principal-management",
    "principal-accounts": "principal-management",
    "principal_accounts": "principal-management",
    "principalaccounts": "principal-management",
    "hods": "hod-management",
    "hod": "hod-management",
    "hod_management": "hod-management",
    "hod-management": "hod-management",
    "hod-accounts": "hod-management",
    "hod_accounts": "hod-management",
    "hodaccounts": "hod-management",'''

target_alias = '# Principal & HOD management variations'
if target_alias in api_code and '"support-tickets": "support-tickets"' not in api_code:
    # replace that section
    end_of_block = '    "hod-management": "hod-management",'
    p_start = api_code.find(target_alias)
    p_end = api_code.find(end_of_block, p_start) + len(end_of_block)
    api_code = api_code[:p_start] + page_aliases_additions + api_code[p_end:]

# Ensure query parameters accept institution and priority
if 'institution: Optional[str] = Query(None,' not in api_code:
    param_target = 'department: Optional[str] = Query(None, description="Department filter"),'
    param_repl = 'department: Optional[str] = Query(None, description="Department filter"),\r\n    institution: Optional[str] = Query(None, description="Institution filter"),\r\n    priority: Optional[str] = Query(None, description="Priority filter"),'
    api_code = api_code.replace(param_target, param_repl)

if 'params["institution"] = institution' not in api_code:
    dict_target = 'if department:\r\n        params["department"] = department'
    if dict_target not in api_code:
        dict_target = 'if department:\n        params["department"] = department'
    dict_repl = dict_target + '\r\n    if institution:\r\n        params["institution"] = institution\r\n    if priority:\r\n        params["priority"] = priority'
    api_code = api_code.replace(dict_target, dict_repl)

with open("app/api/admin_export.py", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(api_code)

print("Updated app/api/admin_export.py")


# 3. Patch app/static/js/admin_app.js
with open("app/static/js/admin_app.js", "r", encoding="utf-8") as f:
    js_code = f.read()

# Add cases to collectPageExportParams
collect_target = "function collectPageExportParams(page) {\r\n    const params = new URLSearchParams();\r\n    switch (page) {"
if collect_target not in js_code:
    collect_target = "function collectPageExportParams(page) {\n    const params = new URLSearchParams();\n    switch (page) {"

cases_to_add = '''function collectPageExportParams(page) {
    const params = new URLSearchParams();
    switch (page) {
        case 'support-tickets':
        case 'support_tickets':
        case 'tickets': {
            const srch = document.getElementById('ticketSearchInput')?.value?.trim();
            const role = document.getElementById('ticketRoleFilter')?.value?.trim();
            const st = document.getElementById('ticketStatusFilter')?.value?.trim();
            const prio = document.getElementById('ticketPriorityFilter')?.value?.trim();
            const dept = document.getElementById('ticketDeptFilter')?.value?.trim();
            if (srch) params.append('search', srch);
            if (role) params.append('role', role);
            if (st) params.append('status', st);
            if (prio) params.append('priority', prio);
            if (dept) params.append('department', dept);
            break;
        }
        case 'principal-management':
        case 'principal_management':
        case 'principals': {
            const s = document.getElementById('principalSearchInput')?.value?.trim();
            const inst = document.getElementById('principalInstFilter')?.value?.trim();
            if (s) params.append('search', s);
            if (inst) params.append('institution', inst);
            break;
        }
        case 'hod-management':
        case 'hod_management':
        case 'hods': {
            const s = document.getElementById('hodSearchInput')?.value?.trim();
            const dept = document.getElementById('hodDeptFilter')?.value?.trim();
            if (s) params.append('search', s);
            if (dept) params.append('department', dept);
            break;
        }'''

if "case 'support-tickets':" not in js_code:
    js_code = js_code.replace(collect_target, cases_to_add)

# Ensure window.exportAdminReport = exportAdminPage
if "window.exportAdminReport" not in js_code:
    js_code += "\r\nwindow.exportAdminReport = exportAdminPage;\r\n"

with open("app/static/js/admin_app.js", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(js_code)

print("Updated app/static/js/admin_app.js")


# 4. Patch app/templates/admin_panel.html
with open("app/templates/admin_panel.html", "r", encoding="utf-8") as f:
    html_code = f.read()

# Check support-tickets header
tickets_header_target = '''                        <div class="d-flex align-center gap-2">
                            <button type="button" class="btn btn-outline-secondary" onclick="loadSupportTicketsTab()">
                                <i class="fa-solid fa-rotate mr-1"></i> Refresh Inbox
                            </button>
                        </div>'''

tickets_header_repl = '''                        <div class="d-flex align-center gap-2">
                            <div class="export-btn-group">
                                <button type="button" class="btn btn-sm btn-outline-danger btn-export-action" onclick="exportAdminPage('support-tickets', 'pdf')">
                                    <i class="fa-solid fa-file-pdf"></i> <span class="export-btn-text">PDF</span>
                                </button>
                                <button type="button" class="btn btn-sm btn-outline-success btn-export-action" onclick="exportAdminPage('support-tickets', 'excel')">
                                    <i class="fa-solid fa-file-excel"></i> <span class="export-btn-text">Excel</span>
                                </button>
                            </div>
                            <button type="button" class="btn btn-outline-secondary" onclick="loadSupportTicketsTab()">
                                <i class="fa-solid fa-rotate mr-1"></i> Refresh Inbox
                            </button>
                        </div>'''

if 'exportAdminPage(\'support-tickets\'' not in html_code and tickets_header_target in html_code:
    html_code = html_code.replace(tickets_header_target, tickets_header_repl)

# Replace any exportAdminReport with exportAdminPage in admin_panel.html
html_code = html_code.replace("exportAdminReport('principal-management'", "exportAdminPage('principal-management'")
html_code = html_code.replace("exportAdminReport('hod-management'", "exportAdminPage('hod-management'")

with open("app/templates/admin_panel.html", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(html_code)

print("Updated app/templates/admin_panel.html")
print("All patches completed successfully!")
