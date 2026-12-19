import unittest

from generators.grundig.dump import DumpImage
from generators.grundig.engine import GREEN, RED, STATE_ACTIVE, YELLOW
from generators.grundig.explanations import calculate_steps
from generators.grundig.service import GrundigService


class ServiceTests(unittest.TestCase):
    def test_analysis_after_repair(self):
        service = GrundigService()
        service.set_field(1, "12")
        service.set_field(2, "34")
        service.repair_dump()
        analysis = service.analysis()
        self.assertEqual(analysis.code_text, "1328")
        self.assertEqual(analysis.code_state, STATE_ACTIVE)
        self.assertTrue(analysis.toggle_enabled)
        self.assertTrue(analysis.has_results)
        self.assertEqual(analysis.steps["code"], 1328)
        self.assertEqual(analysis.notes[3].key, "why.control_ok")
        self.assertEqual(analysis.notes[6].key, "why.state_active")
        self.assertEqual(analysis.notes[5].key, "why.safe_ok")

    def test_analysis_warning_and_errors(self):
        service = GrundigService()
        for index, value in [(1, "12"), (2, "34"), (3, "26"), (4, "00"), (5, "0c"), (6, "5d")]:
            service.set_field(index, value)
        service.check_dump()
        analysis = service.analysis()
        self.assertEqual(analysis.notes[4].key, "why.control_bad")
        self.assertEqual(analysis.notes[4].level, "bad")
        self.assertEqual(analysis.notes[5].level, "warn")

    def test_analysis_safe_warn_and_bad(self):
        service = GrundigService()
        for index, value in [(5, "1d"), (6, "5d")]:
            service.set_field(index, value)
        service.state.set_field(10, "2")
        service.repair_dump()
        analysis = service.analysis()
        self.assertEqual(analysis.notes[5].key, "why.safe_warn")
        self.assertEqual(analysis.notes[5].level, "warn")
        self.assertEqual(analysis.notes[5].params["safe"], "2")

        service = GrundigService()
        for index, value in [(1, "12"), (2, "34"), (3, "26"), (4, "26"), (5, "00"), (6, "5d")]:
            service.set_field(index, value)
        service.check_dump()
        analysis = service.analysis()
        self.assertEqual(analysis.notes[5].key, "why.safe_bad")
        self.assertEqual(analysis.notes[5].level, "bad")

    def test_analysis_code_out_of_range(self):
        service = GrundigService()
        for index, value in [(1, "0F"), (2, "00"), (3, "3B"), (4, "12"), (5, "00"), (6, "69")]:
            service.set_field(index, value)
        service.check_dump()
        analysis = service.analysis()
        self.assertEqual(analysis.code_text, "2047")
        self.assertEqual(analysis.notes[1].key, "why.code_bad_range")
        self.assertEqual(analysis.notes[1].level, "bad")

    def test_steps_match_engine_for_various_inputs(self):
        from generators.grundig.engine import compute_code

        for mode in (0, 1):
            for e1, e2 in [(0x00, 0x00), (0x12, 0x34), (0x12, 0x30), (0xAB, 0xC4), (0xFF, 0xFF)]:
                steps = calculate_steps(e1, e2, mode)
                self.assertEqual(steps["code"], compute_code(f"{e1:02X}", f"{e2:02X}", mode))
        self.assertEqual(calculate_steps(0x12, 0x34, 0)["code"], 1328)
        self.assertEqual(calculate_steps(0x12, 0x30, 1)["code"], 2768)
        self.assertEqual(calculate_steps(0xAB, 0xC4, 1)["code"], 5341)

    def test_extract_from_dump_and_patch(self):
        service = GrundigService()
        service.select_model(27)  # layout A
        data = {}
        for address, value in [
            (0x00, 0x12),
            (0x01, 0x34),
            (0x02, 0x26),
            (0x03, 0x26),
            (0x1FC, 0x1D),
            (0x1FD, 0x5D),
            (0x1FE, 0x1D),
            (0x1FF, 0x5D),
        ]:
            data[address] = value
        dump = DumpImage(source_name="dump.bin", kind="bin", data=data)
        result = service.extract_from_dump(dump)
        self.assertEqual(result.applied, list(range(1, 9)))
        self.assertEqual(result.missing, [])
        self.assertEqual(service.state.fields[7], "1D")
        self.assertEqual(service.state.fields[8], "5D")
        values, invalid = service.patch_values()
        self.assertEqual(invalid, [])
        self.assertEqual(values[0x1FC], 0x1D)
        self.assertEqual(values[0x1FF], 0x5D)

        # A partial dump reports missing addresses and leaves fields empty
        partial = DumpImage(source_name="p.bin", kind="bin", data={0: 0x12, 1: 0x34})
        result = service.extract_from_dump(partial)
        self.assertEqual(result.applied, [1, 2])
        self.assertEqual(result.missing, ["02h", "03h", "1FCh", "1FDh", "1FEh", "1FFh"])
        self.assertEqual(service.state.fields[3], "")
        self.assertEqual(service.analysis().has_results, False)
        values, invalid = service.patch_values()
        self.assertEqual(len(invalid), 6)

    def test_extract_uses_model_layout(self):
        service = GrundigService()
        service.select_model(30)  # layout D
        data = {addr: 0x10 + addr for addr in [0, 1, 2, 3, 0x0C, 0x0D, 0x0E, 0x0F]}
        dump = DumpImage(source_name="d.bin", kind="bin", data=data)
        result = service.extract_from_dump(dump)
        self.assertEqual(result.missing, [])
        self.assertEqual(service.state.fields[5], "1C")
        self.assertEqual(service.state.fields[6], "1D")
        values, invalid = service.patch_values()
        self.assertEqual(invalid, [])
        self.assertEqual(values[0x0F], 0x1F)

    def test_step_safe_and_favourite(self):
        service = GrundigService()
        service.set_field(5, "1d")
        service.set_field(6, "5d")
        self.assertTrue(service.step_safe(2))
        self.assertEqual(service.state.fields[10], "2")
        self.assertEqual(service.state.fields[9], "1072")
        self.assertFalse(service.step_safe(0))
        self.assertFalse(service.step_safe(10))
        self.assertTrue(service.calc_favourite("1328"))
        self.assertEqual(service.state.fields[1], "12")
        self.assertEqual(service.state.fields[2], "30")
        self.assertEqual(service.state.fields[9], "1328")
        self.assertTrue(service.calc_favourite("1792"))
        self.assertEqual(service.state.fields[1], "00")


if __name__ == "__main__":
    unittest.main(verbosity=2)
