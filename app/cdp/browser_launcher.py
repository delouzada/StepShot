from __future__ import annotations

import subprocess
import time
from pathlib import Path

import requests


class BrowserLauncher:
    BROWSER_CANDIDATES = {
        "chrome": [
            Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        ],
        "edge": [
            Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        ],
    }
    _shared_process: subprocess.Popen | None = None
    _shared_browser_name: str | None = None

    def __init__(self) -> None:
        pass

    def launch(
        self,
        browser_name: str,
        port: int,
        user_data_dir: str | Path,
        host: str = "localhost",
        debug_callback=None,
    ) -> Path:
        executable = self._find_executable(browser_name)
        if executable is None:
            raise RuntimeError(f"Navegador não encontrado para o launcher '{browser_name}'.")

        if self.is_running():
            if self._shared_browser_name and self._shared_browser_name != browser_name.lower():
                raise RuntimeError(
                    f"Já existe um navegador aberto pelo app ({self._shared_browser_name}). Feche-o antes de abrir outro."
                )
            if debug_callback:
                debug_callback(f"Navegador {browser_name} já está aberto pelo app.")
            return executable

        profile_dir = Path(user_data_dir)
        profile_dir.mkdir(parents=True, exist_ok=True)

        command = [
            str(executable),
            f"--remote-debugging-port={port}",
            f"--remote-allow-origins=http://{host}:{port}",
            f"--user-data-dir={profile_dir}",
        ]
        if debug_callback:
            debug_callback(f"Abrindo navegador: {' '.join(command)}")
        type(self)._shared_process = subprocess.Popen(command)
        type(self)._shared_browser_name = browser_name.lower()
        return executable

    def is_running(self) -> bool:
        if not self._shared_process:
            return False
        running = self._shared_process.poll() is None
        if not running:
            type(self)._shared_process = None
            type(self)._shared_browser_name = None
        return running

    def wait_until_ready(self, host: str, port: int, timeout_seconds: float = 8.0, debug_callback=None) -> bool:
        deadline = time.time() + timeout_seconds
        url = f"http://{host}:{port}/json/version"
        last_error = None
        while time.time() < deadline:
            try:
                response = requests.get(url, timeout=1.5)
                response.raise_for_status()
                if debug_callback:
                    debug_callback(f"Navegador respondeu em {url}")
                return True
            except Exception as exc:
                last_error = exc
                time.sleep(0.35)
        if debug_callback and last_error:
            debug_callback(f"Navegador não respondeu a tempo: {last_error}")
        return False

    def _find_executable(self, browser_name: str) -> Path | None:
        for candidate in self.BROWSER_CANDIDATES.get(browser_name.lower(), []):
            if candidate.exists():
                return candidate
        return None
