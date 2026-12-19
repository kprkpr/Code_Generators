"""Colour palettes and global stylesheet for Generators."""

from __future__ import annotations

from typing import Dict

from PySide6.QtCore import QObject, Signal

PALETTES: Dict[str, Dict[str, str]] = {
    "dark": {
        "bg": "#0e131a",
        "sidebar": "#131a23",
        "card": "#18212c",
        "card2": "#1e2937",
        "border": "#2b3a4b",
        "border_strong": "#40566e",
        "text": "#e8eef5",
        "muted": "#8fa0b3",
        "accent": "#2dd4bf",
        "accent_hover": "#5eead4",
        "accent_pressed": "#14b8a6",
        "accent2": "#818cf8",
        "accent_text": "#062a26",
        "green": "#34d399",
        "green_bg": "#123b2f",
        "yellow": "#fbbf24",
        "yellow_bg": "#463414",
        "red": "#f87171",
        "red_bg": "#4a1f25",
        "input_bg": "#101822",
        "hover": "#223142",
        "selection": "#1c3d44",
        "code_bg": "#111a24",
    },
    "light": {
        "bg": "#eef2f6",
        "sidebar": "#ffffff",
        "card": "#ffffff",
        "card2": "#f4f7fa",
        "border": "#dbe3ec",
        "border_strong": "#b6c5d6",
        "text": "#16212d",
        "muted": "#5d6f82",
        "accent": "#0f9d8a",
        "accent_hover": "#0b8575",
        "accent_pressed": "#0a7265",
        "accent2": "#4f5bd5",
        "accent_text": "#ffffff",
        "green": "#15803d",
        "green_bg": "#dcfce7",
        "yellow": "#b45309",
        "yellow_bg": "#fef3c7",
        "red": "#b91c1c",
        "red_bg": "#fee2e2",
        "input_bg": "#ffffff",
        "hover": "#eef3f8",
        "selection": "#d7f1ec",
        "code_bg": "#f4f7fa",
    },
}

