"""Offline tests for live WordPress contact audit; no network calls."""
import unittest
from scripts.audit_official_contacts import Contacts, PAGES, DUBAI_PATHS, assess_contacts, contact_destination_numbers, numbers


class ContactAuditTests(unittest.TestCase):
    def test_selected_pages_include_termite_landing_and_inspection(self):
        paths = [path for _, path in PAGES]
        self.assertEqual(len(paths), 38)
        self.assertEqual(len(paths), len(set(paths)))
        # These priority Sharjah URLs must be inspected before Dubai samples:
        # one is linked from the public GitHub drain-cleaning guide and has
        # a stale Google snippet containing the previous number.
        self.assertEqual(paths[2:4], [
            "/تنظيف-بالوعات-المجاري-في-مناطق-الشارقة/",
            "/2026/04/12/تنظيف-البالوعات-في-مناطق-الشارقة/",
        ])
        self.assertIn("/مكافحة-النمل-الأبيض-في-الشارقة/", paths)
        # Dubai pages are reviewed separately; do not presume a company-specific phone is wrong.
        self.assertIn("/al-nahrayn/", paths)
        self.assertIn("/2026/11/06/فتح-انسداد-بالوعات-الحمامات-في-دبي/", paths)
        self.assertIn("/2026/11/06/معالجة-بطء-تصريف-البالوعات-في-دبي/", paths)
        self.assertIn("/2026/11/06/تنظيف-خطوط-الصرف-المتصلة-بالبالوعات-ف-2/", paths)
        self.assertIn("/2026/11/06/تسليك-مجاري-المطابخ-في-دبي-فتح-انسداد/", paths)
        self.assertIn("/2026/11/06/تسليك-مجاري-الحمامات-في-دبي/", paths)
        self.assertIn("/2026/11/06/تشخيص-بطء-تصريف-المجاري-في-دبي-شركة-ال/", paths)
        self.assertIn("/2026/11/06/8544/", paths)
        self.assertIn("/2026/11/06/8552/", paths)
        self.assertIn("/فحص-النمل-الأبيض-في-الشارقة-علامات-الإ/", paths)
        self.assertIn("/مكافحة-الحشرات-في-الشارقة-النمل-الأبي/", paths)
        self.assertIn("/علاج-الرمة-في-الشارقة/", paths)
        for path in (
            "/تنظيف-بالوعات-المجاري-في-مناطق-الشارقة/",
            "/2026/04/12/تنظيف-البالوعات-في-مناطق-الشارقة/",
            "/2026/11/06/تنظيف-بالوعات-المنازل-والفلل-في-الشار/",
            "/2026/11/06/تنظيف-بالوعات-الأحواش-الخارجية-في-الش/",
        ):
            self.assertIn(path, paths)
        self.assertIn("/خدمات-مكافحة-النمل-الأبيض-في-الشارقة/", paths)
        self.assertIn("/مكافحة-النمل-الأبيض-في-الرحمانية-الشا/", paths)
        self.assertIn("/مكافحة-النمل-الأبيض-في-النوف-الشارقة-ف/", paths)
        self.assertIn("/product/مكافحة-النمل-الأبيض-في-الشارقة-bell-system/", paths)
        for path in (
                     "/ابدأ-من-المشكلة-bell-system-لخدمات-الصرف-الصحي-و/",
                     "/تسليك-مجاري-الخان-الشارقة/",
                     "/مكافحة-الصراصير-للمكاتب-والمحلات-في-ا/",
                     "/خريطة-صفحات-مكافحة-الصراصير-في-الشارق/",
                     "/خدماتنا-bell-system-مكافحة-الآفات-والصرف-الص/",
                     "/مكافحة-صراصير-المطابخ-في-الشارقة-رش-صر/",
                     "/صيانة-مجاري-الصرف-الصحي/",
                     "/product/باقة-تسليك-المجاري-في-الشارقة-bell-system/",
                     "/طوارئ-الصرف-الصحي-في-المجاز-الشارقة-24-س/",
                     "/product/صيانة-مجارى-الصرف-الصحي-في-الشارقة/"):
            self.assertIn(path, paths)

    def test_dubai_phone_requires_brand_verification_not_auto_replacement(self):
        dubai = "/al-nahrayn/"
        self.assertIn(dubai, DUBAI_PATHS)
        self.assertEqual(len(DUBAI_PATHS), 9)
        old = {"old_text": 1, "old_contact_actions": 0, "old_schema": 0,
               "new_text": 0, "new_contact_actions": 0, "new_schema": 0}
        self.assertIn("لا تستبدله تلقائيًا", assess_contacts(old, dubai))
        self.assertIn("يحتاج تصحيحًا", assess_contacts(old, "/خدمة-صرف-صحي/"))
        new = dict(old, old_text=0, new_text=1)
        self.assertIn("تحقق", assess_contacts(new, dubai))
        self.assertIn("الرقم المعتمد", assess_contacts(new, "/خدمة-صرف-صحي/"))
        empty = dict(old, old_text=0)
        self.assertIn("جهة", assess_contacts(empty, dubai))

    def test_emirati_number_formats(self):
        value = "052 891 3062 +971 52 891 3062 055-955-0350 971559550350"
        self.assertEqual(list(numbers(value)), [
            "0528913062", "0528913062", "0559550350", "0559550350",
        ])

    def test_contact_actions_ignore_whatsapp_message_text(self):
        self.assertEqual(
            contact_destination_numbers(
                "https://wa.me/971559550350?text=old%20052%20891%203062"),
            ["0559550350"],
        )
        self.assertEqual(contact_destination_numbers("tel:+971528913062"),
                         ["0528913062"])
        self.assertEqual(
            contact_destination_numbers(
                "https://api.whatsapp.com/send?phone=971559550350&text=0528913062"),
            ["0559550350"],
        )

    def test_visible_text_and_actions_are_separate(self):
        parser = Contacts()
        parser.feed("""
          <header><p>الهاتف: 052 891 3062</p>
          <a href="tel:+971559550350">Call</a>
          <a href="https://wa.me/971528913062">WhatsApp</a></header>
          <script>var legacy = '0528913062';</script>
          <p>055 955 0350</p>
        """)
        counts = parser.counts()
        self.assertEqual(counts["old_text"], 1)
        self.assertEqual(counts["new_text"], 1)
        self.assertEqual(counts["old_contact_actions"], 1)
        self.assertEqual(counts["new_contact_actions"], 1)


    def test_jsonld_contact_telephone_only(self):
        parser = Contacts()
        parser.feed("""
          <p>اتصل على 055 955 0350</p>
          <script type="application/ld+json">
            {"@type": "LocalBusiness",
             "telephone": "+971 52 891 3062",
             "contactPoint": [{"@type":"ContactPoint","telephone":"+971559550350"}],
             "description": "رقم سابق 0528913062 في وصف حر"}
          </script>
          <script>var previous = "0528913062";</script>
        """)
        c = parser.counts()
        self.assertEqual(c["old_text"], 0)
        self.assertEqual(c["new_text"], 1)
        self.assertEqual(c["old_schema"], 1)
        self.assertEqual(c["new_schema"], 1)

    def test_invalid_jsonld_is_ignored(self):
        parser = Contacts()
        parser.feed('<script type="application/ld+json">not-json</script>'
                    '<p>055 955 0350</p>')
        self.assertEqual(parser.counts()["new_text"], 1)
        self.assertEqual(parser.counts()["old_schema"], 0)

if __name__ == "__main__":
    unittest.main()
