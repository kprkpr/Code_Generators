import json
import unittest
from pathlib import Path

from generators.grundig.engine import GrundigState

VECTORS = json.loads(
    (Path(__file__).resolve().parent / "golden_vectors.json").read_text(encoding="utf-8")
)["cases"]


class GoldenVectorTests(unittest.TestCase):
    def test_reference_cases(self):
        for case in VECTORS:
            with self.subTest(case=case["name"]):
                state = GrundigState()
                state.select_model(case["model"])
                for key, value in case["setup"].items():
                    state.set_field(int(key), value)

                action = case["action"]
                if action == "check":
                    state.check(8)
                elif action == "repair":
                    state.check(16)
                elif action == "swap":
                    state.swap()
                elif action == "toggle":
                    state.toggle_active()
                elif action == "updown":
                    state.updown_click()
                elif action == "calc":
                    state.calc_favourite()
                elif action == "clear":
                    state.clear_form()
                else:
                    self.fail(f"Unknown action {action}")

                expected = case["expected"]
                for field, value in expected["fields"].items():
                    self.assertEqual(state.fields[int(field)], value, msg=f"field {field}")
                for color_field, color in expected["colors"].items():
                    self.assertEqual(state.colors[int(color_field)], color, msg=f"color {color_field}")
                self.assertEqual(state.code_state, expected["state"])
                self.assertEqual(state.toggle_enabled, expected["toggle"])
                if "notice" in expected:
                    self.assertIsNotNone(state.notice)
                    self.assertEqual(state.notice.key, expected["notice"])
                else:
                    self.assertIsNone(state.notice)


if __name__ == "__main__":
    unittest.main(verbosity=2)
