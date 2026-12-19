"""Main window with sidebar navigation, language and theme controls."""

from __future__ import annotations

from typing import Dict, List

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.i18n import I18n
from app.theme import ThemeManager
from app.widgets.components import NavButton, make_label
from generators import get_generators


class MainWindow(QMainWindow):
    def __init__(self, i18n: I18n, theme: ThemeManager, settings=None):
        super().__init__()
        self.i18n = i18n
        self.theme = theme
        self.settings = settings
        self._nav_items: List[NavButton] = []
        self._pages: List[QWidget] = []

        self.setMinimumSize(1180, 760)
        self.resize(1280, 840)

        self.theme.changed.connect(self._on_theme_changed)
        self.i18n.language_changed.connect(self.retranslate)

        self._build_ui()
        self._connect_language_buttons()
        self.retranslate()
        self._restore_geometry()

    # ------------------------------------------------------------------ UI

    def _build_ui(self) -> None:
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setCentralWidget(central)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(228)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 18, 16, 16)
        side.setSpacing(8)
        layout.addWidget(sidebar)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        self.logo_label = QLabel("G")
        self.logo_label.setProperty("role", "logo")
        self.logo_label.setFixedSize(38, 38)
        self.logo_label.setAlignment(Qt.AlignCenter)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        self.brand_label = make_label("", "brand")
        self.tagline_label = make_label("", "brandSub")
        brand_text.addWidget(self.brand_label)
        brand_text.addWidget(self.tagline_label)
        brand_row.addWidget(self.logo_label)
        brand_row.addLayout(brand_text)
        brand_row.addStretch()
        side.addLayout(brand_row)
        side.addSpacing(14)

        self.section_label = make_label("", "sidebarSection")
        side.addWidget(self.section_label)
        side.addSpacing(2)

        self.content_stack = QStackedWidget()
        layout.addWidget(self.content_stack, 1)

        for index, spec in enumerate(get_generators()):
            item = NavButton()
            item.clicked.connect(lambda i=index: self._switch_page(i))
            side.addWidget(item)
            if index == 0:
                item.setChecked(True)
            self._nav_items.append(item)

            page = spec.page_factory(self.i18n, self.theme, self.settings)
            self._pages.append(page)
            self.content_stack.addWidget(page)

        side.addStretch()

        self.lang_label = make_label("", "sidebarSection")
        side.addWidget(self.lang_label)
        lang_frame = QFrame()
        lang_frame.setObjectName("Segment")
        lang_layout = QHBoxLayout(lang_frame)
        lang_layout.setContentsMargins(3, 3, 3, 3)
        lang_layout.setSpacing(2)
        self.lang_group = QButtonGroup(self)
        self.lang_group.setExclusive(True)
        self.lang_buttons: Dict[str, QPushButton] = {}
        for code in ("es", "en"):
            button = QPushButton(code.upper())
            button.setProperty("variant", "segment")
            button.setCheckable(True)
            button.clicked.connect(lambda _checked=False, c=code: self._change_language(c))
            self.lang_group.addButton(button)
            self.lang_buttons[code] = button
            lang_layout.addWidget(button, 1)
        side.addWidget(lang_frame)
        side.addSpacing(4)

        self.theme_btn = QPushButton()
        self.theme_btn.setProperty("variant", "ghost")
        self.theme_btn.setCursor(Qt.PointingHandCursor)
        self.theme_btn.clicked.connect(self._toggle_theme)
        side.addWidget(self.theme_btn)

    def _connect_language_buttons(self) -> None:
        self.lang_buttons[self.i18n.locale].setChecked(True)

    # -------------------------------------------------------------- actions

    def _switch_page(self, index: int) -> None:
        self.content_stack.setCurrentIndex(index)
        for i, item in enumerate(self._nav_items):
            item.setChecked(i == index)

    def _change_language(self, code: str) -> None:
        self.i18n.set_locale(code)
        if self.settings is not None:
            self.settings.setValue("language", code)
        self.lang_buttons[code].setChecked(True)

    def _toggle_theme(self) -> None:
        self.theme.toggle()
        if self.settings is not None:
            self.settings.setValue("theme", self.theme.mode)

    def _on_theme_changed(self) -> None:
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(self.theme.qss())
        self._refresh_theme_button()

    def _refresh_theme_button(self) -> None:
        key = "theme.to_light" if self.theme.mode == "dark" else "theme.to_dark"
        self.theme_btn.setText(self.i18n.t(key))

    # ---------------------------------------------------------- translation

    def retranslate(self) -> None:
        t = self.i18n.t
        self.setWindowTitle(f"{t('app.name')} · {t('grundig.title')}")
        self.brand_label.setText(t("app.name"))
        self.tagline_label.setText(t("app.tagline"))
        self.section_label.setText(t("nav.section"))
        self.lang_label.setText(t("lang.label"))
        for spec, item in zip(get_generators(), self._nav_items):
            item.title_label.setText(t(spec.title_key))
            item.subtitle_label.setText(t(spec.subtitle_key))
        self.lang_buttons["es"].setChecked(self.i18n.locale == "es")
        self.lang_buttons["en"].setChecked(self.i18n.locale == "en")
        self._refresh_theme_button()

    # ------------------------------------------------------------ geometry

    def _restore_geometry(self) -> None:
        if self.settings is None:
            return
        geometry = self.settings.value("window/geometry")
        if geometry is not None:
            try:
                self.restoreGeometry(geometry)
            except Exception:
                pass

    def closeEvent(self, event) -> None:
        if self.settings is not None:
            self.settings.setValue("window/geometry", self.saveGeometry())
        super().closeEvent(event)
