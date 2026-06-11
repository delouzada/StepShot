from __future__ import annotations

from dataclasses import asdict

from app.core.models import RecordingSession
from app.storage.evidence_storage import EvidenceStorage


class ManifestService:
    def save(self, session: RecordingSession, profile: dict, storage: EvidenceStorage) -> str:
        manifest = {
            "title": session.metadata.title,
            "report_template_key": session.metadata.template_key,
            "report_extra_fields": session.metadata.extra_fields,
            "capture_profile_key": session.capture_profile_key,
            "capture_profile_label": session.capture_profile_label,
            "started_at": session.started_at,
            "finished_at": session.finished_at,
            "total_elapsed_without_pauses": session.total_elapsed_without_pauses,
            "total_steps": len(session.steps),
            "cdp_enabled": profile.get("chrome_cdp_enabled", False),
            "steps": [asdict(step) for step in session.steps],
        }
        return storage.save_json("", "manifest.json", manifest)
