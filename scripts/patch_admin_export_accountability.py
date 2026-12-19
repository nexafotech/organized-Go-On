import os

def patch_export_service():
    with open('app/services/admin_export_service.py', 'r', encoding='utf-8') as f:
        content = f.read()

    newline = '\r\n' if '\r\n' in content else '\n'

    # Add CSV media type and renderer
    if 'render_admin_csv' not in content:
        csv_code = '''def render_admin_csv(payload: AdminExportPayload) -> bytes:
    """Renders AdminExportPayload into UTF-8-SIG encoded CSV bytes."""
    import io, csv
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([f"# {payload.title}"])
    for k, v in payload.meta.items():
        writer.writerow([f"# {k}: {v}"])
    writer.writerow([])
    for table in payload.tables:
        if table.title:
            writer.writerow([f"## {table.title}"])
        writer.writerow(table.headers)
        for row in table.rows:
            writer.writerow([str(val) if val is not None else "" for val in row])
        writer.writerow([])
    return output.getvalue().encode("utf-8-sig")

'''
        content = content.replace('def render_admin_excel(payload: AdminExportPayload) -> bytes:', csv_code + 'def render_admin_excel(payload: AdminExportPayload) -> bytes:')

    # Add _build_accountability_payload
    if 'def _build_accountability_payload' not in content:
        accountability_builder = '''def _build_accountability_payload(db: Session, params: Dict[str, Any], meta: Dict[str, str]) -> AdminExportPayload:
    from app.api.admin_faculty_accountability import get_accountability_register
    reg = get_accountability_register(
        date=params.get("date"),
        date_from=params.get("date_from"),
        date_to=params.get("date_to"),
        institution=params.get("institution"),
        department=params.get("department"),
        academic_year=params.get("academic_year"),
        class_id=params.get("class_id"),
        subject_id=params.get("subject_id"),
        scheduled_faculty_id=params.get("scheduled_faculty_id"),
        marked_faculty_id=params.get("marked_faculty_id"),
        completion_status=params.get("status") or params.get("completion_status") or "ALL",
        search=params.get("search"),
        page=1,
        page_size=params.get("limit", 2000),
        sort_by="date",
        sort_order="desc",
        db=db,
    )
    items = reg.get("items", [])

    headers = [
        "Date", "Period", "Class Section", "Subject", "Scheduled Faculty",
        "Marking Faculty", "Substitute?", "Status", "Present", "Absent", "OD",
        "Expected", "Submitted At", "Last Modified By"
    ]
    rows = []
    for it in items:
        rows.append([
            it.get("date", ""),
            it.get("period_name", ""),
            it.get("class_name", ""),
            f"{it.get('subject_code', '')} - {it.get('subject_name', '')}",
            f"{it.get('scheduled_faculty_name', '')} ({it.get('scheduled_faculty_employee_id', '')})",
            it.get("marked_faculty_name", ""),
            "Yes (" + it.get("substitute_faculty_name", "") + ")" if it.get("is_substitute") else "No",
            it.get("completion_status", ""),
            it.get("present_count", 0),
            it.get("absent_count", 0),
            it.get("od_count", 0),
            it.get("total_expected_students", 0),
            it.get("first_submitted_at") or "Pending",
            it.get("last_modified_by_name") or "None",
        ])

    table = ExportTable(
        title=f"Attendance Tracking & Faculty Accountability Register ({len(rows)} Records)",
        headers=headers,
        rows=rows,
    )

    return AdminExportPayload(
        page="faculty-accountability",
        title="Class-Wise Attendance Tracking & Faculty Accountability Report",
        filename_prefix="go_on_faculty_accountability",
        meta=meta,
        tables=[table],
        is_landscape=True,
    )

'''
        # Insert before build_export_payload
        idx = content.find('def build_export_payload(')
        if idx != -1:
            content = content[:idx] + accountability_builder + content[idx:]

    # Dispatch inside build_export_payload
    if 'page_norm in ("faculty-accountability", "accountability")' not in content:
        dispatch_code = '''        return _build_audit_payload(db, params, meta)
    elif page_norm in ("faculty-accountability", "accountability"):
        return _build_accountability_payload(db, params, meta)'''
        content = content.replace('        return _build_audit_payload(db, params, meta)', dispatch_code)

    with open('app/services/admin_export_service.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("admin_export_service.py patched successfully.")


def patch_admin_export_api():
    with open('app/api/admin_export.py', 'r', encoding='utf-8') as f:
        content = f.read()

    newline = '\r\n' if '\r\n' in content else '\n'

    # Add render_admin_csv import
    if 'render_admin_csv' not in content:
        content = content.replace(
            'from app.services.admin_export_service import (\n    PDF_MEDIA_TYPE,\n    XLSX_MEDIA_TYPE,\n    build_export_payload,\n    render_admin_excel,\n    render_admin_pdf,\n)'.replace('\n', newline),
            'from app.services.admin_export_service import (\n    PDF_MEDIA_TYPE,\n    XLSX_MEDIA_TYPE,\n    build_export_payload,\n    render_admin_excel,\n    render_admin_pdf,\n    render_admin_csv,\n)'.replace('\n', newline)
        )

    # Add supported pages
    if '"faculty-accountability"' not in content:
        content = content.replace(
            '    "app-updates",\n    "app_updates",\n}'.replace('\n', newline),
            '    "app-updates",\n    "app_updates",\n    "faculty-accountability",\n    "accountability",\n}'.replace('\n', newline)
        )

    # Format handling (csv)
    if 'elif norm_fmt in ("csv",):' not in content:
        old_fmt = '''    if norm_fmt in ("excel", "xlsx"):
        export_format = "excel"
        media_type = XLSX_MEDIA_TYPE
        ext = "xlsx"
    elif norm_fmt == "pdf":
        export_format = "pdf"
        media_type = PDF_MEDIA_TYPE
        ext = "pdf"
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported export format \'{fmt}\'. Must be \'pdf\' or \'excel\'.",
        )'''

        new_fmt = '''    if norm_fmt in ("excel", "xlsx"):
        export_format = "excel"
        media_type = XLSX_MEDIA_TYPE
        ext = "xlsx"
    elif norm_fmt in ("csv",):
        export_format = "csv"
        media_type = "text/csv; charset=utf-8"
        ext = "csv"
    elif norm_fmt == "pdf":
        export_format = "pdf"
        media_type = PDF_MEDIA_TYPE
        ext = "pdf"
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported export format \'{fmt}\'. Must be \'pdf\', \'excel\', or \'csv\'.",
        )'''
        content = content.replace(old_fmt.replace('\n', newline), new_fmt.replace('\n', newline))

    # Render handling
    if 'elif export_format == "csv":' not in content:
        old_render = '''        if export_format == "excel":
            content_bytes = render_admin_excel(payload)
        else:
            content_bytes = render_admin_pdf(payload)'''

        new_render = '''        if export_format == "excel":
            content_bytes = render_admin_excel(payload)
        elif export_format == "csv":
            content_bytes = render_admin_csv(payload)
        else:
            content_bytes = render_admin_pdf(payload)'''
        content = content.replace(old_render.replace('\n', newline), new_render.replace('\n', newline))

    with open('app/api/admin_export.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("admin_export.py patched successfully.")


if __name__ == '__main__':
    patch_export_service()
    patch_admin_export_api()
