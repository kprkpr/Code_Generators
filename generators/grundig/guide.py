"""Builds the localized HTML guide for the Grundig generator."""

from __future__ import annotations

from typing import Dict, List

from app.theme import ThemeManager
from generators.grundig.catalog import LAYOUTS, MODELS
from generators.grundig.engine import GREEN, SAFE_MASKS, YELLOW
from generators.grundig.explanations import calculate_steps


def step_lines(i18n, steps: Dict[str, int]) -> List[str]:
    t = i18n.t
    lines = [t("steps.digits", **steps), t("steps.x", **steps), t("steps.y", **steps)]
    lines.append(t("steps.z", **steps))
    lines.append(t("steps.base", **steps))
    if steps["mode"] == 1:
        lines.append(t("steps.extra", **steps))
        lines.append(t("steps.total", **steps))
        lines.append(t("steps.code_trim", **steps))
    else:
        lines.append(t("steps.code", **steps))
    return lines


def _heading(text: str, colors: Dict[str, str]) -> str:
    return (
        f"<h2 style='color:{colors['accent']}; font-size:17px; margin-top:20px; "
        f"margin-bottom:6px;'>{text}</h2>"
    )


def _table(headers: List[str], rows: List[List[str]], colors: Dict[str, str], *,
           mono_col: int | None = None) -> str:
    parts = [
        f"<table cellspacing='0' cellpadding='5' border='1' "
        f"style='border-collapse:collapse; border-color:{colors['border']};'>"
    ]
    if headers:
        parts.append("<tr>")
        for header in headers:
            parts.append(
                f"<th align='left' style='background:{colors['card2']}; "
                f"color:{colors['muted']}; font-size:11px;'>{header}</th>"
            )
        parts.append("</tr>")
    for index, row in enumerate(rows):
        bg = colors["card2"] if index % 2 == 0 else colors["card"]
        parts.append(f"<tr style='background:{bg};'>")
        for col, cell in enumerate(row):
            style = f"background:{bg};"
            if mono_col is not None and col == mono_col:
                style += (
                    "font-family:'DejaVu Sans Mono','Consolas',monospace; font-size:11px;"
                )
            parts.append(f"<td style='{style}'>{cell}</td>")
        parts.append("</tr>")
    parts.append("</table>")
    return "".join(parts)


def _pre(lines: List[str], colors: Dict[str, str]) -> str:
    body = "<br>".join(line.replace(" ", "&nbsp;") for line in lines)
    return (
        f"<pre style='background:{colors['code_bg']}; color:{colors['text']}; "
        f"font-family:\"DejaVu Sans Mono\",\"Consolas\",monospace; font-size:12px; "
        f"padding:10px;'>{body}</pre>"
    )


def build_guide_html(i18n, theme: ThemeManager) -> str:
    t = i18n.t
    c = theme.palette()
    parts: List[str] = []

    parts.append(_heading(t("guide.quick_title"), c))
    parts.append(t("guide.quick_body"))

    parts.append(_heading(t("guide.bytes_title"), c))
    parts.append(t("guide.bytes_body"))

    parts.append(_heading(t("guide.safe_title"), c))
    parts.append(t("guide.safe_intro"))
    safe_rows: List[List[str]] = []
    for safe in range(1, 10):
        mask = SAFE_MASKS[safe]
        xor_text = f"{mask:02X}h"
        if mask == 0x0F:
            color = c[GREEN]
            color_label = t("guide.safe_green")
            left, right = "1", "10"
        else:
            color = c[YELLOW]
            color_label = t("guide.safe_yellow")
            pair = {
                0x1E: ("2", "9"),
                0x2D: ("3", "8"),
                0x3C: ("4", "7"),
                0x4B: ("5", "6"),
                0x5A: ("6", "5"),
                0x69: ("7", "4"),
                0x78: ("8", "3"),
                0x87: ("9", "2"),
            }[mask]
            left, right = pair
        safe_rows.append(
            [
                xor_text,
                left,
                right,
                f"<span style='color:{color}; font-weight:700;'>{color_label}</span>",
            ]
        )
    parts.append(
        _table(
            [
                t("guide.safe_col_xor"),
                t("guide.safe_col_safe"),
                t("guide.safe_col_timer"),
                t("guide.safe_col_color"),
            ],
            safe_rows,
            c,
            mono_col=0,
        )
    )

    parts.append(_heading(t("guide.calc_title"), c))
    parts.append(t("guide.calc_body"))

    parts.append(_heading(t("guide.example_title"), c))
    for title_key, e1, e2, mode in (
        ("guide.example1_title", 0x12, 0x34, 0),
        ("guide.example2_title", 0x12, 0x30, 1),
        ("guide.example3_title", 0xAB, 0xC4, 1),
    ):
        steps = calculate_steps(e1, e2, mode)
        parts.append(f"<h3 style='color:{c['text']}; font-size:13px;'>{t(title_key)}</h3>")
        parts.append(_pre(step_lines(i18n, steps), c))

    parts.append(_heading(t("guide.xor_title"), c))
    parts.append(t("guide.xor_intro"))
    xor_rows: List[List[str]] = []
    for row in range(16):
        cells = [f"{row:X}"]
        for col in range(16):
            cells.append(f"{row ^ col:X}")
        xor_rows.append(cells)
    parts.append(
        _table(
            [""] + [f"{v:X}" for v in range(16)],
            xor_rows,
            c,
            mono_col=0,
        )
    )

    parts.append(_heading(t("guide.mod8_title"), c))
    parts.append(t("guide.mod8_intro"))
    mod_rows = [
        [f"<b>{t('guide.mod8_col_hex')}</b>"] + [f"{v:X}" for v in range(16)],
        [f"<b>{t('guide.mod8_col_value')}</b>"] + [str(v) for v in range(16)],
        [f"<b>{t('guide.mod8_col_mod')}</b>"] + [str(v % 8) for v in range(16)],
    ]
    parts.append(_table([], mod_rows, c, mono_col=1))

    parts.append(_heading(t("guide.models_title"), c))
    parts.append(t("guide.models_intro"))
    model_rows: List[List[str]] = []
    for model_id in sorted(MODELS):
        model = MODELS[model_id]
        addresses = " ".join(LAYOUTS[model.layout])
        model_rows.append(
            [
                str(model.id),
                f"<b>{model.name}</b>",
                model.eeprom,
                model.range_label,
                addresses,
            ]
        )
    parts.append(
        _table(
            [
                t("guide.models_col_num"),
                t("guide.models_col_model"),
                t("guide.models_col_eeprom"),
                t("guide.models_col_range"),
                t("guide.models_col_addrs"),
            ],
            model_rows,
            c,
            mono_col=4,
        )
    )

    return (
        f"<html><body style='color:{c['text']}; font-family:\"Segoe UI\",\"DejaVu Sans\",sans-serif; "
        f"font-size:13px;'>{''.join(parts)}</body></html>"
    )
