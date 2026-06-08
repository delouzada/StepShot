from __future__ import annotations

from typing import Callable

try:
    from pynput import keyboard
except ImportError:  # pragma: no cover - import depends on runtime
    keyboard = None


class KeyboardCapture:
    def __init__(self, event_callback: Callable[[dict], None]) -> None:
        self.event_callback = event_callback
        self.listener = None
        self.typed_buffer: list[str] = []
        self.special_keys: list[str] = []

    def start(self) -> None:
        if keyboard is None or self.listener is not None:
            return
        self.listener = keyboard.Listener(on_press=self._on_press)
        self.listener.daemon = True
        self.listener.start()

    def stop(self) -> None:
        if self.listener is not None:
            self.listener.stop()
            self.listener = None

    def _on_press(self, key) -> None:
        if keyboard is None:
            return
        try:
            if key == keyboard.Key.f8:
                self.event_callback({"type": "manual_step"})
                return
            if key == keyboard.Key.f9:
                self.event_callback({"type": "toggle_pause"})
                return
            if key == keyboard.Key.esc:
                self.event_callback({"type": "stop"})
                return
            if key == keyboard.Key.space:
                self.typed_buffer.append(" ")
                return
            if key == keyboard.Key.enter:
                self.special_keys.append("ENTER")
                return
            if key == keyboard.Key.tab:
                self.special_keys.append("TAB")
                return
            if key == keyboard.Key.backspace:
                if self.typed_buffer:
                    self.typed_buffer.pop()
                self.special_keys.append("BACKSPACE")
                return
            if hasattr(key, "char") and key.char:
                self.typed_buffer.append(key.char)
                return
            if hasattr(key, "name") and key.name:
                self.special_keys.append(key.name.upper())
        except Exception:
            return

    def consume_buffer(self) -> tuple[str, list[str]]:
        typed_text = "".join(self.typed_buffer).strip()
        keys = list(self.special_keys)
        self.typed_buffer.clear()
        self.special_keys.clear()
        return typed_text, keys
