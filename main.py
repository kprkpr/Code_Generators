#!/usr/bin/env python3
"""Entry point for Generators."""

from __future__ import annotations

import sys

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from app.i18n import I18n
from app.main_window import MainWindow
from app.theme import ThemeManager


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Generators")
    app.setOrganizationName("CodeGenerators")

    settings = QSettings("CodeGenerators", "Generators")
    saved_locale = settings.value("language", "es")
    saved_theme = settings.value("theme", "light")

    i18n = I18n(saved_locale if saved_locale in ("es", "en") else "es")
    theme = ThemeManager(saved_theme if saved_theme in ("dark", "light") else "light")
    app.setStyleSheet(theme.qss())

    window = MainWindow(i18n, theme, settings)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
