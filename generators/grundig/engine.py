"""Calculation engine for Grundig radio codes.

The engine is UI independent: it holds the values entered for a selected
model and exposes the operations (check, repair, swap, toggle, favourite
code search and SAFE stepping) together with a structured :class:`Notice`
that the interface translates.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional

from .catalog import DEFAULT_MODEL, MODELS

# Result colours for each byte/field.
GREEN = "green"
YELLOW = "yellow"
RED = "red"
DEFAULT = "default"

# Code state values.
STATE_UNKNOWN = "unknown"
STATE_ACTIVE = "active"
STATE_INACTIVE = "inactive"

_HEX_RE = re.compile(r"^[0-9A-Fa-f]+$")
_INT_RE = re.compile(r"^[+-]?(?:\$[0-9A-Fa-f]+|0[xX][0-9A-Fa-f]+|[xX][0-9A-Fa-f]+|[0-9]+)$")

# Table of the 12-bit code transform.
_CODE_MASKS = (
    0x101,
    0x202,
    0x404,
    0x008,
    0x011,
    0x022,
    0x044,
    0x088,
    0x111,
    0x222,
    0x444,
    0x088,
)

_SAFE_PAIRS = {
    0x0F: ("1", "10", GREEN),
    0x1E: ("2", "9", YELLOW),
    0x2D: ("3", "8", YELLOW),
    0x3C: ("4", "7", YELLOW),
    0x4B: ("5", "6", YELLOW),
    0x5A: ("6", "5", YELLOW),
    0x69: ("7", "4", YELLOW),
    0x78: ("8", "3", YELLOW),
    0x87: ("9", "2", YELLOW),
}

SAFE_MASKS = {
    1: 0x0F,
    2: 0x1E,
    3: 0x2D,
    4: 0x3C,
    5: 0x4B,
    6: 0x5A,
    7: 0x69,
    8: 0x78,
    9: 0x87,
}

SAFE_PAIRS = _SAFE_PAIRS


class GrundigInputError(ValueError):
    """Raised when a value cannot be parsed."""


@dataclass(frozen=True)
class Notice:
    key: str
    params: Mapping[str, Any] = field(default_factory=dict)


def parse_hex(text: str) -> int:
    if not isinstance(text, str) or not _HEX_RE.match(text.strip()):
        raise GrundigInputError("invalid_hex")
    return int(text.strip(), 16)


def parse_int(text: str) -> int:
    if not isinstance(text, str):
        raise GrundigInputError("invalid_int")
    value = text.strip()
    if not _INT_RE.match(value):
        raise GrundigInputError("invalid_int")
    sign = 1
    if value[0] in "+-":
        if value[0] == "-":
            sign = -1
        value = value[1:]
    if value.startswith("$"):
        return sign * int(value[1:], 16)
    if value.startswith(("0x", "0X")):
        return sign * int(value[2:], 16)
    if value.startswith(("x", "X")):
        return sign * int(value[1:], 16)
    return sign * int(value, 10)


def int_to_hex(value: int, digits: int = 2) -> str:
    return format(int(value), f"0{digits}X")


def int_to_dec(value: int) -> str:
    return str(int(value))


def compute_code(edit1: str, edit2: str, mode: int = 0) -> int:
    """Return the numeric radio code for the two key bytes."""
    combined = edit1 + edit2[0]
    bits = "".join(f"{int(ch, 16):04b}" for ch in combined)[:12]
    if len(bits) < 12:
        raise GrundigInputError("invalid_length")

    value = 0x700
    for index, mask in enumerate(_CODE_MASKS):
        if bits[11 - index] == "1":
            value ^= mask

    if mode == 1:
        if len(edit2) < 2:
            raise GrundigInputError("invalid_length")
        nibble = int(edit2[1], 16)
        value += (nibble ^ 0x0F) << 12
        text = int_to_dec(value)
        if len(text) == 5:
            text = text[1:]
        value = int(text)
    return value


def compute_code_text(edit1: str, edit2: str, mode: int = 0) -> str:
    return int_to_dec(compute_code(edit1, edit2, mode)).zfill(4)


class GrundigState:
    """Mutable state of the generator.

    Field indices 1..12:
      1,2   key bytes (E1, E2)
      3,4   control bytes (E3, E4)
      5,6   SAFE/state bytes (E5, E6)
      7,8   mirror bytes (E7, E8, read-only in the interface)
      9     generated CODE
      10    SAFE value
      11    favourite CODE target
      12    timer ("or:") value
    """

    def __init__(self) -> None:
        self.fields: Dict[int, str] = {i: "" for i in range(1, 13)}
        self.fields[10] = "1"
        self.fields[11] = "0000"
        self.fields[12] = "10"
        self.colors: Dict[int, str] = {i: DEFAULT for i in range(1, 10)}
        self.mode = 0
        self.selected_model = DEFAULT_MODEL
        model = MODELS[DEFAULT_MODEL]
        self.layout = model.layout
        self.eeprom = model.eeprom
        self.hint_addresses = model.hint_addresses
        self.code_state = STATE_UNKNOWN
        self.toggle_enabled = False
        self.notice: Optional[Notice] = None
        self.clear_form()

    # -- helpers -----------------------------------------------------------

    def set_notice(self, key: str, **params: Any) -> None:
        self.notice = Notice(key, params)

    def set_field(self, index: int, value: str, *, mirror: bool = True) -> None:
        if index not in self.fields:
            raise IndexError(index)
        self.fields[index] = value
        if mirror:
            if index == 5:
                self.fields[7] = value.upper()
            elif index == 6:
                self.fields[8] = value.upper()

    def clear_colors(self) -> None:
        for i in range(1, 10):
            self.colors[i] = DEFAULT

    def reset_results(self) -> None:
        """Clear computed results and byte colours, keeping the inputs."""
        self.clear_colors()
        self.fields[9] = ""
        self.fields[10] = ""
        self.fields[12] = ""
        self.code_state = STATE_UNKNOWN
        self.toggle_enabled = False
        self.notice = None

    # -- operations --------------------------------------------------------

    def clear_form(self) -> None:
        for i in range(1, 10):
            self.fields[i] = ""
        self.fields[7] = ""
        self.fields[8] = ""
        self.fields[10] = "1"
        self.fields[12] = "10"
        self.clear_colors()
        self.code_state = STATE_UNKNOWN
        self.toggle_enabled = False
        self.notice = None

    def select_model(self, model_id: int) -> None:
        if model_id not in MODELS:
            raise KeyError(model_id)
        model = MODELS[model_id]
        self.selected_model = model_id
        self.layout = model.layout
        self.eeprom = model.eeprom
        self.mode = model.mode
        self.hint_addresses = model.hint_addresses

    def adv5_change(self) -> None:
        self.fields[7] = self.fields[5].upper()

    def adv6_change(self) -> None:
        self.fields[8] = self.fields[6].upper()

    def check(self, trigger: int) -> None:
        """Run an operation.

        ``trigger`` selects the operation: 8 = check, 16 = repair, 32 = SAFE
        step.  The current byte pairs determine what is actually executed.
        """
        self.notice = None
        bits = 0
        if len(self.fields[1]) >= 2 and len(self.fields[2]) >= 2:
            bits |= 1
        else:
            self.fields[1] = ""
            self.fields[2] = ""
        if len(self.fields[3]) >= 2 and len(self.fields[4]) >= 2:
            bits |= 2
        else:
            self.fields[3] = ""
            self.fields[4] = ""
        if len(self.fields[5]) >= 2 and len(self.fields[6]) >= 2:
            bits |= 4
        else:
            self.fields[5] = ""
            self.fields[6] = ""
            self.fields[7] = ""
            self.fields[8] = ""

        total = bits + trigger
        if 7 < total < 15:
            self.set_notice("notice.check_incomplete")
        elif total == 15:
            self.full_check()
        elif total in (16, 18):
            self.set_notice("notice.repair_need_bytes")
        elif total in (17, 19, 21, 23):
            self.repair_first()
        elif total in (20, 22):
            self.repair_safe()
        elif 35 < total < 40:
            self.repair_safe()

    def full_check(self) -> None:
        """Check all bytes, compute CODE/SAFE and update byte colours."""
        f = self.fields
        c = self.colors

        code_text = compute_code_text(f[1], f[2], self.mode)
        f[9] = code_text

        if int(code_text) < 2000 or self.mode != 0:
            c[1] = c[2] = GREEN
        else:
            c[1] = c[2] = RED

        b1 = parse_hex(f[1])
        b2 = parse_hex(f[2])
        c[3] = GREEN if parse_hex(f[3]) == (b1 ^ 0x34) else RED
        c[4] = GREEN if parse_hex(f[4]) == (b2 ^ 0x12) else RED

        active_value = b2 ^ 0x69
        inactive_value = b2 ^ 0x96
        e6 = parse_hex(f[6])
        e8 = parse_hex(f[8])
        c[6] = RED
        c[8] = RED
        self.code_state = STATE_UNKNOWN
        self.toggle_enabled = False
        if active_value == e6:
            c[6] = GREEN
            self.code_state = STATE_ACTIVE
            self.toggle_enabled = True
        if active_value == e8:
            c[8] = GREEN
        if inactive_value == e6:
            c[6] = GREEN
            self.code_state = STATE_INACTIVE
            self.toggle_enabled = True
        if inactive_value == e8:
            c[8] = GREEN

        safe_xor = parse_hex(f[5]) ^ b1
        c[5] = RED
        c[7] = RED
        f[10] = ""
        f[12] = ""
        if safe_xor in _SAFE_PAIRS:
            left, right, color = _SAFE_PAIRS[safe_xor]
            c[5] = c[7] = color
            f[10] = left
            f[12] = right

    def repair_first(self) -> None:
        """Fill bytes 3..8 and SAFE from the key bytes 1 and 2."""
        f = self.fields
        c = self.colors
        v1 = parse_hex(f[1])
        v2 = parse_hex(f[2])
        f[3] = int_to_hex(v1 ^ 0x34)
        f[4] = int_to_hex(v2 ^ 0x12)
        f[5] = int_to_hex(v1 ^ 0x0F)
        f[6] = int_to_hex(v2 ^ 0x69)
        f[7] = f[5]
        f[8] = f[6]
        c[3] = c[4] = c[5] = c[6] = c[7] = c[8] = GREEN
        f[10] = "1"
        f[12] = "10"
        self.full_check()

    def repair_safe(self) -> None:
        """Fill bytes 1..4 from SAFE and bytes 5 and 6."""
        f = self.fields
        safe = parse_int(f[10])
        e5 = parse_hex(f[5])
        e6 = parse_hex(f[6])
        mask = SAFE_MASKS.get(safe, 0)
        value = e5 ^ mask
        f[1] = int_to_hex(value)
        f[2] = int_to_hex(e6 ^ 0x69)
        f[3] = int_to_hex(value ^ 0x34)
        f[4] = int_to_hex(e6 ^ 0x7B)
        self.full_check()

    def toggle_active(self) -> None:
        """Invert the active/inactive state encoded in byte 6."""
        self.notice = None
        f = self.fields
        value = parse_hex(f[6])
        new_hex = int_to_hex(value ^ 0xFF)
        f[6] = new_hex
        f[8] = new_hex
        b2 = parse_hex(f[2])
        diff = b2 ^ parse_hex(f[6])
        self.code_state = STATE_UNKNOWN
        if diff == 0x69:
            self.code_state = STATE_ACTIVE
        if diff == 0x96:
            self.code_state = STATE_INACTIVE

    def swap(self) -> None:
        """Swap each byte pair and clear computed results."""
        self.notice = None
        f = self.fields
        f[1], f[2] = f[2].upper(), f[1].upper()
        f[3], f[4] = f[4].upper(), f[3].upper()
        f[5], f[6] = f[6].upper(), f[5].upper()
        f[7] = f[5]
        f[8] = f[6]
        self.clear_colors()
        f[9] = ""
        f[10] = ""
        self.code_state = STATE_UNKNOWN
        self.toggle_enabled = False

    def updown_click(self) -> None:
        """Update the timer value for the current SAFE and recalculate."""
        safe = parse_int(self.fields[10])
        self.fields[12] = int_to_dec((safe ^ 0x0F) - 4)
        self.check(32)

    def calc_favourite(self) -> bool:
        """Find the first key byte pair that produces the favourite CODE."""
        f = self.fields
        self.notice = None
        text = f[11]
        if len(text) < 4:
            self.set_notice("notice.favourite_short")
            return False
        target = parse_int(text)
        if target > 1999 and self.mode == 0:
            self.set_notice("notice.favourite_out_of_range", limit="1999")
            return False

        for value in range(65536):
            candidate = int_to_hex(value, 4)
            e1, e2 = candidate[:2], candidate[2:4]
            if int(compute_code_text(e1, e2, self.mode)) == target:
                self.set_field(1, e1, mirror=False)
                self.set_field(2, e2, mirror=False)
                self.repair_first()
                return True

        candidate = int_to_hex(65535, 4)
        self.set_field(1, candidate[:2], mirror=False)
        self.set_field(2, candidate[2:4], mirror=False)
        self.repair_first()
        self.set_notice("notice.favourite_impossible")
        return False


__all__ = [
    "GREEN",
    "YELLOW",
    "RED",
    "DEFAULT",
    "STATE_UNKNOWN",
    "STATE_ACTIVE",
    "STATE_INACTIVE",
    "GrundigInputError",
    "Notice",
    "GrundigState",
    "parse_hex",
    "parse_int",
    "int_to_hex",
    "int_to_dec",
    "compute_code",
    "compute_code_text",
    "SAFE_MASKS",
    "SAFE_PAIRS",
]
