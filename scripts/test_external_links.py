"""Offline tests for whether monitored service links reach the intended destination."""
import unittest
from unittest.mock import patch

from scripts.audit_external_links import official_destination_warning, review


class OfficialRedirectTests(unittest.TestCase):
    SERVICE = "https://bellsystem35.com/خدمة-صرف-صحي/"

    def test_direct_official_service_is_available(self):
        with patch("scripts.audit_external_links.request_status", return_value=(200, self.SERVICE)):
            self.assertEqual(review(self.SERVICE), ("متاح", "HTTP 200"))

    def test_service_redirect_to_homepage_is_flagged(self):
        with patch("scripts.audit_external_links.request_status",
                   return_value=(200, "https://bellsystem35.com/")):
            status, detail = review(self.SERVICE)
        self.assertEqual(status, "يحتاج مراجعة")
        self.assertIn("الصفحة الرئيسية", detail)

    def test_service_redirect_to_external_domain_is_flagged(self):
        with patch("scripts.audit_external_links.request_status",
                   return_value=(200, "https://example.org/offer")):
            status, detail = review(self.SERVICE)
        self.assertEqual(status, "يحتاج مراجعة")
        self.assertIn("نطاق آخر", detail)

    def test_valid_official_service_slug_redirect_is_visible_not_broken(self):
        canonical = "https://bellsystem35.com/خدمات-الصرف-الصحي-الشارقة/"
        with patch("scripts.audit_external_links.request_status",
                   return_value=(200, canonical)):
            status, detail = review(self.SERVICE)
        self.assertEqual(status, "متاح عبر تحويل")
        self.assertIn(canonical, detail)

    def test_canonical_trailing_slash_is_not_misclassified(self):
        with patch("scripts.audit_external_links.request_status",
                   return_value=(200, self.SERVICE.rstrip("/"))):
            self.assertEqual(review(self.SERVICE), ("متاح", "HTTP 200"))

    def test_external_map_site_not_treated_as_official(self):
        self.assertIsNone(official_destination_warning(
            "https://2gis.ae/sharjah/firm/123", "https://2gis.ae/ar/sharjah/firm/123"))

    def test_404_head_followed_by_homepage_get_is_flagged(self):
        with patch("scripts.audit_external_links.request_status",
                   side_effect=[(404, self.SERVICE), (200, "https://bellsystem35.com/")]) as mock:
            status, detail = review(self.SERVICE)
        self.assertEqual(mock.call_count, 2)
        self.assertEqual(status, "يحتاج مراجعة")
        self.assertIn("الصفحة الرئيسية", detail)

    def test_rate_limit_remains_inconclusive(self):
        with patch("scripts.audit_external_links.request_status",
                   return_value=(429, self.SERVICE)):
            status, detail = review(self.SERVICE)
        self.assertEqual(status, "مقيّد أو مؤقت")
        self.assertEqual(detail, "HTTP 429")

    def test_unresolved_3xx_is_not_reported_as_available(self):
        with patch("scripts.audit_external_links.request_status",
                   return_value=(302, self.SERVICE)):
            status, detail = review(self.SERVICE)
        self.assertEqual(status, "يحتاج مراجعة")
        self.assertIn("302", detail)


if __name__ == "__main__":
    unittest.main()
