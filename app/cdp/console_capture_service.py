from __future__ import annotations

from collections import Counter

from app.cdp.chrome_cdp_client import ChromeCdpClient
from app.core.models import ConsoleEntry
from app.storage.evidence_storage import EvidenceStorage


class ConsoleCaptureService:
    def __init__(self, client: ChromeCdpClient, storage: EvidenceStorage | None, logger=None) -> None:
        self.client = client
        self.storage = storage
        self.logger = logger
        self.buffer: list[ConsoleEntry] = []

    def enable(self) -> None:
        self._safe_enable("Runtime.enable")
        self._safe_enable("Log.enable")
        self.client.add_event_handler("Runtime.consoleAPICalled", self._on_console_called)
        self.client.add_event_handler("Runtime.exceptionThrown", self._on_exception)
        self.client.add_event_handler("Log.entryAdded", self._on_log_entry)

    def _on_console_called(self, params: dict) -> None:
        args = params.get("args", [])
        message = " ".join(str(arg.get("value", arg.get("description", ""))) for arg in args)
        self.buffer.append(ConsoleEntry(level=params.get("type", "log"), message=message, timestamp=str(params.get("timestamp"))))

    def _on_exception(self, params: dict) -> None:
        details = params.get("exceptionDetails", {})
        self.buffer.append(ConsoleEntry(level="error", message=details.get("text", "Exception"), timestamp=str(details.get("timestamp"))))

    def _on_log_entry(self, params: dict) -> None:
        entry = params.get("entry", {})
        self.buffer.append(
            ConsoleEntry(
                level=entry.get("level", "info"),
                message=entry.get("text", ""),
                source=entry.get("source"),
                timestamp=str(entry.get("timestamp")),
            )
        )

    def flush_for_step(self, step_number: int) -> dict | None:
        if not self.buffer or not self.storage:
            return None
        entries = [entry.to_dict() for entry in self.buffer]
        counts = Counter(item["level"] for item in entries)
        path = self.storage.save_json("console", f"step_{step_number:03d}_console.json", entries)
        self.buffer.clear()
        return {
            "path": path,
            "log_count": counts.get("log", 0) + counts.get("info", 0),
            "warning_count": counts.get("warning", 0),
            "error_count": counts.get("error", 0),
        }

    def _safe_enable(self, method: str) -> None:
        try:
            self.client.send_command(method, timeout_seconds=0.2)
        except TimeoutError:
            if self.logger:
                self.logger.warning("%s respondeu após o timeout; seguindo com a conexão.", method)
