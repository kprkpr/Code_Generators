"""Reading and writing EEPROM dumps (binary, hexdump text and Intel HEX)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional

BINARY_EXTENSIONS = {".bin", ".rom", ".eep", ".eeprom", ".dmp"}
TEXT_EXTENSIONS = {".hex", ".txt", ".ihex", ".ihx", ".dump"}

_ADDR_COLON_RE = re.compile(r"^(?:0x)?([0-9A-Fa-f]{1,8})[hH]?\s*:\s*(.*)$")
_ADDR_GAP_RE = re.compile(r"^(?:0x)?([0-9A-Fa-f]{4,8})[hH]?\s{2,}(.*)$")
_ADDR_H_RE = re.compile(r"^((?:0x)?[0-9A-Fa-f]{1,8})[hH]\s+(.*)$")


class DumpError(Exception):
    """Error while loading a dump; ``key`` is a translation key."""

    def __init__(self, key: str, **params):
        super().__init__(key)
        self.key = key
        self.params = params


@dataclass
class DumpImage:
    source_name: str
    kind: str  # "bin" | "hexdump" | "ihex"
    data: Dict[int, int]

    def read_byte(self, address: int) -> Optional[int]:
        return self.data.get(address)

    def read_hex(self, address: int) -> Optional[str]:
        value = self.data.get(address)
        if value is None:
            return None
        return f"{value:02X}"

    @property
    def size(self) -> int:
        return len(self.data)

    @property
    def max_address(self) -> int:
        if not self.data:
            return -1
        return max(self.data)


def _is_hex_text(text: str) -> bool:
    return len(text) > 0 and all(ch in "0123456789abcdefABCDEF" for ch in text)


def _parse_byte_tokens(rest: str) -> List[int]:
    tokens = rest.strip().split()
    result: List[int] = []
    for token in tokens:
        if len(token) == 2 and _is_hex_text(token):
            result.append(int(token, 16))
        elif not result and len(token) > 2 and len(token) % 2 == 0 and _is_hex_text(token):
            result.extend(int(token[i : i + 2], 16) for i in range(0, len(token), 2))
        else:
            break
    return result


def parse_hexdump(text: str) -> Dict[int, int]:
    data: Dict[int, int] = {}
    next_address = 0
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith((";", "#", "//")):
            continue

        address: Optional[int] = None
        rest = line
        match = _ADDR_COLON_RE.match(line)
        if match:
            address = int(match.group(1), 16)
            rest = match.group(2)
        else:
            match = _ADDR_H_RE.match(line)
            if match:
                token = match.group(1)
                if token.lower().startswith("0x"):
                    token = token[2:]
                address = int(token, 16)
                rest = match.group(2)
            else:
                match = _ADDR_GAP_RE.match(line)
                if match:
                    address = int(match.group(1).rstrip("hH"), 16)
                    rest = match.group(2)

        values = _parse_byte_tokens(rest)
        if not values:
            continue
        start = address if address is not None else next_address
        for offset, value in enumerate(values):
            data[start + offset] = value
        next_address = start + len(values)
    return data


def parse_ihex(text: str) -> Dict[int, int]:
    data: Dict[int, int] = {}
    base = 0
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        if not line.startswith(":"):
            raise DumpError("dump.error.ihex", line=line_number)
        try:
            record = bytes.fromhex(line[1:])
        except ValueError as exc:
            raise DumpError("dump.error.ihex", line=line_number) from exc
        if len(record) < 5 or len(record) != record[0] + 5:
            raise DumpError("dump.error.ihex", line=line_number)
        if sum(record) & 0xFF != 0:
            raise DumpError("dump.error.ihex", line=line_number)
        count = record[0]
        address = (record[1] << 8) | record[2]
        record_type = record[3]
        payload = record[4 : 4 + count]
        if record_type == 0x00:
            for offset, value in enumerate(payload):
                data[base + address + offset] = value
        elif record_type == 0x01:
            break
        elif record_type == 0x02 and len(payload) == 2:
            base = ((payload[0] << 8) | payload[1]) << 4
        elif record_type == 0x04 and len(payload) == 2:
            base = ((payload[0] << 8) | payload[1]) << 16
    if not data:
        raise DumpError("dump.error.empty")
    return data


def _from_binary(name: str, raw: bytes) -> DumpImage:
    return DumpImage(source_name=name, kind="bin", data={i: b for i, b in enumerate(raw)})


def _looks_like_text(text: str) -> bool:
    return all(ch in "\r\n\t" or ch.isprintable() for ch in text)


def load_dump(path: str | Path) -> DumpImage:
    file_path = Path(path)
    try:
        raw = file_path.read_bytes()
    except OSError as exc:
        raise DumpError("dump.error.read", error=str(exc)) from exc
    if not raw:
        raise DumpError("dump.error.empty")

    name = file_path.name
    extension = file_path.suffix.lower()
    if extension in BINARY_EXTENSIONS:
        return _from_binary(name, raw)

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return _from_binary(name, raw)

    if not text.strip():
        raise DumpError("dump.error.empty")

    if not _looks_like_text(text):
        return _from_binary(name, raw)

    stripped_lines = [line.strip() for line in text.splitlines() if line.strip()]
    is_ihex_name = extension in {".ihex", ".ihx"}
    colon_lines = sum(1 for line in stripped_lines if line.startswith(":"))
    if colon_lines and (is_ihex_name or colon_lines == len(stripped_lines) or extension == ".hex"):
        return DumpImage(source_name=name, kind="ihex", data=parse_ihex(text))

    data = parse_hexdump(text)
    if data:
        return DumpImage(source_name=name, kind="hexdump", data=data)

    if extension in TEXT_EXTENSIONS:
        raise DumpError("dump.error.format")
    return _from_binary(name, raw)


def patch_data(dump: DumpImage, values: Mapping[int, int]) -> bytes:
    """Return the dump content with ``values`` applied at their addresses."""
    merged = dict(dump.data)
    merged.update(values)
    if not merged:
        return b""
    size = max(merged) + 1
    buffer = bytearray([0xFF]) * size
    for address, value in merged.items():
        if address < 0:
            continue
        buffer[address] = value & 0xFF
    return bytes(buffer)


def format_hexdump(data: bytes, width: int = 16) -> str:
    lines: List[str] = []
    for offset in range(0, len(data), width):
        chunk = data[offset : offset + width]
        hex_part = " ".join(f"{byte:02X}" for byte in chunk).ljust(width * 3 - 1)
        ascii_part = "".join(chr(byte) if 32 <= byte < 127 else "." for byte in chunk)
        lines.append(f"{offset:08X}  {hex_part}  {ascii_part}")
    return "\n".join(lines) + ("\n" if lines else "")


def save_binary(path: str | Path, dump: DumpImage, values: Mapping[int, int]) -> None:
    Path(path).write_bytes(patch_data(dump, values))


def save_hexdump(path: str | Path, dump: DumpImage, values: Mapping[int, int]) -> None:
    Path(path).write_text(format_hexdump(patch_data(dump, values)), encoding="utf-8")
