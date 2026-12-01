"""Offline tests for identifying contextual Blogger-to-website links."""
import unittest
from scripts.audit_blogger import PostBodyLinks, ContactSignals, mobile_numbers


class PostBodyLinkTests(unittest.TestCase):
    def test_article_links_exclude_theme_and_detect_nofollow(self):
        markup = """
        <header><a href="https://bellsystem35.com/">Home</a></header>
        <div class="post-body entry-content" itemprop="articleBody">
          <p><a href="https://bellsystem35.com/drain/">Service</a></p>
          <div><a rel="nofollow" href="https://bellsystem35.com/drain/?ref=blog">Service again</a></div>
          <a href="https://www.bellsystem35.com/book-service/">Booking</a>
          <a href="https://example.org/">External</a>
        </div>
        <footer><a href="https://bellsystem35.com/">Footer</a></footer>
        """
        parser = PostBodyLinks()
        parser.feed(markup)
        self.assertTrue(parser.detected)
        self.assertEqual(parser.count, 3)
        self.assertEqual(parser.nofollow_count, 1)
        self.assertEqual(len(parser.destinations), 2)

    def test_missing_post_body_marker_is_unknown_not_zero(self):
        parser = PostBodyLinks()
        parser.feed('<a href="https://bellsystem35.com/">A</a>')
        self.assertFalse(parser.detected)
        self.assertEqual(parser.count, 0)


class PhoneAuditTests(unittest.TestCase):
    def test_normalizes_uae_phone_variants(self):
        numbers = list(mobile_numbers(
            "052 891 3062 +971 52 891 3062 055-955-0350 971559550350"))
        self.assertEqual(numbers, [
            "0528913062", "0528913062", "0559550350", "0559550350"
        ])

    def test_old_number_in_text_or_contact_link(self):
        markup = """
        <p>Old: 052 891 3062</p>
        <a href="tel:+971528913062">Call</a>
        <a href="https://wa.me/971559550350">WhatsApp</a>
        <script>const old = "0528913062";</script>
        """
        parser = ContactSignals()
        parser.feed(markup)
        self.assertEqual(parser.legacy_text_mentions, 1)
        self.assertEqual(parser.legacy_action_links, 1)
        self.assertEqual(parser.approved_action_links, 1)


if __name__ == "__main__":
    unittest.main()
