import tempfile
import unittest
from pathlib import Path

from generators.grundig.dump import (
    DumpError,
    DumpImage,
    format_hexdump,
    load_dump,
    parse_hexdump,
    parse_ihex,
    patch_data,
    save_binary,
    save_hexdump,
)


def make_ihex_record(address: int, data: bytes, record_type: int = 0) -> str:
    count = len(data)
    header = bytes([count, (address >> 8) & 0xFF, address & 0xFF, record_type]) + data
    checksum = (-sum(header)) & 0xFF
    return ":" + (header + bytes([checksum])).hex().upper()


class DumpParsingTests(unittest.TestCase):
    def test_parse_standard_hexdump_with_ascii(self):
        text = (
            "00000000  12 34 26 26 00 00 00 00  00 00 00 00 00 00 00 00  .4&&............\n"
            "000001F0  00 00 00 00 00 00 00 00  00 00 00 00 1D 5D 1D 5D  .............].]\n"
        )
        data = parse_hexdump(text)
        self.assertEqual(data[0x00], 0x12)
        self.assertEqual(data[0x03], 0x26)
        self.assertEqual(data[0x1FC], 0x1D)
        self.assertEqual(data[0x1FF], 0x5D)
        self.assertEqual(len(data), 32)

    def test_parse_colon_and_h_addresses(self):
        text = "00h: 12 34 26 26\n10h: AB C4\n1FCh 1D 5D\n"
        data = parse_hexdump(text)
        self.assertEqual(data[0x00], 0x12)
        self.assertEqual(data[0x10], 0xAB)
        self.assertEqual(data[0x11], 0xC4)
        # "1FCh 1D 5D" uses a single space, handled by the h-suffix rule
        self.assertEqual(data[0x1FC], 0x1D)
        self.assertEqual(data[0x1FD], 0x5D)

    def test_parse_continuous_hex(self):
        data = parse_hexdump("12342626\n1D5D\n")
        self.assertEqual(data[0], 0x12)
        self.assertEqual(data[3], 0x26)
        self.assertEqual(data[4], 0x1D)
        self.assertEqual(data[5], 0x5D)

    def test_parse_ihex(self):
        lines = [
            make_ihex_record(0x0000, bytes([0x12, 0x34, 0x26, 0x26])),
            make_ihex_record(0x01FC, bytes([0x1D, 0x5D, 0x1D, 0x5D])),
            make_ihex_record(0, b"", 1),
        ]
        data = parse_ihex("\n".join(lines))
        self.assertEqual(data[0], 0x12)
        self.assertEqual(data[0x1FC], 0x1D)
        self.assertEqual(data[0x1FF], 0x5D)

    def test_parse_ihex_extended_linear_address(self):
        lines = [
            make_ihex_record(0, bytes([0x00, 0x01]), 4),
            make_ihex_record(0x0010, bytes([0xAA, 0xBB])),
            make_ihex_record(0, b"", 1),
        ]
        data = parse_ihex("\n".join(lines))
        self.assertEqual(data[0x10010], 0xAA)
        self.assertEqual(data[0x10011], 0xBB)

    def test_parse_ihex_invalid_checksum(self):
        line = make_ihex_record(0, bytes([0x12, 0x34]))
        bad = line[:-2] + "00"
        with self.assertRaises(DumpError) as ctx:
            parse_ihex(bad)
        self.assertEqual(ctx.exception.key, "dump.error.ihex")
        self.assertEqual(ctx.exception.params["line"], 1)


class DumpFileTests(unittest.TestCase):
    def test_load_binary_and_text_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            raw = bytes([0x12, 0x34, 0x26, 0x26])
            bin_path = root / "radio.bin"
            bin_path.write_bytes(raw)
            image = load_dump(bin_path)
            self.assertEqual(image.kind, "bin")
            self.assertEqual(image.read_hex(0), "12")
            self.assertEqual(image.read_hex(1), "34")
            self.assertEqual(image.size, 4)

            txt_path = root / "radio.txt"
            txt_path.write_text(
                "00000000  12 34 26 26 00 00 00 00 00 00 00 00 00 00 00 00  .4&&............\n",
                encoding="utf-8",
            )
            text_image = load_dump(txt_path)
            self.assertEqual(text_image.kind, "hexdump")
            self.assertEqual(text_image.read_hex(0), "12")

            hex_path = root / "radio.hex"
            hex_path.write_text(
                "\n".join(
                    [
                        make_ihex_record(0, bytes([0x12, 0x34])),
                        make_ihex_record(0, b"", 1),
                    ]
                ),
                encoding="utf-8",
            )
            ihex_image = load_dump(hex_path)
            self.assertEqual(ihex_image.kind, "ihex")
            self.assertEqual(ihex_image.read_hex(1), "34")

    def test_load_empty_and_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            empty = root / "empty.bin"
            empty.write_bytes(b"")
            with self.assertRaises(DumpError) as ctx:
                load_dump(empty)
            self.assertEqual(ctx.exception.key, "dump.error.empty")

            missing = root / "missing.bin"
            with self.assertRaises(DumpError) as ctx:
                load_dump(missing)
            self.assertEqual(ctx.exception.key, "dump.error.read")

            bad = root / "bad.txt"
            bad.write_text("nothing useful here", encoding="utf-8")
            with self.assertRaises(DumpError) as ctx:
                load_dump(bad)
            self.assertEqual(ctx.exception.key, "dump.error.format")

    def test_patch_and_format_roundtrip(self):
        dump = DumpImage(source_name="x.hex", kind="hexdump", data={i: 0 for i in range(16)})
        patched = patch_data(dump, {0x1FC: 0x1D, 0x1FD: 0x5D})
        self.assertEqual(len(patched), 0x1FE)
        self.assertEqual(patched[0x1FC], 0x1D)
        self.assertEqual(patched[0x1FD], 0x5D)
        text = format_hexdump(patched)
        self.assertIn("000001F0", text)
        reparsed = parse_hexdump(text)
        self.assertEqual(reparsed[0x1FC], 0x1D)
        self.assertEqual(reparsed[0x1FD], 0x5D)

    def test_save_binary_and_hexdump(self):
        dump = DumpImage(source_name="x.bin", kind="bin", data={0: 0x12, 1: 0x34, 0xFC: 0x01})
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            bin_path = root / "out.bin"
            save_binary(bin_path, dump, {1: 0x99, 0xFD: 0x77})
            content = bin_path.read_bytes()
            self.assertEqual(content[0], 0x12)
            self.assertEqual(content[1], 0x99)
            self.assertEqual(content[0xFD], 0x77)

            txt_path = root / "out.txt"
            save_hexdump(txt_path, dump, {0: 0xAA})
            reparsed = parse_hexdump(txt_path.read_text(encoding="utf-8"))
            self.assertEqual(reparsed[0], 0xAA)
            self.assertEqual(reparsed[1], 0x34)


if __name__ == "__main__":
    unittest.main(verbosity=2)
