from __future__ import annotations

import os
import sys
from pathlib import Path


APP_NAME = "StepShot"


def bundled_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[2]


def bundled_path(*parts: str) -> Path:
    return bundled_root().joinpath(*parts)


def user_data_root() -> Path:
    base = os.getenv("LOCALAPPDATA")
    if base:
        return Path(base) / APP_NAME
    return Path.home() / f".{APP_NAME}"


def user_documents_root() -> Path:
    documents = Path.home() / "Documents"
    if documents.exists():
        return documents / "StepShot"
    return Path.home() / "StepShot"
