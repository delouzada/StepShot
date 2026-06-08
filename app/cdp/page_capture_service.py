from __future__ import annotations

import base64

from app.cdp.chrome_cdp_client import ChromeCdpClient
from app.storage.evidence_storage import EvidenceStorage


class PageCaptureService:
    def __init__(self, client: ChromeCdpClient, storage: EvidenceStorage | None, profile: dict, logger=None) -> None:
        self.client = client
        self.storage = storage
        self.profile = profile
        self.logger = logger

    def enable(self) -> None:
        self._safe_enable("Runtime.enable")
        self._safe_enable("Page.enable")

    def get_page_url_and_title(self) -> tuple[str | None, str | None]:
        try:
            result = self.client.send_command(
                "Runtime.evaluate",
                {"expression": "({url: window.location.href, title: document.title})", "returnByValue": True},
                timeout_seconds=2,
            )
            value = result.get("result", {}).get("value", {})
            return value.get("url"), value.get("title")
        except Exception:
            return None, None

    def save_page_html_for_step(self, step_number: int) -> str | None:
        if not self.storage:
            return None
        try:
            result = self.client.send_command(
                "Runtime.evaluate",
                {"expression": "document.documentElement.outerHTML", "returnByValue": True},
                timeout_seconds=2,
            )
            html_content = result.get("result", {}).get("value", "")
            max_bytes = int(self.profile.get("max_html_size_kb", 1024)) * 1024
            html_content = html_content[:max_bytes]
            return self.storage.save_text("pages", f"step_{step_number:03d}_page.html", html_content)
        except Exception as exc:
            if self.logger:
                self.logger.exception("Falha ao capturar HTML: %s", exc)
            return None

    def capture_browser_view_for_step(self, output_name: str) -> str | None:
        if not self.storage:
            return None
        try:
            result = self.client.send_command("Page.captureScreenshot", {"format": "png", "fromSurface": True}, timeout_seconds=2)
            data = result.get("data")
            if not data:
                return None
            return self.storage.save_binary("screenshots", output_name, base64.b64decode(data))
        except Exception as exc:
            if self.logger:
                self.logger.exception("Falha ao capturar screenshot da aba: %s", exc)
            return None

    def describe_element_at_screen_point(self, screen_x: int | None, screen_y: int | None) -> str | None:
        if screen_x is None or screen_y is None:
            return None
        expression = f"""
(() => {{
  const sx = {int(screen_x)};
  const sy = {int(screen_y)};
  const chromeTop = Math.max(0, window.outerHeight - window.innerHeight);
  const x = sx - window.screenX;
  const y = sy - window.screenY - chromeTop;
  const el = document.elementFromPoint(x, y);
  if (!el) return null;
  const tag = el.tagName ? el.tagName.toLowerCase() : 'node';
  const id = el.id ? `#${{el.id}}` : '';
  const cls = el.className && typeof el.className === 'string'
    ? '.' + el.className.trim().split(/\\s+/).filter(Boolean).slice(0, 3).join('.')
    : '';
  const text = (el.innerText || el.value || el.getAttribute('aria-label') || el.getAttribute('name') || '').trim().slice(0, 80);
  return [tag + id + cls, text].filter(Boolean).join(' | ');
}})()
"""
        try:
            result = self.client.send_command("Runtime.evaluate", {"expression": expression, "returnByValue": True}, timeout_seconds=1)
            return result.get("result", {}).get("value")
        except Exception:
            return None

    def _safe_enable(self, method: str) -> None:
        try:
            self.client.send_command(method, timeout_seconds=0.2)
        except TimeoutError:
            if self.logger:
                self.logger.warning("%s respondeu após o timeout; seguindo com a conexão.", method)
