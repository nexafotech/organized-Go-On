builder_code = '''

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

with open("app/services/admin_export_service.py", "r", encoding="utf-8") as f:
    content = f.read()

if "def _build_support_tickets_payload" not in content:
    content = content.strip() + builder_code + "\r\n"
    with open("app/services/admin_export_service.py", "w", encoding="utf-8", newline="\r\n") as f:
        f.write(content)
    print("Appended _build_support_tickets_payload successfully!")
else:
    print("Already present!")
