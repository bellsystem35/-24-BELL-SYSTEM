"""Offline tests for the published GitHub Pages contact monitor."""
import unittest
from scripts.verify_live_directory import verify, verify_sitemap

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

class SitemapTests(unittest.TestCase):
    def make_xml(self, urls):
        locs = "".join(f"<url><loc>{url}</loc></url>" for url in urls)
        return '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + locs + '</urlset>'

    def test_matching_live_sitemap(self):
        xml = self.make_xml(["https://bellsystem35.github.io/-24-BELL-SYSTEM/"])
        self.assertEqual(verify_sitemap(xml, xml), [])

    def test_missing_live_page_detected(self):
        expected = self.make_xml(["https://bellsystem35.github.io/-24-BELL-SYSTEM/",
                                  "https://bellsystem35.github.io/-24-BELL-SYSTEM/services/"])
        live = self.make_xml(["https://bellsystem35.github.io/-24-BELL-SYSTEM/"])
        self.assertTrue(verify_sitemap(live, expected))

    def test_duplicate_or_external_url_detected(self):
        url = "https://bellsystem35.github.io/-24-BELL-SYSTEM/"
        self.assertTrue(verify_sitemap(self.make_xml([url, url]), self.make_xml([url])))
        self.assertTrue(verify_sitemap(self.make_xml(["https://example.org/"]), self.make_xml([url])))

    def test_invalid_xml_is_not_a_pass(self):
        self.assertTrue(verify_sitemap("<notxml", "<notxml"))


if __name__ == "__main__":
    unittest.main()
