from __future__ import annotations

import time


class TimeService:
    def __init__(self) -> None:
        self._started_at: float | None = None
        self._paused_at: float | None = None
        self._paused_total = 0.0
        self._stopped_at: float | None = None

    def start(self) -> None:
        now = time.monotonic()
        self._started_at = now
        self._paused_at = None
        self._paused_total = 0.0
        self._stopped_at = None

    def pause(self) -> None:
        if self._started_at is not None and self._paused_at is None and self._stopped_at is None:
            self._paused_at = time.monotonic()

    def resume(self) -> None:
        if self._paused_at is not None:
            self._paused_total += time.monotonic() - self._paused_at
            self._paused_at = None

    def stop(self) -> None:
        if self._started_at is not None and self._stopped_at is None:
            if self._paused_at is not None:
                self.resume()
            self._stopped_at = time.monotonic()

    def elapsed_seconds(self) -> int:
        if self._started_at is None:
            return 0
        reference = self._stopped_at or self._paused_at or time.monotonic()
        elapsed = reference - self._started_at - self._paused_total
        return max(0, int(elapsed))

    def elapsed_hhmmss(self) -> str:
        total = self.elapsed_seconds()
        hours = total // 3600
        minutes = (total % 3600) // 60
        seconds = total % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
