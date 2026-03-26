"""
Government Report Service
Generates structured government incident reports in TXT and PDF formats
"""

from __future__ import annotations

import os
from datetime import datetime

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas as pdf_canvas
    HAS_REPORTLAB = True
except Exception:
    A4 = None
    pdf_canvas = None
    HAS_REPORTLAB = False


class GovernmentReportService:
    """Builds and exports reports for verified incidents."""

    def __init__(self, export_dir: str | None = None):
        self.export_dir = export_dir or os.path.join(os.getcwd(), "exports")
        os.makedirs(self.export_dir, exist_ok=True)

    def build_structured_report(self, alert, reported_by: str, verified_by: str) -> str:
        return (
            "---- EMERGENCY INCIDENT REPORT ----\n"
            f"Incident Type: {alert.incident_type}\n"
            f"Location: {alert.location}\n"
            f"Severity: {(alert.severity or 'medium').upper()}\n"
            f"Reported By: {reported_by}\n"
            f"Verified By: {verified_by}\n"
            f"Time Reported: {alert.timestamp}\n"
            f"Time Verified: {alert.verified_at or 'N/A'}\n"
            f"Status: {(alert.status or 'pending').upper()}\n"
            f"Verification Note: {alert.verification_note or 'N/A'}\n"
            f"Photo Evidence: {alert.photo_path or 'N/A'}\n"
            "----------------------------------\n"
            f"Description:\n{alert.description}\n"
        )

    def export_txt(self, alert, reported_by: str, verified_by: str) -> str:
        report = self.build_structured_report(alert, reported_by, verified_by)
        path = os.path.join(
            self.export_dir,
            f"government_report_alert_{alert.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
        )
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(report)
        return path

    def export_pdf(self, alert, reported_by: str, verified_by: str) -> str | None:
        if not HAS_REPORTLAB:
            return None

        path = os.path.join(
            self.export_dir,
            f"government_report_alert_{alert.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
        )
        pdf = pdf_canvas.Canvas(path, pagesize=A4)
        page_width, page_height = A4
        y = page_height - 48

        pdf.setFont("Helvetica-Bold", 14)
        pdf.drawString(40, y, f"Government Incident Report - Alert #{alert.id}")
        y -= 24

        pdf.setFont("Helvetica", 10)
        for line in self.build_structured_report(alert, reported_by, verified_by).splitlines():
            if y < 48:
                pdf.showPage()
                pdf.setFont("Helvetica", 10)
                y = page_height - 48
            pdf.drawString(40, y, line[:120])
            y -= 14

        pdf.save()
        return path
