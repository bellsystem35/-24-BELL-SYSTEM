"""Offline checks for the narrow Blogger legacy-page audit."""
import unittest
from scripts.check_blogger_legacy_pages import inspect
from scripts.audit_blogger import BLOG


class LegacyAuditTests(unittest.TestCase):
    def test_stale_phone_and_old_whatsapp_action(self):
        def sample(url):
            return (200, '<html><head><title>Old guide</title><link rel="canonical" href="' + url +
                    '"></head><body><p>052 891 3062</p><a href="https://wa.me/971528913062">WhatsApp</a></body></html>',
                    url, '')
        row = inspect("Old", BLOG + "/2026/05/bell-system.html", sample)
        self.assertEqual(row["http"], 200)
        self.assertEqual(row["old_visible"], 1)
        self.assertEqual(row["old_actions"], 1)
        self.assertIn("رقم قديم", row["classification"])

    def test_missing_article_requires_review(self):
        row = inspect("Old", BLOG + "/2026/05/bell-system_0692234832.html",
                      lambda u: (404, "", u, ""))
        self.assertIn("غير موجود", row["classification"])

    def test_rate_limit_not_404(self):
        row = inspect("Old", BLOG + "/2026/05/bell-system.html",
                      lambda u: (429, "", u, ""))
        self.assertIn("تقييد", row["classification"])
        self.assertNotIn("غير موجود", row["classification"])


if __name__ == "__main__":
    unittest.main()
