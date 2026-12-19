"""Explanations for byte checks and step-by-step CODE calculation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Mapping

from .engine import (
    DEFAULT,
    GREEN,
    RED,
    YELLOW,
    GrundigInputError,
    GrundigState,
    int_to_hex,
    parse_hex,
)

LEVEL_BY_COLOR = {
    GREEN: "ok",
    YELLOW: "warn",
    RED: "bad",
    DEFAULT: "neutral",
}

FIELD_NAMES = {1: "E1", 2: "E2", 3: "E3", 4: "E4", 5: "E5", 6: "E6", 7: "E7", 8: "E8"}


@dataclass(frozen=True)
class FieldNote:
    key: str
    params: Mapping[str, Any] = field(default_factory=dict)
    level: str = "neutral"


def calculate_steps(e1: int, e2: int, mode: int) -> Dict[str, int]:
    """Return all intermediate values of the CODE calculation."""
    a = (e1 >> 4) & 0x0F
    b = e1 & 0x0F
    c = (e2 >> 4) & 0x0F
    d = e2 & 0x0F
    x = a ^ b
    y = x ^ c
    z1 = 7 ^ (a % 8)
    z = z1 ^ (c % 8)
    base = z * 256 + x * 16 + y
    extra = ((d ^ 0x0F) << 12) if mode == 1 else 0
    total = base + extra
    if mode == 1:
        text = str(total)
        if len(text) == 5:
            text = text[1:]
        code = int(text)
    else:
        code = base
    return {
        "e1": e1,
        "e2": e2,
        "a": a,
        "b": b,
        "c": c,
        "d": d,
        "x": x,
        "y": y,
        "z1": z1,
        "c_mod8": c % 8,
        "a_mod8": a % 8,
        "z": z,
        "base": base,
        "extra": extra,
        "total": total,
        "code": code,
        "mode": mode,
    }


def field_notes(state: GrundigState) -> Dict[int, FieldNote]:
    """Build per-byte explanations from the current colours and values."""
    f = state.fields
    c = state.colors
    notes: Dict[int, FieldNote] = {}

    for index in range(1, 9):
        color = c.get(index, DEFAULT)
        level = LEVEL_BY_COLOR.get(color, "neutral")
        if level == "neutral":
            continue
        name = FIELD_NAMES[index]
        params: Dict[str, Any]
        try:
            if index in (1, 2):
                code_text = f[9]
                if state.mode == 0:
                    if color == GREEN:
                        notes[index] = FieldNote(
                            "why.code_ok_range",
                            {"code": code_text, "range": "0000-1999"},
                            level,
                        )
                    else:
                        notes[index] = FieldNote(
                            "why.code_bad_range",
                            {"code": code_text, "limit": "1999"},
                            level,
                        )
                else:
                    notes[index] = FieldNote(
                        "why.code_ok_range",
                        {"code": code_text, "range": "0000-9999"},
                        level,
                    )
            elif index == 3:
                expected = int_to_hex(parse_hex(f[1]) ^ 0x34)
                if color == GREEN:
                    notes[index] = FieldNote(
                        "why.control_ok",
                        {"field": name, "actual": f[3], "source": "E1", "mask": "34", "expected": expected},
                        level,
                    )
                else:
                    notes[index] = FieldNote(
                        "why.control_bad",
                        {"field": name, "actual": f[3], "source": "E1", "mask": "34", "expected": expected},
                        level,
                    )
            elif index == 4:
                expected = int_to_hex(parse_hex(f[2]) ^ 0x12)
                if color == GREEN:
                    notes[index] = FieldNote(
                        "why.control_ok",
                        {"field": name, "actual": f[4], "source": "E2", "mask": "12", "expected": expected},
                        level,
                    )
                else:
                    notes[index] = FieldNote(
                        "why.control_bad",
                        {"field": name, "actual": f[4], "source": "E2", "mask": "12", "expected": expected},
                        level,
                    )
            elif index in (5, 7):
                xor_text = int_to_hex(parse_hex(f[5]) ^ parse_hex(f[1]))
                params = {"xor": xor_text}
                if color in (GREEN, YELLOW):
                    params.update({"safe": f[10], "timer": f[12]})
                    key = "why.safe_ok" if color == GREEN else "why.safe_warn"
                else:
                    key = "why.safe_bad"
                notes[index] = FieldNote(key, params, level)
            elif index in (6, 8):
                b2 = parse_hex(f[2])
                active_expected = int_to_hex(b2 ^ 0x69)
                inactive_expected = int_to_hex(b2 ^ 0x96)
                if color == GREEN:
                    if f[index].upper() == active_expected:
                        key = "why.state_active"
                        expected = active_expected
                    else:
                        key = "why.state_inactive"
                        expected = inactive_expected
                    notes[index] = FieldNote(
                        key,
                        {"field": name, "actual": f[index], "expected": expected},
                        level,
                    )
                else:
                    notes[index] = FieldNote(
                        "why.state_bad",
                        {
                            "field": name,
                            "actual": f[index],
                            "active": active_expected,
                            "inactive": inactive_expected,
                        },
                        level,
                    )
        except (GrundigInputError, KeyError, ValueError):
            continue
    return notes


def steps_for_state(state: GrundigState) -> Dict[str, int] | None:
    """Return calculation steps when bytes 1 and 2 are complete."""
    f = state.fields
    if len(f.get(1, "")) < 2 or len(f.get(2, "")) < 2:
        return None
    try:
        return calculate_steps(parse_hex(f[1]), parse_hex(f[2]), state.mode)
    except (GrundigInputError, ValueError):
        return None
