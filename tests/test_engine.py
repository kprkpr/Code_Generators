import unittest

from generators.grundig.catalog import LAYOUTS, MODELS
from generators.grundig.engine import (
    GREEN,
    RED,
    STATE_ACTIVE,
    STATE_INACTIVE,
    STATE_UNKNOWN,
    YELLOW,
    GrundigInputError,
    GrundigState,
    compute_code,
    compute_code_text,
    int_to_hex,
    parse_hex,
    parse_int,
)


class ParseTests(unittest.TestCase):
    def test_parse_hex(self):
        self.assertEqual(parse_hex("1d"), 0x1D)
        self.assertEqual(parse_hex("FF"), 0xFF)
        with self.assertRaises(GrundigInputError):
            parse_hex("")
        with self.assertRaises(GrundigInputError):
            parse_hex("GG")

    def test_parse_int(self):
        self.assertEqual(parse_int("1792"), 1792)
        self.assertEqual(parse_int("$1F"), 31)
        self.assertEqual(parse_int("0x20"), 32)
        self.assertEqual(parse_int("x10"), 16)
        with self.assertRaises(GrundigInputError):
            parse_int("abc")

    def test_int_to_hex(self):
        self.assertEqual(int_to_hex(0x1D, 2), "1D")
        self.assertEqual(int_to_hex(0x1230, 4), "1230")


class CodeTests(unittest.TestCase):
    def test_code_vectors(self):
        self.assertEqual(compute_code("12", "34", 0), 1328)
        self.assertEqual(compute_code_text("12", "34", 0), "1328")
        self.assertEqual(compute_code("12", "30", 1), 2768)
        self.assertEqual(compute_code_text("12", "30", 1), "2768")
        self.assertEqual(compute_code("AB", "C4", 1), 5341)

    def test_hex_case_in_input(self):
        self.assertEqual(compute_code("1d", "5D", 0), compute_code("1D", "5D", 0))


