"""Translation support with live language switching."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from PySide6.QtCore import QObject, Signal

LOCALES_DIR = Path(__file__).resolve().parent / "locales"
AVAILABLE_LOCALES = ("es", "en")


class I18n(QObject):
    language_changed = Signal()

    def __init__(self, locale: str = "es") -> None:
        super().__init__()
        self._catalogs: Dict[str, Dict[str, str]] = {}
        for code in AVAILABLE_LOCALES:
            path = LOCALES_DIR / f"{code}.json"
            self._catalogs[code] = json.loads(path.read_text(encoding="utf-8"))
        self.locale = locale if locale in self._catalogs else "es"

    def set_locale(self, locale: str) -> None:
        if locale not in self._catalogs or locale == self.locale:
            return
        self.locale = locale
        self.language_changed.emit()

    def catalog(self, locale: str | None = None) -> Dict[str, str]:
        return self._catalogs[locale or self.locale]

    def t(self, key: str, **params: Any) -> str:
        text = self._catalogs[self.locale].get(key)
        if text is None:
            text = self._catalogs["en"].get(key, key)
        if params:
            try:
                return text.format(**params)
            except (KeyError, IndexError, ValueError):
                return text
        return text
