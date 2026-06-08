from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


class ZipService:
    def export(self, session_dir: str) -> str:
        source = Path(session_dir)
        zip_path = source.with_suffix(".zip")
        with ZipFile(zip_path, "w", compression=ZIP_DEFLATED) as handle:
            for path in source.rglob("*"):
                if path.is_file():
                    handle.write(path, path.relative_to(source.parent))
        return str(zip_path)
