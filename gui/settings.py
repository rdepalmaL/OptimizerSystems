"""Persistent, validated UI preferences."""

from __future__ import annotations

import json
import locale
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import ClassVar

from .i18n import LANGUAGES


@dataclass
class AppSettings:
    language: str
    appearance: str = "system"
    font_scale: float = 1.0
    usage_profile: str = "balanced"


class SettingsStore:
    """Stores visual preferences outside the project/install directory."""

    VALID_APPEARANCES: ClassVar[set[str]] = {"system", "dark", "light"}
    VALID_FONT_SCALES: ClassVar[set[float]] = {0.9, 1.0, 1.15, 1.3}
    VALID_USAGE_PROFILES: ClassVar[set[str]] = {"balanced", "gaming", "work", "power_saving"}

    def __init__(self, app_name: str = "OptimizerSystems"):
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            self.path = Path(base) / app_name / "settings.json"
        else:
            self.path = Path.home() / f".{app_name.lower()}" / "settings.json"

    @staticmethod
    def default_language() -> str:
        current, _ = locale.getlocale()
        return "pt-BR" if current and current.lower().startswith("pt") else "en-US"

    def load(self) -> AppSettings:
        default = AppSettings(language=self.default_language())
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, TypeError):
            return default

        language = raw.get("language", default.language)
        appearance = raw.get("appearance", default.appearance)
        font_scale = raw.get("font_scale", default.font_scale)
        usage_profile = raw.get("usage_profile", default.usage_profile)
        try:
            font_scale = float(font_scale)
        except (TypeError, ValueError):
            font_scale = default.font_scale
        return AppSettings(
            language=language if language in LANGUAGES else default.language,
            appearance=appearance if appearance in self.VALID_APPEARANCES else "system",
            font_scale=font_scale if font_scale in self.VALID_FONT_SCALES else 1.0,
            usage_profile=(
                usage_profile if usage_profile in self.VALID_USAGE_PROFILES else "balanced"
            ),
        )

    def save(self, settings: AppSettings) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(asdict(settings), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        temporary.replace(self.path)
