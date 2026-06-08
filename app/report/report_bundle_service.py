from __future__ import annotations

from app.core.models import RecordingSession
from app.report.html_report_service import HtmlReportService
from app.report.pdf_report_service import PdfReportService
from app.storage.evidence_storage import EvidenceStorage


class ReportBundleService:
    """Generate report artifacts from a session using a single orchestration point."""

    def __init__(
        self,
        html_report_service: HtmlReportService | None = None,
        pdf_report_service: PdfReportService | None = None,
    ) -> None:
        self.html_report_service = html_report_service or HtmlReportService()
        self.pdf_report_service = pdf_report_service or PdfReportService()

    def generate(self, session: RecordingSession, profile: dict, storage: EvidenceStorage) -> dict[str, str]:
        html_path = self.html_report_service.generate(session, profile, storage)
        pdf_path = self.pdf_report_service.generate_from_html(html_path)
        artifacts = {"html": html_path}
        if pdf_path:
            artifacts["pdf"] = pdf_path
        return artifacts
