code = """

def build_hod_students_dataset(
    db: Session,
    department: str,
    class_id: Optional[int] = None,
    search: Optional[str] = None,
    shortage_only: bool = False,
    semester: Optional[str] = None,
) -> Dict[str, Any]:
    \"\"\"Extracts department students with cumulative attendance, class, and shortage status.\"\"\"
    query = (
        db.query(Student)
        .outerjoin(ClassSection, Student.class_id == ClassSection.id)
        .filter(
            Student.department == department,
            Student.is_active == True,
            Student.is_deleted == False
        )
    )

    selected_class_name = "All Department Classes"
    if class_id:
        query = query.filter(Student.class_id == class_id)
        c_obj = db.query(ClassSection).filter(ClassSection.id == class_id).first()
        if c_obj:
            selected_class_name = c_obj.name

    if semester:
        query = query.filter(Student.semester == semester)

    if search and search.strip():
        search_term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(Student.full_name).like(search_term),
                func.lower(Student.roll_number).like(search_term),
                func.lower(Student.email).like(search_term)
            )
        )

    students = query.order_by(Student.roll_number.asc()).all()

    policy_engine = AttendancePolicyEngine(db)
    shortage_thresh = policy_engine.policy.minimum_percentage
    batch_att = policy_engine.calculate_students_attendance_batch([s.id for s in students])

    student_items = []
    shortage_count = 0
    for s in students:
        st_att = batch_att.get(s.id) or policy_engine.calculate_student_attendance(s.id)
        pct = st_att["percentage"]
        total_cls = st_att["total"]
        attended_cls = st_att["present"]
        is_shortage = pct < shortage_thresh and total_cls > 0
        if is_shortage:
            shortage_count += 1

        if shortage_only and not is_shortage:
            continue

        c_name = s.class_section.name if s.class_section else "—"
        year_str = (s.class_section.grade_level or s.class_section.academic_year or "—") if s.class_section else "—"

        student_items.append({
            "idx": len(student_items) + 1,
            "id": s.id,
            "roll_number": s.roll_number,
            "full_name": s.full_name,
            "email": s.email or "—",
            "phone": s.phone or "—",
            "class_id": s.class_id,
            "class_name": c_name,
            "year": year_str,
            "semester": s.semester or "—",
            "department": s.department,
            "attendance_percentage": pct,
            "total_classes": total_cls,
            "attended_classes": attended_cls,
            "is_shortage": is_shortage,
            "shortage_status": "Shortage (<75%)" if is_shortage else "Normal",
        })

    return {
        "department": department,
        "class_id": class_id,
        "class_name": selected_class_name,
        "search": search or "",
        "shortage_only": shortage_only,
        "total_students": len(student_items),
        "shortage_count": shortage_count,
        "items": student_items,
    }


def export_hod_students_excel(
    db: Session,
    department: str,
    class_id: Optional[int] = None,
    search: Optional[str] = None,
    shortage_only: bool = False,
    semester: Optional[str] = None,
) -> bytes:
    \"\"\"Generates formatted Excel workbook containing the active filtered student list.\"\"\"
    data = build_hod_students_dataset(
        db=db,
        department=department,
        class_id=class_id,
        search=search,
        shortage_only=shortage_only,
        semester=semester
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "Department Students"
    ws.views.sheetView[0].showGridLines = True

    header_fill = PatternFill(start_color="2B1A13", end_color="2B1A13", fill_type="solid")
    header_font = Font(name="Arial", size=11, bold=True, color="FFF8F0")
    title_font = Font(name="Arial", size=14, bold=True, color="2B1A13")
    sub_font = Font(name="Arial", size=10, italic=True, color="6B5B52")
    thin_border = Border(
        left=Side(style='thin', color='DCCFBF'),
        right=Side(style='thin', color='DCCFBF'),
        top=Side(style='thin', color='DCCFBF'),
        bottom=Side(style='thin', color='DCCFBF')
    )

    ws.merge_cells("A1:L1")
    ws["A1"] = f"go-On Student List — Department of {department}"
    ws["A1"].font = title_font
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    filter_desc = f"Class: {data['class_name']} | Shortage Only: {'Yes (<75%)' if shortage_only else 'No (All)'} | Search: {data['search'] or 'None'} | Total Records: {data['total_students']}"
    ws.merge_cells("A2:L2")
    ws["A2"] = f"Filter Scope: {filter_desc} | Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
    ws["A2"].font = sub_font
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    headers = [
        "#", "Roll Number", "Student Name", "Class / Section", "Year", "Semester",
        "Email", "Phone", "Attended", "Total Sessions", "Attendance Rate", "Status"
    ]
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    ws.row_dimensions[4].height = 24

    zebra_fill = PatternFill(start_color="F9F6F0", end_color="F9F6F0", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    red_font = Font(name="Arial", size=10, bold=True, color="DC2626")
    green_font = Font(name="Arial", size=10, bold=True, color="16A34A")

    if data["total_students"] == 0:
        ws.merge_cells("A5:L5")
        ws["A5"] = "No students found matching the specified filters."
        ws["A5"].alignment = Alignment(horizontal="center", vertical="center")
        ws["A5"].font = Font(name="Arial", size=11, italic=True, color="6B5B52")
        ws.row_dimensions[5].height = 28
    else:
        for row_idx, item in enumerate(data["items"], 5):
            fill = zebra_fill if row_idx % 2 == 1 else white_fill
            row_data = [
                item["idx"],
                item["roll_number"],
                item["full_name"],
                item["class_name"],
                item["year"],
                item["semester"],
                item["email"],
                item["phone"],
                item["attended_classes"],
                item["total_classes"],
                f"{item['attendance_percentage']:.1f}%",
                "Shortage Alert" if item["is_shortage"] else "Normal",
            ]
            for col_idx, val in enumerate(row_data, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=val)
                cell.fill = fill
                cell.border = thin_border
                cell.font = Font(name="Arial", size=10)
                if col_idx in (1, 2, 5, 6, 9, 10):
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                elif col_idx in (11, 12):
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                    cell.font = red_font if item["is_shortage"] else green_font
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center")
            ws.row_dimensions[row_idx].height = 20

    # Auto-adjust column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row > 2 and cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 3, 10)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_hod_students_pdf(
    db: Session,
    department: str,
    class_id: Optional[int] = None,
    search: Optional[str] = None,
    shortage_only: bool = False,
    semester: Optional[str] = None,
) -> bytes:
    \"\"\"Generates landscape A4 PDF containing the active filtered student list.\"\"\"
    data = build_hod_students_dataset(
        db=db,
        department=department,
        class_id=class_id,
        search=search,
        shortage_only=shortage_only,
        semester=semester
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=20,
        rightMargin=20,
        topMargin=20,
        bottomMargin=20
    )
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocTitle', parent=styles['Heading1'],
        fontName='Helvetica-Bold', fontSize=16, leading=20,
        textColor=colors.HexColor('#2B1A13'), alignment=TA_CENTER
    )
    sub_style = ParagraphStyle(
        'DocSub', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9.5, leading=13,
        textColor=colors.HexColor('#6B5B52'), alignment=TA_CENTER
    )
    cell_style = ParagraphStyle(
        'CellText', parent=styles['Normal'],
        fontName='Helvetica', fontSize=8, leading=10,
        textColor=colors.HexColor('#22150F')
    )
    cell_center = ParagraphStyle(
        'CellCenter', parent=styles['Normal'],
        fontName='Helvetica', fontSize=8, leading=10,
        textColor=colors.HexColor('#22150F'), alignment=TA_CENTER
    )
    cell_bold_center = ParagraphStyle(
        'CellBoldCenter', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=8, leading=10,
        textColor=colors.HexColor('#22150F'), alignment=TA_CENTER
    )

    elements = []
    elements.append(Paragraph(f"go-On Student List — Department of {department}", title_style))
    elements.append(Spacer(1, 4))

    filter_desc = f"Class: {data['class_name']} | Shortage Only: {'Yes (<75%)' if shortage_only else 'No (All)'} | Search: {data['search'] or 'None'} | Total Records: {data['total_students']}"
    elements.append(Paragraph(f"Filter Scope: {filter_desc}", sub_style))
    elements.append(Paragraph(f"Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} &nbsp;|&nbsp; Department of {department}", sub_style))
    elements.append(Spacer(1, 12))

    headers = ["#", "Roll Number", "Student Name", "Class / Section", "Year", "Sem", "Attended / Total", "Attendance %", "Status"]
    table_data = [[Paragraph(f"<b><font color='#FFF8F0'>{h}</font></b>", cell_center) for h in headers]]

    for item in data["items"]:
        is_short = item["is_shortage"]
        st_color = "#DC2626" if is_short else "#16A34A"
        st_text = "Shortage Alert" if is_short else "Normal"
        table_data.append([
            Paragraph(str(item["idx"]), cell_center),
            Paragraph(item["roll_number"], cell_bold_center),
            Paragraph(item["full_name"], cell_style),
            Paragraph(item["class_name"], cell_style),
            Paragraph(item["year"], cell_center),
            Paragraph(str(item["semester"]), cell_center),
            Paragraph(f"{item['attended_classes']} / {item['total_classes']}", cell_center),
            Paragraph(f"<font color='{st_color}'><b>{item['attendance_percentage']:.1f}%</b></font>", cell_center),
            Paragraph(f"<font color='{st_color}'><b>{st_text}</b></font>", cell_center),
        ])

    is_empty = (data["total_students"] == 0)
    if is_empty:
        table_data.append([Paragraph("No students found matching the specified filters.", cell_center)] + [Paragraph("", cell_style)] * 8)

    col_widths = [25, 85, 155, 175, 60, 35, 95, 80, 85]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
    ]
    if is_empty:
        t_style.append(('SPAN', (0, 1), (-1, 1)))
        t_style.append(('ALIGN', (0, 1), (-1, 1), 'CENTER'))
    else:
        for r_idx in range(1, len(table_data)):
            if r_idx % 2 == 1:
                t_style.append(('BACKGROUND', (0, r_idx), (-1, r_idx), colors.HexColor('#F9F6F0')))
    t.setStyle(TableStyle(t_style))
    elements.append(t)
    doc.build(elements)
    return buf.getvalue()
"""

with open("app/services/hod_export_service.py", "a", encoding="utf-8") as f:
    f.write(code)
print("Successfully appended student export functions to app/services/hod_export_service.py")
