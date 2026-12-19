import string
import unittest

from app.i18n import AVAILABLE_LOCALES, I18n
from app.theme import ThemeManager
from generators.grundig.guide import build_guide_html


def placeholders(text: str):
    fields = set()
    for _literal, field_name, _format_spec, _conversion in string.Formatter().parse(text):
        if field_name:
            fields.add(field_name.split(".")[0].split("[")[0])
    return fields


class I18nTests(unittest.TestCase):
    def test_catalogs_have_same_keys(self):
        i18n = I18n("es")
        es = i18n.catalog("es")
        en = i18n.catalog("en")
        self.assertEqual(set(es), set(en))

    def test_catalogs_have_same_placeholders(self):
        i18n = I18n("es")
        es = i18n.catalog("es")
        en = i18n.catalog("en")
        for key in es:
            self.assertEqual(
                placeholders(es[key]),
                placeholders(en[key]),
                msg=f"placeholder mismatch in {key}",
            )

    def test_translation_and_formatting(self):
        i18n = I18n("es")
        self.assertEqual(i18n.t("state.active"), "Activo")
        steps = {"e1": 0x12, "e2": 0x34, "a": 1, "b": 2, "c": 3, "d": 4, "code": 1328}
        self.assertIn("12", i18n.t("steps.digits", **steps))
        self.assertIn("1328", i18n.t("steps.code", **steps))
        i18n.set_locale("en")
        self.assertEqual(i18n.t("state.active"), "Active")

    def test_tr_falls_back_for_missing_key(self):
        i18n = I18n("es")
        self.assertEqual(i18n.t("missing.key"), "missing.key")

    def test_guide_html_builds_in_both_languages(self):
        theme = ThemeManager("dark")
        for locale in AVAILABLE_LOCALES:
            i18n = I18n(locale)
            markup = build_guide_html(i18n, theme)
            self.assertIn("SOUND 3000 MERCEDES", markup)
            self.assertIn("WKC 3860", markup)
            self.assertIn("1328", markup)
            self.assertIn("2768", markup)
            self.assertIn("5341", markup)
            self.assertEqual(markup.count("<tr"), markup.count("</tr>"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
