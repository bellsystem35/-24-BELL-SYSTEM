"""Offline tests for identifying contextual Blogger-to-website links."""
import unittest
from scripts.audit_blogger import PostBodyLinks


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


if __name__ == "__main__":
    unittest.main()
