from __future__ import annotations

import psutil

try:
    import win32gui
    import win32process
except ImportError:  # pragma: no cover - depends on OS package availability
    win32gui = None
    win32process = None


class ActiveWindowService:
    def get_active_window_info(self) -> tuple[str | None, str | None]:
        if not win32gui or not win32process:
            return None, None
        try:
            hwnd = win32gui.GetForegroundWindow()
            title = win32gui.GetWindowText(hwnd) or None
            _, process_id = win32process.GetWindowThreadProcessId(hwnd)
            process_name = psutil.Process(process_id).name() if process_id else None
            return title, process_name
        except Exception:
            return None, None
