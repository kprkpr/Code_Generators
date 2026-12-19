"""Supported radio models and EEPROM byte layouts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

# Addresses (E1..E8) stored for each 8-byte layout.
LAYOUTS: Dict[str, List[str]] = {
    "A": ["00h", "01h", "02h", "03h", "1FCh", "1FDh", "1FEh", "1FFh"],
    "B": ["00h", "01h", "02h", "03h", "7Ch", "7Dh", "7Eh", "7Fh"],
    "C": ["00h", "01h", "02h", "03h", "FCh", "FDh", "FEh", "FFh"],
    "D": ["00h", "01h", "02h", "03h", "0Ch", "0Dh", "0Eh", "0Fh"],
    "E": ["10h", "11h", "12h", "13h", "14h", "15h", "16h", "17h"],
    "F": ["00h", "01h", "02h", "03h", "04h", "05h", "06h", "07h"],
    "G": ["70h", "71h", "74h", "75h", "78h", "79h", "7Ch", "7Dh"],
    "H": ["10h", "11h", "14h", "15h", "18h", "19h", "1Ch", "1Dh"],
}

RANGE_LABELS = {0: "0000-1999", 1: "0000-9999"}


@dataclass(frozen=True)
class Model:
    id: int
    name: str
    eeprom: str
    layout: str
    mode: int
    hint_addresses: Optional[str] = None

    @property
    def range_label(self) -> str:
        return RANGE_LABELS[self.mode]

    @property
    def family(self) -> str:
        return self.name.split()[0]

    @property
    def addresses(self) -> List[str]:
        return LAYOUTS[self.layout]

    @property
    def uses_93c46(self) -> bool:
        return "93C46" in self.eeprom


# (id, name, EEPROM, layout, mode, hint_addresses)
_RAW_MODELS = [
    (1, "AD 182H FIAT", "24C08", "A", 0, None),
    (2, "SC 303B OPEL", "GRN-001/002 (93C46)", "B", 0, None),
    (3, "WKC 1630", "24C02 in D17011GF", "C", 0, None),
    (4, "WKC 1650", "24C02 in D17011GF", "C", 0, None),
    (5, "WKC 1670", "GRS-003 (24C02)", "C", 0, None),
    (6, "WKC 1703", "GRN-008 (24C04)", "A", 0, None),
    (7, "WKC 1704", "GRX-007 (24C04)", "A", 0, None),
    (8, "WKC 1705", "24LC08", "A", 0, None),
    (9, "WKC 1903", "GRN-004 (24C04)", "A", 0, None),
    (10, "WKC 1904", "GRX-008 (24C04)", "A", 0, None),
    (11, "WKC 2670", "GRS-003 (24C02)", "C", 0, None),
    (12, "WKC 2680", "GRS-003 (24C02)", "C", 0, None),
    (13, "WKC 2803", "GRM-003 (24C02)", "C", 0, None),
    (14, "WKC 2803A", "GRX-008 (24C04)", "A", 0, None),
    (15, "WKC 2804", "GRS-003 (24C02)", "C", 0, None),
    (16, "WKC 2805", "GRS-003 (24C02)", "C", 0, None),
    (17, "WKC 2841", "GRN-001 (93C46)", "B", 0, None),
    (18, "WKC 2842", "GRO-002 (93C46)", "B", 0, None),
    (19, "WKC 3650", "24C02 in D17011GF", "C", 0, None),
    (20, "WKC 3670", "24C02", "C", 0, None),
    (21, "WKC 3680", "24C02", "C", 0, None),
    (22, "WKC 3703", "24C04", "A", 0, None),
    (23, "WKC 3705", "24C08", "A", 0, None),
    (24, "WKC 3803", "GRM-003 (24C02)", "C", 0, None),
    (25, "WKC 3904", "GRX-008 (24C04)", "A", 0, None),
    (26, "WKC 3905", "GRX-006 (24C04)", "A", 0, None),
    (27, "SOUND 3000 MERCEDES", "24C04", "A", 0, None),
    (28, "WKC 4804", "GRS-003 (24C02)", "C", 0, None),
    (29, "WKC 4805", "GRM-003 (24C02)", "C", 0, None),
    (30, "CAR 200 (D)", "24C016 (24C01)", "D", 1, None),
    (31, "CHALLENGE 400", "24LC04 SMD", "E", 1, None),
    (32, "CHALLENGE 500", "24LC04 SMD", "E", 1, None),
    (33, "CHALLENGE 600 CD", "24C08", "E", 1, None),
    (34, "EC 4000 RDS", "24C16", "F", 1, None),
    (35, "EC 4200 RDS", "24C16", "F", 1, None),
    (36, "EC 4290 CD", "24C16", "F", 1, None),
    (37, "EC 4600 RDS", "24LC16", "F", 1, None),
    (38, "EC 4790 CD", "24C16", "G", 1, None),
    (39, "R 100 D", "93C46", "D", 1, None),
    (40, "SCD 3390", "24C08", "E", 1, None),
    (41, "SEAT AURA", "24LC16", "H", 1, "B0h  B1h     B4h  B5h      B8h  B9h"),
    (42, "SEAT BRISA", "24LC16", "H", 1, "B0h  B1h     B4h  B5h      B8h  B9h"),
    (43, "SKODA MS201A", "24C08 SMD", "E", 1, None),
    (44, "SKODA SYMPHONY", "24LC16", "H", 1, None),
    (45, "WKC 3200", "24C04", "E", 1, None),
    (46, "WKC 3201", "24C04", "E", 1, None),
    (47, "WKC 3300", "24LC04 SMD", "E", 1, None),
    (48, "WKC 3301", "24LC04 SMD", "E", 1, None),
    (49, "VW ALPHA IV", "24C02 in D17011GF", "C", 0, None),
    (50, "WKC 3707", "24C08", "A", 0, None),
    (51, "WKC 3841", "GRN/GRO-002 (93C46)", "B", 0, None),
    (52, "WKC 3860", "GRN-001 (93C46)", "B", 0, None),
]

MODELS: Dict[int, Model] = {
    raw[0]: Model(
        id=raw[0],
        name=raw[1],
        eeprom=raw[2],
        layout=raw[3],
        mode=raw[4],
        hint_addresses=raw[5],
    )
    for raw in _RAW_MODELS
}

DEFAULT_MODEL = 27  # SOUND 3000 MERCEDES

FAMILY_ORDER = [
    "WKC",
    "SOUND",
    "SEAT",
    "SKODA",
    "VW",
    "CHALLENGE",
    "EC",
    "SCD",
    "CAR",
    "R",
    "AD",
    "SC",
]


def get_model(model_id: int) -> Model:
    return MODELS[model_id]


def model_count() -> int:
    return len(MODELS)


def parse_address(text: str) -> int:
    """Convert an address label such as ``1FCh`` to an integer."""
    value = text.strip().lower()
    if value.endswith("h"):
        value = value[:-1]
    return int(value, 16)
