from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ConsoleEntry:
    level: str
    message: str
    source: str | None = None
    timestamp: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class NetworkEntry:
    request_id: str
    method: str
    url: str
    status: int | None = None
    resource_type: str | None = None
    mime_type: str | None = None
    request_headers_path: str | None = None
    response_headers_path: str | None = None
    request_body_path: str | None = None
    response_body_path: str | None = None
    curl_command_path: str | None = None
    request_headers_preview: dict[str, Any] = field(default_factory=dict)
    response_headers_preview: dict[str, Any] = field(default_factory=dict)
    started_at: str | None = None
    finished_at: str | None = None
    failed: bool = False
    failure_reason: str | None = None
    response_base64_encoded: bool = False
    response_body_size_bytes: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Step:
    number: int
    elapsed_time: str
    clock_time: str
    date: str
    action: str
    description: str
    typed_text: str | None = None
    special_keys: list[str] = field(default_factory=list)
    click_x: int | None = None
    click_y: int | None = None
    clicked_element_name: str | None = None
    active_window_title: str | None = None
    active_process_name: str | None = None
    screenshot_path: str | None = None
    page_url: str | None = None
    page_title: str | None = None
    page_html_path: str | None = None
    network_summary_path: str | None = None
    console_summary_path: str | None = None
    network_count: int = 0
    console_log_count: int = 0
    console_error_count: int = 0
    console_warning_count: int = 0
    notes: str | None = None
    captured_at_epoch_ms: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Step":
        return cls(**data)


@dataclass
class ReportMetadata:
    title: str = "Relatorio de Passos"
    template_key: str = "default"
    product: str | None = None
    request_id: str | None = None
    environment: str | None = None
    operation: str | None = None
    responsible: str | None = None
    initial_notes: str | None = None
    extra_fields: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReportMetadata":
        return cls(**data)


@dataclass
class RecordingSession:
    session_id: str
    output_dir: str
    capture_profile_key: str
    capture_profile_label: str
    started_at: str
    finished_at: str | None = None
    total_elapsed_without_pauses: str | None = None
    metadata: ReportMetadata = field(default_factory=ReportMetadata)
    steps: list[Step] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RecordingSession":
        metadata = ReportMetadata.from_dict(data.get("metadata", {}))
        steps = [Step.from_dict(item) for item in data.get("steps", [])]
        return cls(
            session_id=data["session_id"],
            output_dir=data["output_dir"],
            capture_profile_key=data["capture_profile_key"],
            capture_profile_label=data["capture_profile_label"],
            started_at=data["started_at"],
            finished_at=data.get("finished_at"),
            total_elapsed_without_pauses=data.get("total_elapsed_without_pauses"),
            metadata=metadata,
            steps=steps,
        )
