from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class EvidenceStorage:
    SUBFOLDERS = [
        "screenshots",
        "pages",
        "network",
        "console",
        "requests",
        "responses",
        "raw_cdp",
    ]

    def __init__(self, base_output_dir: str | Path) -> None:
        self.base_output_dir = Path(base_output_dir)
        self.session_dir: Path | None = None

    def create_session_folder(self) -> str:
        stamp = datetime.now().strftime("evidencia_%Y%m%d_%H%M%S")
        self.session_dir = self.base_output_dir / stamp
        self.session_dir.mkdir(parents=True, exist_ok=True)
        return str(self.session_dir)

    def ensure_subfolders(self) -> None:
        if self.session_dir is None:
            raise RuntimeError("Sessão ainda não foi criada.")
        for subfolder in self.SUBFOLDERS:
            (self.session_dir / subfolder).mkdir(parents=True, exist_ok=True)

    def relative_path(self, path: str | Path) -> str:
        if self.session_dir is None:
            raise RuntimeError("Sessão ainda não foi criada.")
        return str(Path(path).resolve().relative_to(self.session_dir.resolve()))

    def save_json(self, subfolder: str, filename: str, data: dict | list) -> str:
        content = json.dumps(data, ensure_ascii=False, indent=2)
        return self.save_text(subfolder, filename, content)

    def save_text(self, subfolder: str, filename: str, content: str) -> str:
        path = self._resolve(subfolder, filename)
        path.write_text(content, encoding="utf-8")
        return self.relative_path(path)

    def save_binary(self, subfolder: str, filename: str, content: bytes) -> str:
        path = self._resolve(subfolder, filename)
        path.write_bytes(content)
        return self.relative_path(path)

    def _resolve(self, subfolder: str, filename: str) -> Path:
        if self.session_dir is None:
            raise RuntimeError("Sessão ainda não foi criada.")
        path = self.session_dir / subfolder / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        return path
