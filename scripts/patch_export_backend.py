import re

# 1. Patch app/services/principal_export_service.py
with open("app/services/principal_export_service.py", "r", encoding="utf-8") as f:
    pes_code = f.read()

# Fix colWidths in export_college_attendance_pdf
old_col_widths = "t = Table(table_data, colWidths=[30, 90, 80, 150, 100, 150, 70, 70])"
new_col_widths = "col_widths = [25, 85, 65, 110, 65, 120, 60, 110, 60]\n    t = Table(table_data, colWidths=col_widths, repeatRows=1)"

if old_col_widths in pes_code:
    pes_code = pes_code.replace(old_col_widths, new_col_widths)
    print("Fixed Table colWidths in export_college_attendance_pdf")

# Fix empty state handling in export_college_attendance_pdf
old_empty_pdf = """    if len(table_data) == 1:
        table_data.append([Paragraph("No attendance records recorded for this date.", td_center)] * 9)"""
new_empty_pdf = """    is_empty = (len(table_data) == 1)
    if is_empty:
        empty_row = [Paragraph("No attendance records recorded for this date.", td_center)] + [Paragraph("", td_center)] * 8
        table_data.append(empty_row)"""

if old_empty_pdf in pes_code:
    pes_code = pes_code.replace(old_empty_pdf, new_empty_pdf)
    print("Fixed empty state in export_college_attendance_pdf")

# Add SPAN to TableStyle if is_empty
old_style = """    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))"""

new_style = """    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]
    if is_empty:
        t_style.append(('SPAN', (0, 1), (-1, 1)))
    t.setStyle(TableStyle(t_style))"""

if old_style in pes_code:
    pes_code = pes_code.replace(old_style, new_style)
    print("Fixed table style SPAN in export_college_attendance_pdf")

# Fix empty state in export_college_attendance_excel
old_empty_excel = """        for c in range(1, 10):
            ws.cell(row=current_row, column=c).border = thin_border
        current_row += 1

    # Auto column width"""

new_empty_excel = """        for c in range(1, 10):
            ws.cell(row=current_row, column=c).border = thin_border
        current_row += 1

    if len(records) == 0:
        ws.merge_cells(f"A{current_row}:I{current_row}")
        cell = ws.cell(row=current_row, column=1, value="No attendance records recorded for this date.")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.font = Font(name="Arial", size=10, italic=True, color="6B5B52")
        for c in range(1, 10):
            ws.cell(row=current_row, column=c).border = thin_border
        current_row += 1

    # Auto column width"""

if old_empty_excel in pes_code:
    pes_code = pes_code.replace(old_empty_excel, new_empty_excel)
    print("Fixed empty state in export_college_attendance_excel")

# Fix empty state in export_department_performance_excel
old_dept_excel = """        for c in range(1, 8):
            ws.cell(row=current_row, column=c).border = thin_border
        current_row += 1

    for col in ws.columns:"""

new_dept_excel = """        for c in range(1, 8):
            ws.cell(row=current_row, column=c).border = thin_border
        current_row += 1

    if len(depts) == 0:
        ws.merge_cells(f"A{current_row}:G{current_row}")
        cell = ws.cell(row=current_row, column=1, value="No department performance records found.")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.font = Font(name="Arial", size=10, italic=True, color="6B5B52")
        for c in range(1, 8):
            ws.cell(row=current_row, column=c).border = thin_border
        current_row += 1

    for col in ws.columns:"""

if old_dept_excel in pes_code:
    pes_code = pes_code.replace(old_dept_excel, new_dept_excel)
    print("Fixed empty state in export_department_performance_excel")

# Fix empty state in export_department_performance_pdf
old_dept_pdf = """    for idx, dept in enumerate(sorted(depts), 1):
        hod_user = (
            db.query(User)
            .join(Faculty, Faculty.user_id == User.id)
            .filter(User.role == UserRole.HOD, Faculty.department == dept)
            .first()
        )
        hod_name = hod_user.faculty_profile.full_name if (hod_user and hod_user.faculty_profile) else "Unassigned"

        faculty_count = db.query(Faculty).filter(Faculty.department == dept).count()
        student_count = db.query(Student).filter(Student.department == dept).count()
        class_count = db.query(ClassSection.id).join(Student, Student.class_id == ClassSection.id).filter(Student.department == dept).distinct().count()

        total_recs = (
            db.query(AttendanceRecord)
            .join(Student, AttendanceRecord.student_id == Student.id)
            .filter(Student.department == dept)
            .count()
        )
        present_recs = (
            db.query(AttendanceRecord)
            .join(Student, AttendanceRecord.student_id == Student.id)
            .filter(Student.department == dept, AttendanceRecord.status.in_([AttendanceStatus.PRESENT, AttendanceStatus.OD]))
            .count()
        )
        att_rate = round((present_recs / total_recs * 100), 1) if total_recs > 0 else 100.0

        table_data.append([
            Paragraph(str(idx), td_center),
            Paragraph(dept, td_style),
            Paragraph(hod_name, td_style),
            Paragraph(str(faculty_count), td_center),
            Paragraph(str(student_count), td_center),
            Paragraph(str(class_count), td_center),
            Paragraph(f"<b>{att_rate}%</b>", td_center),
        ])

    t = Table(table_data, colWidths=[30, 150, 160, 70, 70, 70, 90])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))"""

