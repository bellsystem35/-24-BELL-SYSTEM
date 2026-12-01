"""Offline tests for the published GitHub Pages contact monitor."""
import unittest
from scripts.verify_live_directory import verify

class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.html = ('<a href="tel:+971559550350">اتصال الشارقة</a>' * 4
            + '<a href="https://bellsystem35.com/al-nahrayn/">شركة النهرين في دبي</a>' * 3)
        self.script = "if (citySelect.value === 'dubai') whatsapp.href = 'https://bellsystem35.com/al-nahrayn/';"

    def test_expected_page(self):
        self.assertEqual(verify(self.html, self.script), [])

    def test_wrong_city_number(self):
        self.assertTrue(verify(self.html + '<a href="https://wa.me/971559550350">واتساب دبي</a>', self.script))

    def test_generic_phone_labels(self):
        self.assertTrue(verify(self.html.replace("اتصال الشارقة", "اتصال"), self.script))

    def test_missing_script_guard(self):
        self.assertTrue(verify(self.html, ""))

if __name__ == "__main__":
    unittest.main()
