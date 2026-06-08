from __future__ import annotations

from typing import Any

import requests


class TabService:
    def list_tabs(self, host: str = "localhost", port: int = 9222, debug_callback=None) -> list[dict[str, Any]]:
        url = f"http://{host}:{port}/json/list"
        if debug_callback:
            debug_callback(f"HTTP GET {url}")
        response = requests.get(url, timeout=3)
        if debug_callback:
            debug_callback(f"HTTP {response.status_code} {url}")
        response.raise_for_status()
        tabs = response.json()
        if debug_callback:
            debug_callback(f"Abas retornadas: {len(tabs)}")
        return [
            {
                "id": tab.get("id"),
                "title": tab.get("title"),
                "url": tab.get("url"),
                "type": tab.get("type"),
                "webSocketDebuggerUrl": tab.get("webSocketDebuggerUrl"),
            }
            for tab in tabs
        ]

    def get_tab_by_id(self, tab_id: str, host: str = "localhost", port: int = 9222, debug_callback=None) -> dict[str, Any] | None:
        if debug_callback:
            debug_callback(f"Buscando aba por id: {tab_id}")
        for tab in self.list_tabs(host, port, debug_callback=debug_callback):
            if tab.get("id") == tab_id:
                if debug_callback:
                    debug_callback(f"Aba localizada: {tab.get('title')} | {tab.get('url')}")
                return tab
        if debug_callback:
            debug_callback("Aba não encontrada pelo id informado.")
        return None
