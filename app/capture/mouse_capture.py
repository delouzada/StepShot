from __future__ import annotations

from typing import Callable

try:
    from pynput import mouse
except ImportError:  # pragma: no cover
    mouse = None


class MouseCapture:
    def __init__(self, event_callback: Callable[[dict], None]) -> None:
        self.event_callback = event_callback
        self.listener = None

    def start(self) -> None:
        if mouse is None or self.listener is not None:
            return
        self.listener = mouse.Listener(on_click=self._on_click)
        self.listener.daemon = True
        self.listener.start()

    def stop(self) -> None:
        if self.listener is not None:
            self.listener.stop()
            self.listener = None

    def _on_click(self, x: int, y: int, button, pressed: bool) -> None:
        if not pressed:
            return
        self.event_callback(
            {
                "type": "mouse_click",
                "x": int(x),
                "y": int(y),
                "button": str(button),
            }
        )