class StateTests(unittest.TestCase):
    def test_initial_state(self):
        s = GrundigState()
        self.assertEqual(s.selected_model, 27)
        self.assertEqual(s.layout, "A")
        self.assertEqual(s.mode, 0)
        self.assertEqual(s.eeprom, "24C04")
        self.assertEqual(s.fields[10], "1")
        self.assertEqual(s.fields[11], "0000")
        self.assertEqual(s.fields[12], "10")
        for i in range(1, 10):
            self.assertEqual(s.fields[i], "")
        self.assertFalse(s.toggle_enabled)
        self.assertEqual(s.code_state, STATE_UNKNOWN)
        self.assertIsNone(s.notice)

    def test_full_check_vector_12_34(self):
        s = GrundigState()
        for idx, value in [(1, "12"), (2, "34"), (3, "26"), (4, "26"), (5, "1d"), (6, "5d")]:
            s.set_field(idx, value)
        self.assertEqual(s.fields[7], "1D")
        self.assertEqual(s.fields[8], "5D")
        s.check(8)
        self.assertEqual(s.fields[9], "1328")
        self.assertEqual(s.fields[10], "1")
        self.assertEqual(s.fields[12], "10")
        self.assertEqual(s.code_state, STATE_ACTIVE)
        self.assertTrue(s.toggle_enabled)
        for i in range(1, 9):
            self.assertEqual(s.colors[i], GREEN)
        self.assertIsNone(s.notice)

    def test_repair_first(self):
        s = GrundigState()
        s.set_field(1, "12")
        s.set_field(2, "34")
        s.check(16)
        self.assertEqual(s.fields[3], "26")
        self.assertEqual(s.fields[4], "26")
        self.assertEqual(s.fields[5], "1D")
        self.assertEqual(s.fields[6], "5D")
        self.assertEqual(s.fields[7], "1D")
        self.assertEqual(s.fields[8], "5D")
        self.assertEqual(s.fields[9], "1328")
        self.assertEqual(s.code_state, STATE_ACTIVE)
        self.assertTrue(s.toggle_enabled)
        self.assertEqual(s.fields[10], "1")
        self.assertEqual(s.fields[12], "10")

    def test_repair_safe_from_fifth_sixth(self):
        s = GrundigState()
        s.set_field(5, "1d")
        s.set_field(6, "5d")
        s.check(16)
        self.assertEqual(s.fields[1], "12")
        self.assertEqual(s.fields[2], "34")
        self.assertEqual(s.fields[3], "26")
        self.assertEqual(s.fields[4], "26")
        self.assertEqual(s.fields[9], "1328")
        self.assertEqual(s.code_state, STATE_ACTIVE)

    def test_swap(self):
        s = GrundigState()
        for idx, value in [(1, "12"), (2, "34"), (3, "26"), (4, "26"), (5, "1d"), (6, "5d")]:
            s.set_field(idx, value)
        s.check(8)
        s.swap()
        self.assertEqual(s.fields[1], "34")
        self.assertEqual(s.fields[2], "12")
        self.assertEqual(s.fields[3], "26")
        self.assertEqual(s.fields[4], "26")
        self.assertEqual(s.fields[5], "5D")
        self.assertEqual(s.fields[6], "1D")
        self.assertEqual(s.fields[7], "5D")
        self.assertEqual(s.fields[8], "1D")
        self.assertEqual(s.fields[9], "")
        self.assertEqual(s.fields[10], "")
        self.assertEqual(s.fields[12], "10")
        self.assertEqual(s.code_state, STATE_UNKNOWN)
        self.assertFalse(s.toggle_enabled)
        for i in range(1, 9):
            self.assertEqual(s.colors[i], "default")

    def test_toggle_active(self):
        s = GrundigState()
        s.set_field(1, "12")
        s.set_field(2, "34")
        s.check(16)
        self.assertTrue(s.toggle_enabled)
        s.toggle_active()
        self.assertEqual(s.fields[6], "A2")
        self.assertEqual(s.fields[8], "A2")
        self.assertEqual(s.code_state, STATE_INACTIVE)
        self.assertTrue(s.toggle_enabled)
        s.toggle_active()
        self.assertEqual(s.fields[6], "5D")
        self.assertEqual(s.fields[8], "5D")
        self.assertEqual(s.code_state, STATE_ACTIVE)

    def test_clear_form(self):
        s = GrundigState()
        s.set_field(1, "12")
        s.set_field(11, "1328")
        s.clear_form()
        for i in range(1, 10):
            self.assertEqual(s.fields[i], "")
        self.assertEqual(s.fields[10], "1")
        self.assertEqual(s.fields[12], "10")
        self.assertEqual(s.fields[11], "1328")
        self.assertEqual(s.code_state, STATE_UNKNOWN)

    def test_reset_results_keeps_inputs(self):
        s = GrundigState()
        s.set_field(1, "12")
        s.set_field(2, "34")
        s.check(16)
        s.reset_results()
        self.assertEqual(s.fields[1], "12")
        self.assertEqual(s.fields[2], "34")
        self.assertEqual(s.fields[9], "")
        self.assertEqual(s.fields[10], "")
        self.assertEqual(s.colors[1], "default")

    def test_calc_favourite_1792(self):
        s = GrundigState()
        s.set_field(11, "1792")
        self.assertTrue(s.calc_favourite())
        self.assertEqual(s.fields[1], "00")
        self.assertEqual(s.fields[2], "00")
        self.assertEqual(s.fields[3], "34")
        self.assertEqual(s.fields[4], "12")
        self.assertEqual(s.fields[5], "0F")
        self.assertEqual(s.fields[6], "69")
        self.assertEqual(s.fields[9], "1792")
        self.assertEqual(s.code_state, STATE_ACTIVE)

    def test_calc_favourite_1328_finds_1230(self):
        s = GrundigState()
        s.set_field(11, "1328")
        self.assertTrue(s.calc_favourite())
        self.assertEqual(s.fields[1], "12")
        self.assertEqual(s.fields[2], "30")
        self.assertEqual(s.fields[3], "26")
        self.assertEqual(s.fields[4], "22")
        self.assertEqual(s.fields[5], "1D")
        self.assertEqual(s.fields[6], "59")
        self.assertEqual(s.fields[9], "1328")

    def test_calc_favourite_impossible(self):
        s = GrundigState()
        s.set_field(11, "-001")
        self.assertFalse(s.calc_favourite())
        self.assertEqual(s.notice.key, "notice.favourite_impossible")
        self.assertEqual(s.fields[1], "FF")
        self.assertEqual(s.fields[2], "FF")

    def test_calc_favourite_range_mode0(self):
        s = GrundigState()
        s.set_field(11, "2000")
        self.assertFalse(s.calc_favourite())
        self.assertEqual(s.notice.key, "notice.favourite_out_of_range")
        self.assertEqual(s.notice.params["limit"], "1999")

    def test_calc_favourite_short(self):
        s = GrundigState()
        s.set_field(11, "123")
        self.assertFalse(s.calc_favourite())
        self.assertEqual(s.notice.key, "notice.favourite_short")

    def test_mode1_model_30(self):
        s = GrundigState()
        s.select_model(30)
        self.assertEqual(s.mode, 1)
        self.assertEqual(s.layout, "D")
        self.assertEqual(s.eeprom, "24C016 (24C01)")
        s.set_field(1, "12")
        s.set_field(2, "30")
        s.check(16)
        self.assertEqual(s.fields[3], "26")
        self.assertEqual(s.fields[4], "22")
        self.assertEqual(s.fields[5], "1D")
        self.assertEqual(s.fields[6], "59")
        self.assertEqual(s.fields[9], "2768")
        self.assertEqual(s.code_state, STATE_ACTIVE)
        self.assertEqual(s.colors[1], GREEN)
        self.assertEqual(s.colors[2], GREEN)

    def test_model_49_is_mode0(self):
        s = GrundigState()
        s.select_model(49)
        self.assertEqual(s.mode, 0)
        self.assertEqual(s.layout, "C")

    def test_hint_models(self):
        s = GrundigState()
        s.select_model(41)
        self.assertIsNotNone(s.hint_addresses)
        self.assertIn("B0h", s.hint_addresses)
        s.select_model(31)
        self.assertIsNone(s.hint_addresses)

    def test_check_partial_message(self):
        s = GrundigState()
        s.set_field(1, "12")
        s.set_field(2, "34")
        s.check(8)
        self.assertEqual(s.notice.key, "notice.check_incomplete")
        self.assertEqual(s.fields[3], "")
        self.assertEqual(s.fields[4], "")

    def test_repair_without_bytes_message(self):
        s = GrundigState()
        s.check(16)
        self.assertEqual(s.notice.key, "notice.repair_need_bytes")

    def test_updown_safe_flow_mode0(self):
        s = GrundigState()
        s.set_field(5, "1d")
        s.set_field(6, "5d")
        s.set_field(10, "2")
        s.updown_click()
        self.assertEqual(s.fields[12], "9")
        self.assertEqual(s.fields[1], "03")
        self.assertEqual(s.fields[2], "34")
        self.assertEqual(s.fields[3], "37")
        self.assertEqual(s.fields[4], "26")
        self.assertEqual(s.fields[9], "1072")
        self.assertEqual(s.colors[5], YELLOW)
        self.assertEqual(s.colors[7], YELLOW)
        self.assertEqual(s.fields[10], "2")
        self.assertEqual(s.fields[12], "9")

    def test_bad_fields_colors(self):
        s = GrundigState()
        s.set_field(1, "12")
        s.set_field(2, "34")
        s.set_field(3, "26")
        s.set_field(4, "00")
        s.set_field(5, "00")
        s.set_field(6, "00")
        s.check(8)
        self.assertEqual(s.colors[3], GREEN)
        self.assertEqual(s.colors[4], RED)
        self.assertEqual(s.colors[5], RED)
        self.assertEqual(s.colors[7], RED)
        self.assertEqual(s.colors[6], RED)
        self.assertEqual(s.colors[8], RED)
        self.assertEqual(s.code_state, STATE_UNKNOWN)

    def test_code_2047_edge_red(self):
        b1, b2 = 0x0F, 0x00
        s = GrundigState()
        s.set_field(1, "0F")
        s.set_field(2, "00")
        s.set_field(3, int_to_hex(b1 ^ 0x34, 2))
        s.set_field(4, int_to_hex(b2 ^ 0x12, 2))
        s.set_field(5, int_to_hex(b1 ^ 0x0F, 2))
        s.set_field(6, int_to_hex(b2 ^ 0x69, 2))
        s.check(8)
        self.assertEqual(s.fields[9], "2047")
        self.assertEqual(s.colors[1], RED)
        self.assertEqual(s.colors[2], RED)
        self.assertEqual(s.colors[5], GREEN)
        self.assertEqual(s.colors[7], GREEN)
        self.assertEqual(s.code_state, STATE_ACTIVE)
        self.assertTrue(s.toggle_enabled)

    def test_mirror_uppercase_on_user_change(self):
        s = GrundigState()
        s.fields[5] = "ab"
        s.adv5_change()
        self.assertEqual(s.fields[7], "AB")
        s.fields[6] = "cD"
        s.adv6_change()
        self.assertEqual(s.fields[8], "CD")

    def test_all_models_catalog(self):
        self.assertEqual(len(MODELS), 52)
        self.assertEqual(set(MODELS), set(range(1, 53)))
        for model_id, model in MODELS.items():
            self.assertIn(model.layout, LAYOUTS, msg=str(model_id))
            self.assertIn(model.mode, (0, 1), msg=str(model_id))
            self.assertTrue(model.eeprom, msg=str(model_id))
            self.assertTrue(model.name, msg=str(model_id))
            self.assertEqual(len(LAYOUTS[model.layout]), 8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
