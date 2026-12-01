"""Offline tests for identifying contextual Blogger-to-website links."""
import os
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from unittest.mock import patch

from scripts.audit_blogger import (
    BLOG, SITEMAPS, KNOWN, MAX_PAGES, PostBodyLinks, ContactSignals,
    mobile_numbers, contact_action_numbers, request, is_google_sorry_url, main,
)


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

    def test_contextual_links_exclude_non_web_schemes_and_lookalikes(self):
        markup = """
        <div class="post-body">
          <a href="https://bellsystem35.com/valid/">Valid</a>
          <a href="HTTP://WWW.BELLSYSTEM35.COM/another/">Case variant</a>
          <a href="ftp://bellsystem35.com/archive/">FTP is not a web backlink</a>
          <a href="javascript://bellsystem35.com/unsafe/">Not a hyperlink</a>
          <a href="https://bellsystem35.com.evil.example/no/">Lookalike</a>
          <a href="https://other.example/?to=bellsystem35.com">Third-party</a>
        </div>
        """
        parser = PostBodyLinks()
        parser.feed(markup)
        self.assertTrue(parser.detected)
        self.assertEqual(parser.count, 2)
        self.assertEqual(len(parser.destinations), 2)

    def test_whole_page_official_links_match_contextual_host_rules(self):
        from scripts.audit_blogger import Signals
        markup = """
        <a href="https://bellsystem35.com/">Apex</a>
        <a href="http://www.bellsystem35.com/booking/">WWW http</a>
        <a href="https://www.bellsystem35.com/drain/">WWW https</a>
        <a href="https://bellsystem35.com.evil.example/">Lookalike</a>
        <a href="https://other.example/?next=https://bellsystem35.com/">Other</a>
        <a href="/local/">Relative</a>
        """
        parser = Signals()
        parser.feed(markup)
        self.assertEqual(parser.links_official, 3)

    def test_missing_post_body_marker_is_unknown_not_zero(self):
        parser = PostBodyLinks()
        parser.feed('<a href="https://bellsystem35.com/">A</a>')
        self.assertFalse(parser.detected)
        self.assertEqual(parser.count, 0)


class BloggerContactWatchlistTests(unittest.TestCase):
    def test_prioritized_contact_urls_are_weekly_checked_without_expanding_budget(self):
        june = BLOG + "/2026/06/blog-post_51.html"
        may = BLOG + "/2026/05/bell-system.html"
        self.assertEqual(KNOWN[1:3], [june, may])
        self.assertEqual(len(KNOWN), len(set(KNOWN)))
        self.assertLessEqual(len(KNOWN), MAX_PAGES)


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


    def test_whatsapp_message_old_number_is_not_mistaken_for_recipient(self):
        markup = """
        <a href="https://wa.me/971559550350?text=Old%20number%200528913062">Message</a>
        <a href="https://api.whatsapp.com/send?phone=971559550350&amp;text=0528913062">Contact</a>
        <a href="whatsapp://send?phone=971559550350&amp;text=0528913062">App</a>
        """
        parser = ContactSignals()
        parser.feed(markup)
        self.assertEqual(parser.legacy_text_mentions, 0)
        self.assertEqual(parser.legacy_action_links, 0)
        self.assertEqual(parser.approved_action_links, 3)
        self.assertEqual(contact_action_numbers(
            "https://wa.me/971559550350?text=0528913062"),
            ["0559550350"],
        )

    def test_unsupported_or_misleading_domains_are_ignored(self):
        self.assertEqual(contact_action_numbers(
            "https://example.org/go/wa.me/971528913062"), [])
        self.assertEqual(contact_action_numbers(
            "https://evil.whatsapp.com/send?phone=971528913062"), [])
        self.assertEqual(contact_action_numbers("mailto:0528913062@example.org"), [])
        self.assertEqual(contact_action_numbers("tel:+971528913062"), ["0528913062"])


class BloggerThrottleTests(unittest.TestCase):
    def test_google_sorry_hosts_only(self):
        self.assertTrue(is_google_sorry_url("https://www.google.com/sorry/index?continue=1"))
        self.assertTrue(is_google_sorry_url("https://google.com/sorry"))
        self.assertFalse(is_google_sorry_url("https://www.google.com/maps"))
        self.assertFalse(is_google_sorry_url("https://google.com.evil.example/sorry/index"))
        self.assertFalse(is_google_sorry_url("https://bellsystem-sharjah.blogspot.com/sorry/"))

    def test_http_200_google_challenge_is_not_reported_as_blog_html(self):
        class ChallengeResponse:
            status = 200
            headers = Message()
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def geturl(self):
                return "https://www.google.com/sorry/index?continue=private-query-string"
            def read(self, size):
                raise AssertionError("Google challenge HTML should never be read as a Blogger article")
        with patch("scripts.audit_blogger.urlopen", return_value=ChallengeResponse()):
            status, content, final, robots = request("https://bellsystem-sharjah.blogspot.com/")
        self.assertEqual(status, 429)
        self.assertEqual(content, "")
        self.assertEqual(final, "https://www.google.com/sorry/")
        self.assertEqual(robots, "")
        self.assertNotIn("private-query-string", final)


class BloggerPreflightThrottleTests(unittest.TestCase):
    def _check_preflight_stop(self, throttle_request_number):
        calls = []
        xml = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>'
        def fake_request(url):
            calls.append(url)
            if len(calls) == throttle_request_number:
                return 429, "", "https://www.google.com/sorry/", ""
            content = "User-agent: *\\nAllow: /\\n" if url.endswith("robots.txt") else xml
            return 200, content, url, ""

        with tempfile.TemporaryDirectory() as folder:
            report_path = Path(folder) / "blogger-public-audit.csv"
            with (patch("scripts.audit_blogger.request", side_effect=fake_request),
                  patch("scripts.audit_blogger.OUTPUT", report_path),
                  patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""})):
                code = main()
            report = report_path.read_text(encoding="utf-8-sig")
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), throttle_request_number)
        self.assertIn("deferred-429", report)
        self.assertNotIn("Missing at audit time", report)

    def test_robots_rate_limit_stops_all_requests(self):
        self._check_preflight_stop(1)

    def test_first_sitemap_rate_limit_stops_all_requests(self):
        self._check_preflight_stop(2)

    def test_second_sitemap_rate_limit_stops_all_requests(self):
        self._check_preflight_stop(3)


if __name__ == "__main__":
    unittest.main()
