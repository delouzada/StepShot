from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path


class PdfReportService:
    BROWSER_CANDIDATES = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]

    def generate_from_html(self, html_path: str | Path, pdf_path: str | Path | None = None) -> str | None:
        source = Path(html_path).resolve()
        target = Path(pdf_path).resolve() if pdf_path else source.with_suffix(".pdf")
        browser = self._find_browser()
        if browser is None:
            return None
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="steps-pdf-") as profile_dir:
            command = [
                str(browser),
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                f"--user-data-dir={profile_dir}",
                "--run-all-compositor-stages-before-draw",
                f"--print-to-pdf={target}",
                source.as_uri(),
            ]
            completed = subprocess.run(command, capture_output=True, text=True, timeout=90, check=False)
            if completed.returncode != 0 or not target.exists():
                fallback = [
                    str(browser),
                    "--headless",
                    "--disable-gpu",
                    "--no-first-run",
                    f"--user-data-dir={profile_dir}",
                    f"--print-to-pdf={target}",
                    source.as_uri(),
                ]
                completed = subprocess.run(fallback, capture_output=True, text=True, timeout=90, check=False)
            return str(target) if completed.returncode == 0 and target.exists() else None

    def _find_browser(self) -> Path | None:
        for candidate in self.BROWSER_CANDIDATES:
            if candidate.exists():
                return candidate
        return None
