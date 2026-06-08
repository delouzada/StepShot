from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from app.core.paths import bundled_path, user_data_root


class SettingsService:
    def __init__(self, config_path: str | Path | None = None) -> None:
        self.config_path = Path(config_path) if config_path else bundled_path("config", "capture_profiles.json")
        self._profiles: dict[str, dict[str, Any]] | None = None

    def load_profiles(self) -> dict[str, dict[str, Any]]:
        with self.config_path.open("r", encoding="utf-8") as handle:
            profiles = json.load(handle)
        if not isinstance(profiles, dict) or not profiles:
            raise ValueError("capture_profiles.json inválido.")
        self._profiles = profiles
        return profiles

    def _ensure_profiles(self) -> dict[str, dict[str, Any]]:
        return self._profiles or self.load_profiles()

    def get_profile(self, key: str) -> dict[str, Any]:
        profiles = self._ensure_profiles()
        if key not in profiles:
            raise KeyError(f"Perfil não encontrado: {key}")
        profile = deepcopy(profiles[key])
        inherit_from = profile.pop("inherit_from", None)
        if inherit_from:
            base = self.get_profile(inherit_from)
            base.update(profile)
            profile = base
        self._validate_profile(profile)
        return profile

    def list_profiles(self) -> list[tuple[str, str]]:
        profiles = self._ensure_profiles()
        result: list[tuple[str, str]] = []
        for key in profiles:
            result.append((key, self.get_profile(key)["label"]))
        return result

    def _validate_profile(self, profile: dict[str, Any]) -> None:
        required = [
            "label",
            "capture_screenshot",
            "capture_mouse",
            "capture_keyboard",
            "capture_active_window",
        ]
        missing = [field for field in required if field not in profile]
        if missing:
            raise ValueError(f"Campos obrigatórios ausentes no perfil: {', '.join(missing)}")


class UiPreferencesService:
    def __init__(self, config_path: str | Path | None = None) -> None:
        self.config_path = Path(config_path) if config_path else user_data_root() / "config" / "ui_preferences.json"

    def load(self) -> dict[str, Any]:
        if not self.config_path.exists():
            return {}
        with self.config_path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}

    def save(self, preferences: dict[str, Any]) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with self.config_path.open("w", encoding="utf-8") as handle:
            json.dump(preferences, handle, ensure_ascii=False, indent=2)
