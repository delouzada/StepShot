from __future__ import annotations

import json
from pathlib import Path

from app.core.models import RecordingSession
from app.report.report_bundle_service import ReportBundleService
from app.storage.evidence_storage import EvidenceStorage


class SessionService:
    def __init__(self, report_bundle_service: ReportBundleService | None = None) -> None:
        self.report_bundle_service = report_bundle_service or ReportBundleService()

    def save(self, session: RecordingSession, storage: EvidenceStorage) -> str:
        return storage.save_json("", "session.json", session.to_dict())

    def load(self, session_path: str) -> RecordingSession:
        path = Path(session_path)
        data = json.loads(path.read_text(encoding="utf-8"))
        session = RecordingSession.from_dict(data)
        if not session.output_dir:
            session.output_dir = str(path.parent)
        return session

    def regenerate_report(self, session: RecordingSession, profile: dict, storage: EvidenceStorage) -> dict[str, str]:
        return self.report_bundle_service.generate(session, profile, storage)
