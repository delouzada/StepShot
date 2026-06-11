from __future__ import annotations

import json
import logging
import queue
import threading
import weakref
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from app.capture.active_window_service import ActiveWindowService
from app.capture.keyboard_capture import KeyboardCapture
from app.capture.mouse_capture import MouseCapture
from app.capture.screenshot_service import ScreenshotService
from app.cdp.chrome_cdp_client import ChromeCdpClient
from app.cdp.console_capture_service import ConsoleCaptureService
from app.cdp.network_capture_service import NetworkCaptureService
from app.cdp.page_capture_service import PageCaptureService
from app.core.models import RecordingSession, ReportMetadata, Step
from app.core.recorder_state import RecorderState
from app.core.settings import SettingsService
from app.core.time_service import TimeService
from app.storage.evidence_storage import EvidenceStorage
from app.storage.manifest_service import ManifestService
from app.storage.session_service import SessionService
from app.storage.zip_service import ZipService


class ApplicationController:
    BROWSER_PROCESS_NAMES = {
        "chrome": {"chrome.exe"},
        "edge": {"msedge.exe"},
    }

    def __init__(self) -> None:
        self.settings_service = SettingsService()
        self.state = RecorderState()
        self.time_service = TimeService()
        self.active_window_service = ActiveWindowService()
        self.event_queue: queue.Queue[dict[str, Any]] = queue.Queue()
        self.keyboard_capture = KeyboardCapture(self._on_capture_event)
        self.mouse_capture = MouseCapture(self._on_capture_event)
        self.screenshot_service = ScreenshotService()
        self.manifest_service = ManifestService()
        self.session_service = SessionService()
        self.zip_service = ZipService()
        self.session: RecordingSession | None = None
        self.current_profile_key = "simple"
        self.current_profile = self.settings_service.get_profile("simple")
        self.storage: EvidenceStorage | None = None
        self.logger = logging.getLogger("stepshot")
        self.cdp_client: ChromeCdpClient | None = None
        self.page_capture_service: PageCaptureService | None = None
        self.console_capture_service: ConsoleCaptureService | None = None
        self.network_capture_service: NetworkCaptureService | None = None
        self.cdp_debug_callback = None
        self.selected_monitor_id = "all"
        self.cdp_websocket_url: str | None = None
        self.cdp_connect_thread: threading.Thread | None = None
        self.step_change_version = 0
        self.enrichment_queue: queue.Queue[tuple[Step, int, int | None, int | None] | None] = queue.Queue()
        self.enrichment_worker = threading.Thread(target=self._enrichment_worker_loop, daemon=True)
        self.enrichment_worker.start()

    def _on_capture_event(self, event: dict[str, Any]) -> None:
        self.event_queue.put(event)

    def _mark_steps_changed(self) -> None:
        self.step_change_version += 1

    def _sync_session_steps(self) -> None:
        if self.session:
            self.session.steps = list(self.state.steps)

    def process_pending_events(self, callback: Callable[[str], None] | None = None) -> None:
        while True:
            try:
                event = self.event_queue.get_nowait()
            except queue.Empty:
                return
            self._handle_event(event, callback)

    def _handle_event(self, event: dict[str, Any], callback: Callable[[str], None] | None = None) -> None:
        event_type = event.get("type")
        if event_type == "toggle_pause":
            if self.state.status == "RECORDING":
                self.pause_recording()
                if callback:
                    callback("Pausado por atalho F9.")
            elif self.state.status == "PAUSED":
                self.resume_recording()
                if callback:
                    callback("Gravação retomada por atalho F9.")
            return
        if event_type == "stop":
            self.stop_recording()
            if callback:
                callback("Gravação finalizada por ESC.")
            return
        if event_type in {"manual_step", "mouse_click"} and self.state.can_capture():
            if event_type == "mouse_click" and not self.current_profile.get("capture_mouse", True):
                return
            if event_type == "mouse_click" and not self._should_capture_mouse_click():
                return
            action = "Captura manual" if event_type == "manual_step" else "Clique do mouse"
            description = "Passo criado manualmente." if event_type == "manual_step" else f"Clique em ({event.get('x')}, {event.get('y')})."
            self.capture_step(action=action, description=description, click_x=event.get("x"), click_y=event.get("y"))
            if callback:
                callback(f"Passo {len(self.state.steps)} capturado.")

    def _should_capture_mouse_click(self) -> bool:
        if not self.current_profile.get("capture_mouse_only_in_browser", False):
            return True
        expected_browser = str(self.current_profile.get("browser_cdp_name", "")).strip().lower()
        allowed_processes = self.BROWSER_PROCESS_NAMES.get(expected_browser)
        if not allowed_processes:
            return True
        _, process_name = self.active_window_service.get_active_window_info()
        normalized_process = (process_name or "").strip().lower()
        return normalized_process in allowed_processes

    def update_profile(self, key: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        profile = self.settings_service.get_profile(key)
        if overrides:
            profile.update(overrides)
        self.current_profile_key = key
        self.current_profile = profile
        return profile

    def create_session(self, base_output_dir: str, metadata: ReportMetadata) -> RecordingSession:
        self.storage = EvidenceStorage(base_output_dir)
        session_dir = self.storage.create_session_folder()
        self.storage.ensure_subfolders()
        self._configure_logging(session_dir)
        self.session = RecordingSession(
            session_id=Path(session_dir).name,
            output_dir=session_dir,
            capture_profile_key=self.current_profile_key,
            capture_profile_label=self.current_profile["label"],
            started_at=datetime.now().isoformat(timespec="seconds"),
            metadata=metadata,
        )
        self.logger.info("Sessão criada em %s", session_dir)
        self._bind_cdp_services_to_current_session()
        return self.session

    def _configure_logging(self, session_dir: str) -> None:
        self.logger.handlers.clear()
        self.logger.setLevel(logging.INFO)
        handler = logging.FileHandler(Path(session_dir) / "app.log", encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        self.logger.addHandler(handler)

    def _setup_cdp_if_enabled(self) -> None:
        self.close_cdp(clear_target=False)
        if not self.current_profile.get("chrome_cdp_enabled"):
            return
        self.cdp_client = ChromeCdpClient(logger=self.logger, debug_callback=self.cdp_debug_callback)
        if self.current_profile.get("save_raw_cdp_events") and self.storage and self.storage.session_dir:
            raw_events_path = self.storage.session_dir / "raw_cdp" / "events.jsonl"

            def raw_handler(message: dict[str, Any]) -> None:
                with raw_events_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(message, ensure_ascii=False) + "\n")

            self.cdp_client.add_raw_event_handler(raw_handler)
        self.page_capture_service = PageCaptureService(self.cdp_client, self.storage, self.current_profile, self.logger)
        self.console_capture_service = ConsoleCaptureService(self.cdp_client, self.storage, self.logger)
        self.network_capture_service = NetworkCaptureService(self.cdp_client, self.storage, self.current_profile, self.logger)

    def _bind_cdp_services_to_current_session(self) -> None:
        if not self.current_profile.get("chrome_cdp_enabled"):
            return
        if self.cdp_client and self.cdp_client.is_connected:
            if self.page_capture_service:
                self.page_capture_service.storage = self.storage
                self.page_capture_service.profile = self.current_profile
            if self.console_capture_service:
                self.console_capture_service.storage = self.storage
            if self.network_capture_service:
                self.network_capture_service.storage = self.storage
                self.network_capture_service.profile = self.current_profile
            return
        self._setup_cdp_if_enabled()
        if self.cdp_websocket_url:
            self.connect_cdp_async(self.cdp_websocket_url)

    def connect_cdp(self, websocket_url: str) -> None:
        self.cdp_websocket_url = websocket_url
        if not self.cdp_client:
            self._setup_cdp_if_enabled()
        if not self.cdp_client:
            raise RuntimeError("CDP não está habilitado no perfil atual.")
        self.cdp_client.connect(websocket_url)
        if self.page_capture_service:
            self.page_capture_service.enable()
        if self.console_capture_service:
            self.console_capture_service.enable()
        if self.network_capture_service:
            self.network_capture_service.enable()
        self.logger.info("CDP conectado em %s", websocket_url)

    def connect_cdp_async(self, websocket_url: str, callback: Callable[[bool, str], None] | None = None) -> None:
        self.cdp_websocket_url = websocket_url
        if self.cdp_connect_thread and self.cdp_connect_thread.is_alive():
            if callback:
                callback(False, "Já existe uma conexão CDP em andamento.")
            return

        def worker(controller_ref):
            controller = controller_ref()
            if controller is None:
                return
            try:
                controller.connect_cdp(websocket_url)
                if callback:
                    callback(True, "CDP conectado.")
            except Exception as exc:
                if callback:
                    callback(False, str(exc))

        self.cdp_connect_thread = threading.Thread(target=worker, args=(weakref.ref(self),), daemon=True)
        self.cdp_connect_thread.start()

    def set_cdp_debug_callback(self, callback) -> None:
        self.cdp_debug_callback = callback
        if self.cdp_client:
            self.cdp_client.debug_callback = callback

    def set_monitor(self, monitor_id: str) -> None:
        self.selected_monitor_id = monitor_id or "all"

    def close_cdp(self, clear_target: bool = True) -> None:
        if self.cdp_client:
            self.cdp_client.close()
        self.cdp_client = None
        self.page_capture_service = None
        self.console_capture_service = None
        self.network_capture_service = None
        if clear_target:
            self.cdp_websocket_url = None

    def start_recording(self, base_output_dir: str, metadata: ReportMetadata) -> RecordingSession:
        self.state.reset()
        self._mark_steps_changed()
        self.time_service.start()
        session = self.create_session(base_output_dir, metadata)
        self.state.start()
        self.keyboard_capture.start()
        self.mouse_capture.start()
        self.logger.info("Gravação iniciada.")
        return session

    def pause_recording(self) -> None:
        self.state.pause()
        self.time_service.pause()
        self.logger.info("Gravação pausada.")

    def resume_recording(self) -> None:
        self.state.resume()
        self.time_service.resume()
        self.logger.info("Gravação retomada.")

    def stop_recording(self) -> RecordingSession | None:
        if self.state.status in {"READY", "STOPPED"}:
            return self.session
        self.state.stop()
        self.time_service.stop()
        self.keyboard_capture.stop()
        self.mouse_capture.stop()
        self._drain_enrichment_queue(timeout_seconds=5)
        if self.session:
            self.session.finished_at = datetime.now().isoformat(timespec="seconds")
            self.session.total_elapsed_without_pauses = self.time_service.elapsed_hhmmss()
            self.session.steps = list(self.state.steps)
            self.persist_session_artifacts()
        self.logger.info("Gravação finalizada.")
        return self.session

    def reset_session(self) -> None:
        self.keyboard_capture.stop()
        self.mouse_capture.stop()
        self.close_cdp()
        self.state.reset()
        self.time_service = TimeService()
        self.session = None
        self.storage = None
        self.cdp_connect_thread = None
        self._mark_steps_changed()

    def capture_step(self, action: str, description: str, click_x: int | None = None, click_y: int | None = None) -> Step:
        if not self.session or not self.storage:
            raise RuntimeError("Nenhuma sessão ativa.")
        step_number = len(self.state.steps) + 1
        now = datetime.now()
        typed_text, special_keys = self.keyboard_capture.consume_buffer()
        if not self.current_profile.get("capture_keyboard", True):
            typed_text, special_keys = "", []
        active_window_title, active_process_name = (None, None)
        if self.current_profile.get("capture_active_window", True):
            active_window_title, active_process_name = self.active_window_service.get_active_window_info()

        screenshot_path = None
        if self.current_profile.get("capture_screenshot", True):
            try:
                if (
                    self.current_profile.get("capture_browser_viewport_only")
                    and self.page_capture_service
                    and self.cdp_client
                    and self.cdp_client.is_connected
                ):
                    screenshot_path = None
                else:
                    absolute = self.screenshot_service.capture_fullscreen(
                        str(Path(self.session.output_dir) / "screenshots" / f"step_{step_number:03d}.png"),
                        click_x=click_x,
                        click_y=click_y,
                        monitor_id=self.selected_monitor_id,
                    )
                    screenshot_path = self.storage.relative_path(absolute)
            except Exception as exc:
                self.logger.exception("Falha ao gerar screenshot: %s", exc)

        step = Step(
            number=step_number,
            elapsed_time=self.time_service.elapsed_hhmmss(),
            clock_time=now.strftime("%H:%M:%S"),
            date=now.strftime("%Y-%m-%d"),
            action=action,
            description=description,
            typed_text=typed_text or None,
            special_keys=special_keys,
            click_x=click_x,
            click_y=click_y,
            active_window_title=active_window_title,
            active_process_name=active_process_name,
            screenshot_path=screenshot_path,
            captured_at_epoch_ms=int(now.timestamp() * 1000),
        )
        previous_step_epoch_ms = self._last_step_epoch_ms()
        self.state.add_step(step)
        self._sync_session_steps()
        self._mark_steps_changed()
        if self.cdp_client and self.cdp_client.is_connected:
            self.enrichment_queue.put((step, previous_step_epoch_ms, click_x, click_y))
        self.logger.info("Passo %s capturado.", step.number)
        return step

    def _last_step_epoch_ms(self) -> int:
        if not self.state.steps:
            return 0
        return self.state.steps[-1].captured_at_epoch_ms or 0

    def _enrich_step_with_cdp(self, step: Step, previous_step_epoch_ms: int, click_x: int | None, click_y: int | None) -> None:
        extra_window_ms = int(self.current_profile.get("network_capture_after_step_ms", 0))
        if extra_window_ms > 0:
            threading.Event().wait(extra_window_ms / 1000)
        try:
            if self.page_capture_service and self.cdp_client and self.cdp_client.is_connected:
                if (
                    self.current_profile.get("capture_screenshot", True)
                    and self.current_profile.get("capture_browser_viewport_only")
                    and not step.screenshot_path
                ):
                    step.screenshot_path = self.page_capture_service.capture_browser_view_for_step(f"step_{step.number:03d}.png")
                if click_x is not None and click_y is not None:
                    step.clicked_element_name = self.page_capture_service.describe_element_at_screen_point(click_x, click_y)
                if self.current_profile.get("capture_page_url") or self.current_profile.get("capture_page_title"):
                    step.page_url, step.page_title = self.page_capture_service.get_page_url_and_title()
                if self.current_profile.get("capture_page_html"):
                    step.page_html_path = self.page_capture_service.save_page_html_for_step(step.number)

            if self.console_capture_service and self.cdp_client and self.cdp_client.is_connected:
                console_data = self.console_capture_service.flush_for_step(step.number)
                if console_data:
                    step.console_summary_path = console_data["path"]
                    step.console_log_count = console_data["log_count"]
                    step.console_warning_count = console_data["warning_count"]
                    step.console_error_count = console_data["error_count"]

            if self.network_capture_service and self.cdp_client and self.cdp_client.is_connected:
                network_data = self.network_capture_service.flush_for_step(
                    step.number,
                    step.captured_at_epoch_ms or 0,
                    extra_window_ms,
                    previous_step_epoch_ms,
                )
                if network_data:
                    step.network_summary_path = network_data["path"]
                    step.network_count = network_data["count"]
            self._sync_session_steps()
            self._mark_steps_changed()
        except Exception as exc:
            self.logger.exception("Falha ao enriquecer passo %s com CDP: %s", step.number, exc)

    def _enrichment_worker_loop(self) -> None:
        while True:
            item = self.enrichment_queue.get()
            if item is None:
                return
            step, previous_step_epoch_ms, click_x, click_y = item
            self._enrich_step_with_cdp(step, previous_step_epoch_ms, click_x, click_y)
            self.enrichment_queue.task_done()

    def _drain_enrichment_queue(self, timeout_seconds: int) -> None:
        deadline = datetime.now().timestamp() + timeout_seconds
        while (not self.enrichment_queue.empty()) and datetime.now().timestamp() < deadline:
            threading.Event().wait(0.05)

    def persist_session_artifacts(self) -> dict[str, str]:
        if not self.session or not self.storage:
            return {}
        Path(self.session.output_dir, "config_usada.json").write_text(
            json.dumps(self.current_profile, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self.manifest_service.save(self.session, self.current_profile, self.storage)
        self.session_service.save(self.session, self.storage)
        return self.session_service.regenerate_report(self.session, self.current_profile, self.storage)

    def regenerate_report(self) -> dict[str, str]:
        if not self.session or not self.storage:
            raise RuntimeError("Nenhuma sessão carregada.")
        return self.session_service.regenerate_report(self.session, self.current_profile, self.storage)

    def open_session(self, session_path: str) -> RecordingSession:
        session = self.session_service.load(session_path)
        self.session = session
        self.storage = EvidenceStorage(Path(session.output_dir).parent)
        self.storage.session_dir = Path(session.output_dir)
        self.state.steps = list(session.steps)
        self.state.status = "STOPPED"
        return session

    def export_zip(self) -> str:
        if not self.session:
            raise RuntimeError("Nenhuma sessão disponível para exportação.")
        return self.zip_service.export(self.session.output_dir)

    def update_step(self, step_number: int, description: str, notes: str | None) -> Step:
        for step in self.state.steps:
            if step.number == step_number:
                step.description = description
                step.notes = notes
                self._sync_session_steps()
                self._mark_steps_changed()
                return step
        raise KeyError(f"Passo {step_number} não encontrado.")

    def remove_step(self, step_number: int) -> None:
        self.state.remove_step(step_number)
        self._sync_session_steps()
        self._mark_steps_changed()

    def set_metadata(self, metadata: ReportMetadata) -> None:
        if self.session:
            self.session.metadata = metadata

    def session_snapshot(self) -> dict[str, Any]:
        return asdict(self.session) if self.session else {}
