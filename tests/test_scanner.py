import tempfile
import unittest
from pathlib import Path

from accesscheck.scanner import scan_html
from accesscheck.cli import main


class ScannerTests(unittest.TestCase):
    def scan(self, html: str):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "page.html"
            path.write_text(html, encoding="utf-8")
            return scan_html(path)

    def test_reports_missing_image_name_and_duplicate_id(self):
        findings = self.scan('<html lang="en"><img src="a.png"><div id="x"></div><p id="x"></p></html>')
        self.assertEqual({"A11Y001", "A11Y006"}, {item.rule for item in findings})

    def test_label_after_control_is_recognized(self):
        findings = self.scan('<html lang="en"><input id="email"><label for="email">Email</label></html>')
        self.assertNotIn("A11Y002", {item.rule for item in findings})

    def test_wrapped_control_and_aria_name_are_recognized(self):
        findings = self.scan('<html lang="en"><label>Name<input></label><button aria-label="Save"></button></html>')
        self.assertEqual([], findings)

    def test_cli_severity_threshold(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "page.html"
            path.write_text('<html lang="en"><img src="x.png"></html>', encoding="utf-8")
            self.assertEqual(1, main([str(path), "--fail-on", "error"]))

    def test_reports_unnamed_controls_links_and_heading_jump(self):
        findings = self.scan('<html><h1>Title</h1><h3>Sub</h3><input><a href="/x"></a></html>')
        self.assertTrue({"A11Y002", "A11Y003", "A11Y004", "A11Y005"}.issubset({item.rule for item in findings}))


if __name__ == "__main__":
    unittest.main()
