from __future__ import annotations

from pathlib import Path

try:
    import pyautogui
    import win32api
    from PIL import ImageDraw
except ImportError:  # pragma: no cover
    pyautogui = None
    win32api = None
    ImageDraw = None


class ScreenshotService:
    def list_monitors(self) -> list[dict[str, int | str]]:
        if win32api is None:
            return [{"id": "all", "label": "Tela inteira", "left": 0, "top": 0, "width": 0, "height": 0}]
        monitors = [{"id": "all", "label": "Tela inteira", "left": 0, "top": 0, "width": 0, "height": 0}]
        for index, handle in enumerate(win32api.EnumDisplayMonitors(), start=1):
            info = win32api.GetMonitorInfo(handle[0])
            left, top, right, bottom = info["Monitor"]
            monitors.append(
                {
                    "id": str(index),
                    "label": f"Monitor {index} ({left},{top}) {right-left}x{bottom-top}",
                    "left": left,
                    "top": top,
                    "width": right - left,
                    "height": bottom - top,
                }
            )
        return monitors

    def capture_fullscreen(
        self,
        output_path: str,
        click_x: int | None = None,
        click_y: int | None = None,
        monitor_id: str = "all",
    ) -> str:
        if pyautogui is None:
            raise RuntimeError("pyautogui não está disponível.")
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        region = self._monitor_region(monitor_id)
        image = pyautogui.screenshot(region=region) if region else pyautogui.screenshot()
        if click_x is not None and click_y is not None and ImageDraw is not None:
            draw = ImageDraw.Draw(image)
            radius = 18
            local_x = click_x - region[0] if region else click_x
            local_y = click_y - region[1] if region else click_y
            draw.ellipse(
                (local_x - radius, local_y - radius, local_x + radius, local_y + radius),
                outline="#2563eb",
                width=4,
            )
            inner_radius = 5
            draw.ellipse(
                (local_x - inner_radius, local_y - inner_radius, local_x + inner_radius, local_y + inner_radius),
                fill="#2563eb",
            )
        image.save(path, format="PNG")
        return str(path)

    def _monitor_region(self, monitor_id: str):
        if not monitor_id or monitor_id == "all":
            return None
        for monitor in self.list_monitors():
            if monitor["id"] == monitor_id:
                return (monitor["left"], monitor["top"], monitor["width"], monitor["height"])
        return None
