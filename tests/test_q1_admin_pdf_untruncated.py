"""Q1 Regression test: Admin PDF export renders all rows (no silent 500-row cutoff)."""
import io
import pypdf

from app.services.admin_export_service import AdminExportPayload, ExportTable, render_admin_pdf


def test_admin_pdf_export_does_not_truncate_over_500_rows():
    rows = [[f"SCL{i:05d}", f"Scale Student {i}", f"DEPT{(i % 12) + 1:02d}", "Active"] for i in range(1, 651)]
    payload = AdminExportPayload(
        page="students",
        title="Student Management Report",
        filename_prefix="students_scale",
        meta={"Scale": "650 rows"},
        tables=[
            ExportTable(
                title="All Enrolled Students",
                headers=["Roll Number", "Full Name", "Department", "Status"],
                rows=rows,
            )
        ],
    )
    pdf_bytes = render_admin_pdf(payload)
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    extracted = "\n".join((p.extract_text() or "") for p in reader.pages)
    assert "SCL00001" in extracted
    assert "SCL00650" in extracted
    assert "Showing first 500 of" not in extracted
