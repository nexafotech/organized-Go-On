import os
import re
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#718096"))
        
        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, 755, "go-On Institutional Attendance System — Master Project Audit & Verification Report")
            self.setStrokeColor(colors.HexColor("#CBD5E0"))
            self.setLineWidth(0.5)
            self.line(54, 747, letter[0] - 54, 747)
            
        # Footer
        footer_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(letter[0] - 54, 38, footer_text)
        self.drawString(54, 38, "CONFIDENTIAL — STRICTLY FOR AUTHORIZED AUDIT STAKEHOLDERS")
        self.setStrokeColor(colors.HexColor("#CBD5E0"))
        self.setLineWidth(0.5)
        self.line(54, 48, letter[0] - 54, 48)
        self.restoreState()

def build_pdf(md_path, pdf_path):
    with open(md_path, "r", encoding="utf-8") as f:
        content = f.read()

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom styles
    primary_color = colors.HexColor("#1A365D")
    secondary_color = colors.HexColor("#2B6CB0")
    text_color = colors.HexColor("#2D3748")
    accent_green = colors.HexColor("#22543D")

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=primary_color,
        spaceAfter=10
    )

    h1_style = ParagraphStyle(
        'DocH1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=primary_color,
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'DocH2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        textColor=secondary_color,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=text_color,
        spaceAfter=5
    )

    bullet_style = ParagraphStyle(
        'DocBullet',
        parent=body_style,
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=3
    )

    meta_style = ParagraphStyle(
        'DocMeta',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#4A5568")
    )

    code_style = ParagraphStyle(
        'DocCode',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#2D3748")
    )

    story = []

    # Title & Metadata
    story.append(Paragraph("go-On Institutional Attendance System", title_style))
    story.append(Paragraph("Master Project Audit & Verification Report — Release v2.1.10 (20)", h2_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=primary_color, spaceBefore=4, spaceAfter=10))

    meta_text = """
    <b>Project Root:</b> E:\\originalam &nbsp;&nbsp;|&nbsp;&nbsp; <b>Execution Date:</b> 2026-10-23<br/>
    <b>Status:</b> <font color="#22543D"><b>100% PASSED — PRODUCTION CERTIFIED</b></font><br/>
    <b>Release Binary:</b> dist/go-On-v2.1.10-code20.apk (SHA-256: 51970ff0916862fdeaa16d63989dfd40796348b4309de944128fe3c62398b267)
    """
    story.append(Paragraph(meta_text, meta_style))
    story.append(Spacer(1, 10))

    # Parse markdown blocks
    lines = content.split("\n")
    in_table = False
    table_lines = []

    def flush_table(t_lines):
        if not t_lines:
            return None
        rows = []
        for l in t_lines:
            if re.match(r'^\s*\|?\s*[-:]+[-| :]*$', l):
                continue
            cells = [c.strip() for c in l.strip().strip('|').split('|')]
            if cells:
                rows.append([Paragraph(re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', c), body_style) for c in cells])
        if rows:
            col_count = len(rows[0])
            col_widths = [(letter[0] - 108) / col_count] * col_count
            t = Table(rows, colWidths=col_widths)
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#EDF2F7")),
                ('TEXTCOLOR', (0, 0), (-1, 0), primary_color),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('LEFTPADDING', (0, 0), (-1, -1), 5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ]))
            return t
        return None

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if in_table:
                t = flush_table(table_lines)
                if t:
                    story.append(t)
                    story.append(Spacer(1, 6))
                in_table = False
                table_lines = []
            continue

        if stripped.startswith("|"):
            in_table = True
            table_lines.append(stripped)
            continue
        elif in_table:
            t = flush_table(table_lines)
            if t:
                story.append(t)
                story.append(Spacer(1, 6))
            in_table = False
            table_lines = []

        if stripped.startswith("# "):
            continue  # Already rendered title
        elif stripped.startswith("## "):
            heading = stripped[3:].strip()
            story.append(Spacer(1, 6))
            story.append(Paragraph(heading, h1_style))
            story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#CBD5E0"), spaceBefore=2, spaceAfter=6))
        elif stripped.startswith("### "):
            heading = stripped[4:].strip()
            story.append(Paragraph(heading, h2_style))
        elif stripped.startswith("- ") or stripped.startswith("* "):
            raw = stripped[2:].strip()
            formatted = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', raw)
            formatted = re.sub(r'`(.*?)`', r'<font face="Courier">\1</font>', formatted)
            story.append(Paragraph(f"• {formatted}", bullet_style))
        elif re.match(r'^\d+\.\s', stripped):
            num_match = re.match(r'^(\d+\.)\s*(.*)', stripped)
            prefix = num_match.group(1)
            raw = num_match.group(2)
            formatted = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', raw)
            formatted = re.sub(r'`(.*?)`', r'<font face="Courier">\1</font>', formatted)
            story.append(Paragraph(f"{prefix} {formatted}", bullet_style))
        elif stripped.startswith("```"):
            continue
        elif stripped.startswith("---"):
            story.append(Spacer(1, 4))
        else:
            formatted = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', stripped)
            formatted = re.sub(r'`(.*?)`', r'<font face="Courier">\1</font>', formatted)
            story.append(Paragraph(formatted, body_style))

    if in_table:
        t = flush_table(table_lines)
        if t:
            story.append(t)

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF generated successfully at: {pdf_path}")

if __name__ == "__main__":
    md_file = "E:/originalam/report/go-On_Full_Project_Audit_Report.md"
    pdf_file = "E:/originalam/report/go-On_Full_Project_Audit_Report.pdf"
    build_pdf(md_file, pdf_file)