QSS_TEMPLATE = """
* {{
    font-family: "Segoe UI", "Inter", "Noto Sans", "DejaVu Sans", sans-serif;
    font-size: 13px;
}}
QMainWindow, QDialog {{
    background: {bg};
}}
QWidget {{
    color: {text};
}}
QToolTip {{
    background: {card2};
    color: {text};
    border: 1px solid {border};
    padding: 5px;
}}
QScrollArea {{
    background: transparent;
    border: none;
}}
QScrollArea > QWidget > QWidget {{
    background: transparent;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: {border_strong};
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: {border_strong};
    border-radius: 4px;
    min-width: 30px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

QFrame[card="true"] {{
    background: {card};
    border: 1px solid {border};
    border-radius: 14px;
}}
QFrame#Sidebar {{
    background: {sidebar};
    border-right: 1px solid {border};
}}
QFrame#Segment {{
    background: {card2};
    border: 1px solid {border};
    border-radius: 10px;
}}
QFrame[role="banner"] {{
    border-radius: 10px;
    border: 1px solid {border};
    background: {card2};
}}
QFrame[role="banner"][level="info"] {{
    background: {selection};
    border: 1px solid {accent};
}}
QFrame[role="banner"][level="ok"] {{
    background: {green_bg};
    border: 1px solid {green};
}}
QFrame[role="banner"][level="warn"] {{
    background: {yellow_bg};
    border: 1px solid {yellow};
}}
QFrame[role="banner"][level="error"] {{
    background: {red_bg};
    border: 1px solid {red};
}}

QPushButton {{
    background: {card2};
    color: {text};
    border: 1px solid {border};
    border-radius: 9px;
    padding: 8px 14px;
    font-weight: 600;
}}
QPushButton:hover {{
    background: {hover};
    border-color: {border_strong};
}}
QPushButton:disabled {{
    color: {muted};
    background: {card2};
    border-color: {border};
}}
QPushButton[variant="primary"] {{
    background: {accent};
    color: {accent_text};
    border: 1px solid {accent};
    padding: 10px 18px;
    font-weight: 700;
}}
QPushButton[variant="primary"]:hover {{
    background: {accent_hover};
    border-color: {accent_hover};
}}
QPushButton[variant="primary"]:pressed {{
    background: {accent_pressed};
}}
QPushButton[variant="primary"]:disabled {{
    background: {card2};
    color: {muted};
    border-color: {border};
}}
QPushButton[variant="secondary"] {{
    background: {card2};
    border: 1px solid {border};
}}
QPushButton[variant="secondary"]:hover {{
    background: {hover};
    border-color: {border_strong};
}}
QPushButton[variant="ghost"] {{
    background: transparent;
    border: 1px solid {border};
    color: {muted};
}}
QPushButton[variant="ghost"]:hover {{
    background: {hover};
    color: {text};
    border-color: {border_strong};
}}
QFrame[variant="nav"] {{
    background: transparent;
    border: none;
    border-radius: 10px;
}}
QFrame[variant="nav"]:hover {{
    background: {hover};
}}
QFrame[variant="nav"][checked="true"] {{
    background: {selection};
}}
QLabel[role="navTitle"] {{
    font-size: 13px;
    font-weight: 700;
    color: {text};
    background: transparent;
}}
QLabel[role="navSubtitle"] {{
    font-size: 11px;
    font-weight: 500;
    color: {muted};
    background: transparent;
}}
QFrame[variant="nav"][checked="true"] QLabel[role="navTitle"] {{
    color: {accent};
}}
QFrame[variant="nav"][checked="true"] QLabel[role="navSubtitle"] {{
    color: {accent};
}}
QPushButton[variant="segment"] {{
    background: transparent;
    border: none;
    color: {muted};
    padding: 6px 12px;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton[variant="segment"]:hover {{
    color: {text};
}}
QPushButton[variant="segment"]:checked {{
    background: {card};
    color: {accent};
    font-weight: 700;
}}
QPushButton[variant="chip"] {{
    background: transparent;
    border: 1px solid {border};
    color: {muted};
    padding: 5px 10px;
    border-radius: 8px;
    font-size: 11px;
    font-weight: 600;
}}
QPushButton[variant="chip"]:hover {{
    color: {text};
    border-color: {border_strong};
}}
QPushButton[variant="chip"]:checked {{
    background: {selection};
    border-color: {accent};
    color: {accent};
}}
QPushButton[variant="step"] {{
    background: {card2};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 16px;
    font-weight: 700;
    min-width: 22px;
}}
QPushButton[variant="step"]:hover {{
    background: {hover};
    border-color: {accent};
    color: {accent};
}}
QPushButton[variant="step"]:disabled {{
    color: {muted};
    border-color: {border};
}}

QLineEdit {{
    background: {input_bg};
    border: 1px solid {border};
    border-radius: 9px;
    padding: 8px 10px;
    color: {text};
    selection-background-color: {accent};
    selection-color: {accent_text};
}}
QLineEdit:focus {{
    border: 1px solid {accent};
}}
QLineEdit:disabled {{
    color: {muted};
}}

QLabel[role="pageTitle"] {{
    font-size: 25px;
    font-weight: 800;
}}
QLabel[role="pageSubtitle"] {{
    color: {muted};
    font-size: 13px;
}}
QLabel[role="sectionTitle"] {{
    font-size: 15px;
    font-weight: 700;
}}
QLabel[role="cardTitle"] {{
    font-size: 12px;
    font-weight: 700;
    color: {muted};
}}
QLabel[role="muted"] {{
    color: {muted};
    font-size: 12px;
}}
QLabel[role="small"] {{
    color: {muted};
    font-size: 11px;
}}
QLabel[role="badge"] {{
    background: {card2};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 4px 9px;
    font-size: 11px;
    font-weight: 700;
    color: {text};
}}
QLabel[role="badgeAccent"] {{
    background: {selection};
    border: 1px solid {accent};
    border-radius: 8px;
    padding: 4px 9px;
    font-size: 11px;
    font-weight: 700;
    color: {accent};
}}
QLabel[role="mono"] {{
    font-family: "DejaVu Sans Mono", "Consolas", "Menlo", "Courier New", monospace;
}}
QLabel[role="code"] {{
    font-family: "DejaVu Sans Mono", "Consolas", "Menlo", "Courier New", monospace;
    font-size: 46px;
    font-weight: 800;
    color: {accent};
}}
QLabel[role="code"][empty="true"] {{
    color: {muted};
}}
QLabel[role="resultLabel"] {{
    font-size: 11px;
    font-weight: 700;
    color: {muted};
}}
QLabel[role="resultValue"] {{
    font-family: "DejaVu Sans Mono", "Consolas", "Menlo", "Courier New", monospace;
    font-size: 26px;
    font-weight: 700;
}}
QLabel[role="resultSub"] {{
    font-family: "DejaVu Sans Mono", "Consolas", "Menlo", "Courier New", monospace;
    font-size: 16px;
    font-weight: 700;
    color: {muted};
}}
QLabel[role="bigState"] {{
    font-size: 17px;
    font-weight: 800;
}}
QLabel[role="brand"] {{
    font-size: 19px;
    font-weight: 800;
}}
QLabel[role="brandSub"] {{
    font-size: 11px;
    color: {muted};
}}
QLabel[role="logo"] {{
    background: {accent};
    color: {accent_text};
    border-radius: 10px;
    font-size: 18px;
    font-weight: 800;
}}
QLabel[role="sidebarSection"] {{
    font-size: 10px;
    font-weight: 700;
    color: {muted};
}}
QLabel[role="modelName"] {{
    font-size: 13px;
    font-weight: 600;
}}
QLabel[role="modelSub"] {{
    font-size: 11px;
    color: {muted};
}}
QLabel[role="familyHeader"] {{
    font-size: 10px;
    font-weight: 700;
    color: {muted};
    padding: 8px 6px 2px 6px;
}}
QLabel[role="hint"] {{
    font-family: "DejaVu Sans Mono", "Consolas", "Menlo", "Courier New", monospace;
    font-size: 11px;
    color: {muted};
}}
QLabel[role="analysisText"] {{
    font-size: 12px;
}}
QLabel[role="formula"] {{
    font-family: "DejaVu Sans Mono", "Consolas", "Menlo", "Courier New", monospace;
    font-size: 12px;
    background: {code_bg};
    border: 1px solid {border};
    border-radius: 10px;
    padding: 10px;
    color: {text};
}}
QLabel[role="bannerText"] {{
    font-size: 12px;
    font-weight: 600;
}}
QLabel[role="modelTitle"] {{
    font-size: 21px;
    font-weight: 800;
}}

QListWidget {{
    background: transparent;
    border: none;
    outline: none;
}}
QListWidget::item {{
    border-radius: 8px;
    margin: 1px 0px;
    padding: 0px;
}}
QListWidget::item:hover {{
    background: {hover};
}}
QListWidget::item:selected {{
    background: {selection};
}}
QListWidget::item:disabled {{
    background: transparent;
}}

QTextBrowser {{
    background: transparent;
    border: none;
    color: {text};
    font-size: 13px;
}}
"""


class ThemeManager(QObject):
    changed = Signal()

    def __init__(self, mode: str = "light") -> None:
        super().__init__()
        self.mode = mode if mode in PALETTES else "light"
        self.colors = PALETTES[self.mode]

    def set_mode(self, mode: str) -> None:
        if mode not in PALETTES or mode == self.mode:
            return
        self.mode = mode
        self.colors = PALETTES[mode]
        self.changed.emit()

    def toggle(self) -> None:
        self.set_mode("light" if self.mode == "dark" else "dark")

    def color(self, key: str) -> str:
        return self.colors[key]

    def palette(self) -> Dict[str, str]:
        return self.colors

    def qss(self) -> str:
        return QSS_TEMPLATE.format(**self.colors)
