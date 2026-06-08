from __future__ import annotations

import base64
import shlex
from collections import OrderedDict
from typing import Any
from urllib.parse import urlparse

from app.cdp.chrome_cdp_client import ChromeCdpClient
from app.core.models import NetworkEntry
from app.storage.evidence_storage import EvidenceStorage


class NetworkCaptureService:
    def __init__(self, client: ChromeCdpClient, storage: EvidenceStorage | None, profile: dict, logger=None) -> None:
        self.client = client
        self.storage = storage
        self.profile = profile
        self.logger = logger
        self.requests: OrderedDict[str, dict[str, Any]] = OrderedDict()

    def enable(self) -> None:
        self._safe_enable("Network.enable")
        self.client.add_event_handler("Network.requestWillBeSent", self._on_request)
        self.client.add_event_handler("Network.responseReceived", self._on_response)
        self.client.add_event_handler("Network.loadingFinished", self._on_finished)
        self.client.add_event_handler("Network.loadingFailed", self._on_failed)

    def _on_request(self, params: dict) -> None:
        request = params.get("request", {})
        request_id = params.get("requestId")
        self.requests[request_id] = {
            "entry": NetworkEntry(
                request_id=request_id,
                method=request.get("method", "GET"),
                url=request.get("url", ""),
                resource_type=params.get("type"),
                started_at=str(params.get("timestamp")),
                request_headers_preview=self._redact_headers(request.get("headers", {})),
            ),
            "request_headers": request.get("headers", {}),
            "response_headers": {},
            "timestamp_ms": int(params.get("wallTime", 0) * 1000) if params.get("wallTime") else 0,
        }

    def _on_response(self, params: dict) -> None:
        request_id = params.get("requestId")
        item = self.requests.get(request_id)
        if not item:
            return
        response = params.get("response", {})
        entry: NetworkEntry = item["entry"]
        entry.status = response.get("status")
        entry.mime_type = response.get("mimeType")
        entry.response_headers_preview = self._redact_headers(response.get("headers", {}))
        item["response_headers"] = response.get("headers", {})

    def _on_finished(self, params: dict) -> None:
        request_id = params.get("requestId")
        item = self.requests.get(request_id)
        if not item:
            return
        item["entry"].finished_at = str(params.get("timestamp"))
        item["loading_finished"] = True

    def _on_failed(self, params: dict) -> None:
        request_id = params.get("requestId")
        item = self.requests.get(request_id)
        if not item:
            return
        item["entry"].failed = True
        item["entry"].failure_reason = params.get("errorText")
        item["entry"].finished_at = str(params.get("timestamp"))

    def flush_for_step(self, step_number: int, step_epoch_ms: int, extra_window_ms: int, previous_step_epoch_ms: int) -> dict | None:
        if not self.requests or not self.storage:
            return None
        selected: list[dict[str, Any]] = []
        for item in self.requests.values():
            timestamp_ms = item.get("timestamp_ms", 0)
            if previous_step_epoch_ms <= timestamp_ms <= step_epoch_ms + extra_window_ms:
                if self._should_include(item["entry"]):
                    selected.append(item)
        if not selected:
            return None
        entries: list[dict[str, Any]] = []
        for index, item in enumerate(selected, start=1):
            entry: NetworkEntry = item["entry"]
            request_id = entry.request_id
            request_body_text = None
            if self.profile.get("capture_headers"):
                entry.request_headers_path = self.storage.save_json(
                    "requests",
                    f"step_{step_number:03d}_request_{index:03d}_headers.json",
                    self._redact_headers(item.get("request_headers", {})),
                )
                entry.response_headers_path = self.storage.save_json(
                    "responses",
                    f"step_{step_number:03d}_request_{index:03d}_response_headers.json",
                    self._redact_headers(item.get("response_headers", {})),
                )
            if self.profile.get("capture_request_body"):
                try:
                    request_body_text = self.client.send_command(
                        "Network.getRequestPostData",
                        {"requestId": request_id},
                        timeout_seconds=2,
                    ).get("postData")
                    if request_body_text:
                        entry.request_body_path = self.storage.save_text(
                            "requests",
                            f"step_{step_number:03d}_request_{index:03d}_body.txt",
                            request_body_text[: int(self.profile.get("max_request_body_kb", 512)) * 1024],
                        )
                except Exception:
                    request_body_text = None
            entry.curl_command_path = self.storage.save_text(
                "requests",
                f"step_{step_number:03d}_request_{index:03d}_curl.txt",
                self._build_curl_command(entry, item.get("request_headers", {}), request_body_text),
            )
            if self.profile.get("capture_response_body"):
                try:
                    body_response = self.client.send_command(
                        "Network.getResponseBody",
                        {"requestId": request_id},
                        timeout_seconds=2,
                    )
                    response_body = body_response.get("body", "")
                    encoded = body_response.get("base64Encoded", False)
                    entry.response_base64_encoded = encoded
                    entry.response_body_size_bytes = len(response_body)
                    entry.response_body_path = self._save_response_body(step_number, index, entry, response_body, encoded)
                except Exception:
                    pass
            entries.append(entry.to_dict())
            self.requests.pop(request_id, None)
        path = self.storage.save_json("network", f"step_{step_number:03d}_network.json", entries)
        return {"path": path, "count": len(entries)}

    def _save_response_body(self, step_number: int, index: int, entry: NetworkEntry, response_body: str, encoded: bool) -> str | None:
        mime_type = entry.mime_type or ""
        if encoded:
            raw_bytes = base64.b64decode(response_body)
            if self.profile.get("ignore_binary_responses", True) and not self._is_text_content(mime_type):
                return None
            if self._is_text_content(mime_type):
                text = raw_bytes.decode("utf-8", errors="replace")
                return self.storage.save_text(
                    "responses",
                    f"step_{step_number:03d}_request_{index:03d}_response.txt",
                    text[: int(self.profile.get("max_response_body_kb", 1024)) * 1024],
                )
            return self.storage.save_binary("responses", f"step_{step_number:03d}_request_{index:03d}_response.bin", raw_bytes)
        if not self._is_text_content(mime_type) and self.profile.get("ignore_binary_responses", True):
            return None
        return self.storage.save_text(
            "responses",
            f"step_{step_number:03d}_request_{index:03d}_response.txt",
            response_body[: int(self.profile.get("max_response_body_kb", 1024)) * 1024],
        )

    def _should_include(self, entry: NetworkEntry) -> bool:
        parsed = urlparse(entry.url)
        domain = parsed.netloc.lower()
        if any(blocked in domain for blocked in self.profile.get("ignored_domains", [])):
            return False
        if domain.startswith("chrome-extension"):
            return False
        suffix = ("." + parsed.path.split(".")[-1].lower()) if "." in parsed.path else ""
        if self.profile.get("ignore_static_files", False) and suffix in self.profile.get("ignored_extensions", []):
            return False
        if self.profile.get("capture_only_xhr_fetch", False) and entry.resource_type not in {"XHR", "Fetch"}:
            return False
        if entry.mime_type and self.profile.get("allowed_content_types"):
            if not any(token in entry.mime_type for token in self.profile["allowed_content_types"]):
                if self.profile.get("ignore_binary_responses", True):
                    return False
        return True

    def _redact_headers(self, headers: dict[str, Any]) -> dict[str, Any]:
        if not self.profile.get("redact_sensitive_headers", False):
            return dict(headers)
        sensitive = {header.lower() for header in self.profile.get("sensitive_headers", [])}
        cleaned = {}
        for key, value in headers.items():
            cleaned[key] = "[REDACTED]" if key.lower() in sensitive else value
        return cleaned

    def _is_text_content(self, mime_type: str) -> bool:
        return mime_type.startswith("text/") or "json" in mime_type or "xml" in mime_type or "javascript" in mime_type

    def _build_curl_command(self, entry: NetworkEntry, headers: dict[str, Any], request_body: str | None) -> str:
        parts = ["curl", "-X", shlex.quote(entry.method), shlex.quote(entry.url)]
        for key, value in self._redact_headers(headers).items():
            parts.extend(["-H", shlex.quote(f"{key}: {value}")])
        if request_body:
            parts.extend(["--data-raw", shlex.quote(request_body[:4096])])
        return " ".join(parts)

    def _safe_enable(self, method: str) -> None:
        try:
            self.client.send_command(method, timeout_seconds=0.2)
        except TimeoutError:
            if self.logger:
                self.logger.warning("%s respondeu após o timeout; seguindo com a conexão.", method)