new_dept_pdf = """    is_empty = (len(depts) == 0)
    for idx, dept in enumerate(sorted(depts), 1):
        hod_user = (
            db.query(User)
            .join(Faculty, Faculty.user_id == User.id)
            .filter(User.role == UserRole.HOD, Faculty.department == dept)
            .first()
        )
        hod_name = hod_user.faculty_profile.full_name if (hod_user and hod_user.faculty_profile) else "Unassigned"

        faculty_count = db.query(Faculty).filter(Faculty.department == dept).count()
        student_count = db.query(Student).filter(Student.department == dept).count()
        class_count = db.query(ClassSection.id).join(Student, Student.class_id == ClassSection.id).filter(Student.department == dept).distinct().count()

        total_recs = (
            db.query(AttendanceRecord)
            .join(Student, AttendanceRecord.student_id == Student.id)
            .filter(Student.department == dept)
            .count()
        )
        present_recs = (
            db.query(AttendanceRecord)
            .join(Student, AttendanceRecord.student_id == Student.id)
            .filter(Student.department == dept, AttendanceRecord.status.in_([AttendanceStatus.PRESENT, AttendanceStatus.OD]))
            .count()
        )
        att_rate = round((present_recs / total_recs * 100), 1) if total_recs > 0 else 100.0

        table_data.append([
            Paragraph(str(idx), td_center),
            Paragraph(dept, td_style),
            Paragraph(hod_name, td_style),
            Paragraph(str(faculty_count), td_center),
            Paragraph(str(student_count), td_center),
            Paragraph(str(class_count), td_center),
            Paragraph(f"<b>{att_rate}%</b>", td_center),
        ])

    if is_empty:
        table_data.append([Paragraph("No department performance records found.", td_center)] + [Paragraph("", td_center)] * 6)

    t = Table(table_data, colWidths=[30, 150, 160, 70, 70, 70, 90], repeatRows=1)
    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]
    if is_empty:
        t_style.append(('SPAN', (0, 1), (-1, 1)))
    t.setStyle(TableStyle(t_style))"""

if old_dept_pdf in pes_code:
    pes_code = pes_code.replace(old_dept_pdf, new_dept_pdf)
    print("Fixed empty state in export_department_performance_pdf")

with open("app/services/principal_export_service.py", "w", encoding="utf-8") as f:
    f.write(pes_code)
print("Updated app/services/principal_export_service.py")


# 2. Patch app/services/hod_export_service.py
with open("app/services/hod_export_service.py", "r", encoding="utf-8") as f:
    hes_code = f.read()

# Fix empty state in export_hod_attendance_pdf
old_hod_att_pdf = """    if len(records) == 0:
        table_data.append([Paragraph("No attendance records recorded for the selected criteria.", cell_style)] + [Paragraph("", cell_style)] * 6)

    col_widths = [30, 90, 160, 100, 180, 80, 80]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
    ]))"""

new_hod_att_pdf = """    is_empty = (len(records) == 0)
    if is_empty:
        table_data.append([Paragraph("No attendance records recorded for the selected criteria.", cell_style)] + [Paragraph("", cell_style)] * 6)

    col_widths = [30, 90, 160, 100, 180, 80, 80]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
    ]
    if is_empty:
        t_style.append(('SPAN', (0, 1), (-1, 1)))
        t_style.append(('ALIGN', (0, 1), (-1, 1), 'CENTER'))
    t.setStyle(TableStyle(t_style))"""

if old_hod_att_pdf in hes_code:
    hes_code = hes_code.replace(old_hod_att_pdf, new_hod_att_pdf)
    print("Fixed empty state span in export_hod_attendance_pdf")

# Fix empty state in export_hod_substitutions_pdf
old_hod_sub_pdf = """    if len(subs) == 0:
        table_data.append([Paragraph("No faculty substitutions recorded.", cell_style)] + [Paragraph("", cell_style)] * 7)

    col_widths = [25, 75, 60, 110, 140, 130, 130, 70]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
    ]))"""

new_hod_sub_pdf = """    is_empty = (len(subs) == 0)
    if is_empty:
        table_data.append([Paragraph("No faculty substitutions recorded for this department.", cell_style)] + [Paragraph("", cell_style)] * 7)

    col_widths = [25, 75, 60, 110, 140, 130, 130, 70]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2B1A13')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#DCCFBF')),
    ]
    if is_empty:
        t_style.append(('SPAN', (0, 1), (-1, 1)))
        t_style.append(('ALIGN', (0, 1), (-1, 1), 'CENTER'))
    t.setStyle(TableStyle(t_style))"""

if old_hod_sub_pdf in hes_code:
    hes_code = hes_code.replace(old_hod_sub_pdf, new_hod_sub_pdf)
    print("Fixed empty state span in export_hod_substitutions_pdf")

with open("app/services/hod_export_service.py", "w", encoding="utf-8") as f:
    f.write(hes_code)
print("Updated app/services/hod_export_service.py")
