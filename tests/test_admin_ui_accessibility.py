"""Static contract checks for the console. No server or database is required."""
from html.parser import HTMLParser
from pathlib import Path
import unittest


class Console(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = {}
        self.labels = set()
        self.exports = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if "id" in attr:
            self.elements[attr["id"]] = attr
        if tag == "label" and "for" in attr:
            self.labels.add(attr["for"])
        if "btn-export-action" in attr.get("class", "").split():
            self.exports.append(attr)


class AdminAccessibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.console = Console()
        path = Path(__file__).resolve().parents[1] / "app/templates/admin_panel.html"
        cls.console.feed(path.read_text(encoding="utf-8"))

    def test_sign_in_dialog_and_feedback(self):
        elements = self.console.elements
        dialog = elements["adminLoginModal"]
        self.assertEqual(dialog["role"], "dialog")
        self.assertEqual(dialog["aria-modal"], "true")
        self.assertIn(dialog["aria-labelledby"], elements)
        self.assertEqual(elements["adminLoginAlert"]["role"], "alert")
        for field in ("adminUsername", "adminPassword"):
            self.assertIn(field, self.console.labels)

    def test_mobile_export_buttons_have_names_when_captions_are_hidden(self):
        self.assertTrue(self.console.exports)
        for item in self.console.exports:
            with self.subTest(action=item.get("onclick")):
                self.assertTrue(item.get("aria-label") or item.get("title"))

    def test_report_filters_have_accessible_names(self):
        for field in ("accountabilityDateFrom", "accountabilityDateTo",
                      "accFilterDept", "accFilterClass", "accFilterSubject",
                      "accFilterScheduledFaculty", "accFilterMarkedFaculty",
                      "accFilterStatus", "sessionDateFilter", "attendanceDateFilter"):
            with self.subTest(field=field):
                self.assertTrue(self.console.elements[field].get("aria-label")
                                or field in self.console.labels)

    def test_wcag_contrast_tokens_in_admin_css(self):
        css = (Path(__file__).resolve().parents[1] / "app/static/css/admin_style.css").read_text(encoding="utf-8")
        self.assertIn("--text-dim: #94a3b8;", css)
        self.assertIn("--text-dim: #475569;", css)
        self.assertIn("body.light-theme .slot-code { color: #4338ca; }", css)
        self.assertIn("body.light-theme .slot-faculty { color: #065f46; }", css)
        self.assertIn("background-color: #2563eb;", css)


if __name__ == "__main__":
    unittest.main()