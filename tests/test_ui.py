import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from app.i18n import I18n  # noqa: E402
from app.main_window import MainWindow  # noqa: E402
from app.theme import ThemeManager  # noqa: E402


class MainWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.i18n = I18n("es")
        self.theme = ThemeManager("dark")
        self.app.setStyleSheet(self.theme.qss())
        self.window = MainWindow(self.i18n, self.theme, None)
        self.window.show()
        self.app.processEvents()
        self.page = self.window._pages[0]

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def _write_dump(self, folder: str, data: bytes, name: str = "dump.bin") -> str:
        path = Path(folder) / name
        path.write_bytes(data)
        return str(path)

    def _good_dump(self) -> bytes:
        data = bytearray(0x200)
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
        return bytes(data)

    def test_default_theme_is_light_and_nav_block_contains_subtitle(self):
        theme = ThemeManager()
        self.assertEqual(theme.mode, "light")
        nav = self.window._nav_items[0]
        self.assertEqual(nav.title_label.text(), "Grundig")
        self.assertEqual(nav.subtitle_label.text(), "Códigos de radio")
        self.assertTrue(nav.isChecked())

    def test_initial_render(self):
        page = self.page
        self.assertEqual(page.check_btn.text(), "Comprobar")
        self.assertEqual(page.repair_btn.text(), "Reparar dump")
        self.assertEqual(page.clear_btn.text(), "Limpiar campos")
        self.assertEqual(page.calc_btn.text(), "Calcular bytes")
        self.assertEqual(page.fav_label.text(), "Código objetivo")
        self.assertEqual(page.model_name_label.text(), "SOUND 3000 MERCEDES")
        self.assertEqual(page.badge_range.text(), "0000-1999")
        self.assertEqual(page.byte_fields[1].address_label.text(), "00h")
        self.assertEqual(page.byte_fields[5].address_label.text(), "1FCh")
        self.assertTrue(page.analysis_placeholder.isVisible())
        self.assertFalse(page.banner.isVisible())

    def test_load_dump_fills_fields_and_checks(self):
        page = self.page
        with tempfile.TemporaryDirectory() as folder:
            path = self._write_dump(folder, self._good_dump())
            self.assertTrue(page.load_dump(path))
        self.assertEqual(page.code_value.text(), "1328")
        self.assertEqual(page.safe_value.text(), "1")
        self.assertEqual(page.or_value.text(), "10")
        self.assertEqual(page.state_badge.text(), "Activo")
        self.assertTrue(page.active_btn.isEnabled())
        self.assertEqual(page.byte_fields[1].value(), "12")
        self.assertEqual(page.byte_fields[7].value(), "1D")
        self.assertTrue(page.banner.isVisible())
        self.assertEqual(page.dump_status_label.text(), "dump.bin · 512 bytes")
        self.assertIn("1328", page.steps_label.text())
        self.assertFalse(page.analysis_placeholder.isVisible())

    def test_edit_and_operations(self):
        page = self.page
        page._on_byte_edited(1, "12")
        page._on_byte_edited(2, "34")
        page.check_btn.click()
        self.assertTrue(page.banner.isVisible())
        self.assertIn("Rellena todos los bytes", page.banner.label.text())

        page.repair_btn.click()
        self.assertEqual(page.code_value.text(), "1328")
        self.assertEqual(page.state_badge.text(), "Activo")

        page.safe_plus_btn.click()
        self.assertEqual(page.safe_value.text(), "2")
        self.assertEqual(page.or_value.text(), "9")
        self.assertEqual(page.code_value.text(), "1072")
        page.safe_minus_btn.click()
        self.assertEqual(page.code_value.text(), "1328")

        page.active_btn.click()
        self.assertEqual(page.state_badge.text(), "Inactivo")
        self.assertEqual(page.byte_fields[6].value(), "A2")
        self.assertEqual(page.byte_fields[8].value(), "A2")

        page.swap_btn.click()
        self.assertEqual(page.code_value.text(), "----")
        self.assertEqual(page.byte_fields[1].value(), "34")

        page.clear_btn.click()
        self.assertEqual(page.byte_fields[1].value(), "")
        self.assertEqual(page.fav_edit.text(), "0000")

    def test_favourite_flow_and_notice(self):
        page = self.page
        page.fav_edit.setText("1792")
        page.service.set_favourite("1792")
        page.calc_btn.click()
        self.assertEqual(page.code_value.text(), "1792")
        self.assertEqual(page.byte_fields[1].value(), "00")

        page.fav_edit.setText("2000")
        page.service.set_favourite("2000")
        page.calc_btn.click()
        self.assertIn("0000 y 1999", page.banner.label.text())

        page.fav_edit.setText("123")
        page.service.set_favourite("123")
        page.calc_btn.click()
        self.assertIn("4 cifras", page.banner.label.text())

    def test_model_filter_and_selection(self):
        page = self.page
        page.search_edit.setText("CAR 200")
        self.app.processEvents()
        found = None
        for i in range(page.model_list.count()):
            item = page.model_list.item(i)
            if item.data(0x0100) == 30:
                found = item
        self.assertIsNotNone(found)
        page.model_list.setCurrentItem(found)
        self.app.processEvents()
        self.assertEqual(page.model_name_label.text(), "CAR 200 (D)")
        self.assertEqual(page.badge_range.text(), "0000-9999")
        self.assertEqual(page.byte_fields[1].address_label.text(), "00h")
        self.assertEqual(page.byte_fields[5].address_label.text(), "0Ch")

        page.filter_buttons[2].click()
        self.app.processEvents()
        page.search_edit.setText("")
        # 0000-9999 filter: model 27 (mode 0) is not present
        ids = [
            page.model_list.item(i).data(0x0100)
            for i in range(page.model_list.count())
            if page.model_list.item(i).data(0x0100) is not None
        ]
        self.assertNotIn(27, ids)
        self.assertIn(30, ids)
        self.assertTrue(all(v >= 30 for v in ids))

    def test_byte_swap_only_for_93c46_models(self):
        page = self.page
        self.assertFalse(page.swap_btn.isVisible())
        page.search_edit.setText("SC 303B")
        self.app.processEvents()
        found = None
        for i in range(page.model_list.count()):
            item = page.model_list.item(i)
            if item.data(0x0100) == 2:
                found = item
        self.assertIsNotNone(found)
        page.model_list.setCurrentItem(found)
        self.app.processEvents()
        self.assertTrue(page.swap_btn.isVisible())
        self.assertEqual(page.swap_btn.text(), "Invertir bytes")
        self.assertIn("16 bits", page.swap_btn.toolTip())
        self.assertIn("93C46", page.swap_btn.toolTip())
        # Leaving the 93C46 model hides the action again
        page.search_edit.setText("SOUND 3000")
        self.app.processEvents()
        for i in range(page.model_list.count()):
            item = page.model_list.item(i)
            if item.data(0x0100) == 27:
                page.model_list.setCurrentItem(item)
        self.app.processEvents()
        self.assertFalse(page.swap_btn.isVisible())

    def test_language_and_theme_switch(self):
        window = self.window
        page = self.page
        window._change_language("en")
        self.app.processEvents()
        self.assertEqual(page.title_label.text(), "Grundig")
        self.assertEqual(page.check_btn.text(), "Check")
        self.assertEqual(page.calc_btn.text(), "Calculate bytes")
        self.assertEqual(page.fav_label.text(), "Target code")
        self.assertEqual(page.state_badge.text(), "Not checked")
        self.assertIn("How to use the generator", page.guide_view.toPlainText())
        self.assertEqual(window.theme_btn.text(), "☀  Light theme")

        window._toggle_theme()
        self.app.processEvents()
        self.assertEqual(window.theme.mode, "light")
        self.assertEqual(window.theme_btn.text(), "☾  Dark theme")

        page.tab_guide_btn.click()
        self.app.processEvents()
        self.assertEqual(window.content_stack.currentWidget(), page)
        self.assertEqual(page.stack.currentIndex(), 1)

    def test_export_dump(self):
        page = self.page
        with tempfile.TemporaryDirectory() as folder:
            src = self._write_dump(folder, self._good_dump())
            self.assertTrue(page.load_dump(src))
            out_bin = str(Path(folder) / "out.bin")
            self.assertTrue(page.export_dump(out_bin, "bin"))
            self.assertEqual(Path(out_bin).read_bytes()[0x1FC], 0x1D)
            out_txt = str(Path(folder) / "out.txt")
            self.assertTrue(page.export_dump(out_txt, "hexdump"))
            content = Path(out_txt).read_text(encoding="utf-8")
            self.assertIn("00000000  12 34 26 26", content)
            self.assertIn("000001F0", content)

            bad = Path(folder) / "bad.txt"
            bad.write_text("not a dump", encoding="utf-8")
            self.assertFalse(page.load_dump(str(bad)))
            self.assertTrue(page.banner.isVisible())


if __name__ == "__main__":
    unittest.main(verbosity=2)
