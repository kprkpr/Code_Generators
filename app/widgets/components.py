"""Reusable styled widgets for Generators."""

from __future__ import annotations

from PySide6.QtCore import QRegularExpression, Qt, Signal
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.theme import ThemeManager
from generators.grundig.engine import DEFAULT, GREEN, RED, YELLOW

MONO_STACK = '"DejaVu Sans Mono", "Consolas", "Menlo", "Courier New", monospace'


def repolish(widget: QWidget) -> None:
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def make_label(text: str = "", role: str | None = None, *, wrap: bool = False) -> QLabel:
    label = QLabel(text)
    if role:
        label.setProperty("role", role)
    label.setWordWrap(wrap)
    return label


class Card(QFrame):
    def __init__(self, margins=(18, 16, 18, 16), spacing: int = 10, parent=None):
        super().__init__(parent)
        self.setProperty("card", True)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(*margins)
        self.body.setSpacing(spacing)


class Banner(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("role", "banner")
        self.setProperty("level", "info")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 9, 12, 9)
        self.label = make_label("", "bannerText", wrap=True)
        layout.addWidget(self.label)
        self.hide()

    def show_text(self, text: str, level: str = "info") -> None:
        self.label.setText(text)
        self.setProperty("level", level)
        repolish(self)
        self.show()

    def clear_message(self) -> None:
        self.hide()


class ByteField(QWidget):
    text_changed = Signal(int, str)

    def __init__(
        self,
        index: int,
        i18n,
        theme: ThemeManager,
        *,
        readonly: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self.index = index
        self.i18n = i18n
        self.theme = theme
        self.readonly = readonly
        self._color = DEFAULT
        self._address = ""
        self._note = ""

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._build_box())

        self._apply_style()

    def _build_box(self) -> QFrame:
        self.box = QFrame(self)
        self.box.setObjectName("ByteBox")
        self.box.setMinimumWidth(74)
        layout = QVBoxLayout(self.box)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(1)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.address_label = QLabel("")
        self.address_label.setObjectName("ByteAddress")
        self.address_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.status_icon = QLabel("")
        self.status_icon.setObjectName("ByteStatusIcon")
        self.status_icon.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.status_icon.setFixedWidth(16)
        top.addWidget(self.address_label)
        top.addStretch()
        top.addWidget(self.status_icon)
        layout.addLayout(top)

        self.input = QLineEdit("")
        self.input.setObjectName("ByteInput")
        self.input.setAlignment(Qt.AlignCenter)
        self.input.setMaxLength(2)
        self.input.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[0-9A-Fa-f]{0,2}$"), self.input)
        )
        self.input.setReadOnly(self.readonly)
        self.input.setFocusPolicy(Qt.StrongFocus if not self.readonly else Qt.ClickFocus)
        self.input.textEdited.connect(lambda text: self.text_changed.emit(self.index, text))
        layout.addWidget(self.input)

        self.status_label = QLabel("")
        self.status_label.setObjectName("ByteStatus")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setFixedHeight(14)
        layout.addWidget(self.status_label)
        return self.box

    # -- data --------------------------------------------------------------

    def set_address(self, text: str) -> None:
        self._address = text
        self.address_label.setText(text)
        self._update_tooltip()

    def value(self) -> str:
        return self.input.text()

    def set_value(self, text: str) -> None:
        if self.input.text() == text:
            return
        self.input.blockSignals(True)
        self.input.setText(text)
        self.input.blockSignals(False)

    def set_status(self, color: str, note: str = "") -> None:
        self._color = color
        self._note = note
        self._apply_style()

    def _update_tooltip(self) -> None:
        header = f"E{self.index}"
        if self._address:
            header += f" · {self._address}"
        text = header
        if self._note:
            text += "\n" + self._note
        if self.readonly:
            text += "\n" + self.i18n.t("group.mirror_tip")
        self.box.setToolTip(text)
        self.input.setToolTip(text)

    # -- appearance --------------------------------------------------------

    def _apply_style(self) -> None:
        c = self.theme.palette()
        color = self._color
        if color == GREEN:
            border, bg, fg = c["green"], c["green_bg"], c["green"]
            icon, status = "✓", self.i18n.t("status.ok")
        elif color == YELLOW:
            border, bg, fg = c["yellow"], c["yellow_bg"], c["yellow"]
            icon, status = "!", self.i18n.t("status.warn")
        elif color == RED:
            border, bg, fg = c["red"], c["red_bg"], c["red"]
            icon, status = "✕", self.i18n.t("status.bad")
        else:
            border, bg, fg = c["border"], c["card2"], c["muted"]
            icon, status = "", ""

        self.status_icon.setText(icon)
        self.status_label.setText(status)
        self.box.setStyleSheet(
            f"""
            #ByteBox {{
                background: {bg};
                border: 1.5px solid {border};
                border-radius: 12px;
            }}
            #ByteBox QLabel {{
                background: transparent;
                border: none;
            }}
            #ByteAddress {{
                color: {c['muted']};
                font-family: {MONO_STACK};
                font-size: 11px;
                font-weight: 700;
            }}
            #ByteStatusIcon {{
                color: {fg};
                font-size: 13px;
                font-weight: 800;
            }}
            #ByteStatus {{
                color: {fg};
                font-size: 10px;
                font-weight: 700;
            }}
            #ByteInput {{
                background: transparent;
                border: none;
                padding: 0px;
                color: {c['text']};
                font-family: {MONO_STACK};
                font-size: 23px;
                font-weight: 800;
                selection-background-color: {c['accent']};
                selection-color: {c['accent_text']};
            }}
            """
        )
        self._update_tooltip()

    def apply_theme(self) -> None:
        self._apply_style()


def hline(theme: ThemeManager) -> QFrame:
    line = QFrame()
    line.setFixedHeight(1)
    line.setStyleSheet(f"background: {theme.color('border')}; border: none;")
    return line


def spacer() -> QWidget:
    widget = QWidget()
    widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    return widget


class NavButton(QFrame):
    """Sidebar navigation block with a title and a subtitle."""

    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("variant", "nav")
        self.setProperty("checked", "false")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self._checked = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(1)
        self.title_label = make_label("", "navTitle")
        self.subtitle_label = make_label("", "navSubtitle")
        layout.addWidget(self.title_label)
        layout.addWidget(self.subtitle_label)

    def setChecked(self, checked: bool) -> None:
        self._checked = bool(checked)
        self.setProperty("checked", "true" if checked else "false")
        repolish(self)

    def isChecked(self) -> bool:
        return self._checked

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)
