"""Offline tests for Blogger Search Console CSV classification."""
import tempfile
import unittest
from pathlib import Path
from scripts.triage_search_console import classify_url, load_urls, render_report


class SearchConsoleTriageTests(unittest.TestCase):
    def test_arabic_csv_with_bom_and_duplicates(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "urls.csv"
            p.write_text("\ufeffعنوان URL;آخر زحف\n"
                         "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_307.html;2026-12-01\n"
                         "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_307.html;2026-12-01\n"
                         "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_307.html?m=1;2026-12-01\n", encoding="utf-8")
            urls = load_urls(p)
            self.assertEqual(len(urls), 2)
            report = render_report(urls, "redirect-error")
            self.assertIn("مسارات ذات أكثر من صيغة:** 1", report)
            self.assertIn("نسخة هاتف ?m=1", report)

    def test_filters_noncontent_paths(self):
        base = "https://bellsystem-sharjah.blogspot.com"
        cases = [
            ("/2026/11/blog-post_440.html", "مقال"),
            ("/2026/11/blog-post_440.html?m=1", "نسخة هاتف ?m=1"),
            ("/search/label/sewer", "بحث أو تصنيف"),
            ("/feeds/posts/default", "تغذية RSS/Atom"),
        ]
        for path, wanted in cases:
            self.assertEqual(classify_url(base + path)["category"], wanted)
        self.assertEqual(classify_url("https://unrelated.example/posts")["category"], "خارج المدونة")

    def test_query_tokens_are_not_reproduced(self):
        sensitive = "SECRET_TOKEN"
        url = "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_307.html?key=" + sensitive
        report = render_report([url], "crawled-not-indexed")
        self.assertNotIn(sensitive, report)
        self.assertIn("?…", report)

    def test_plain_one_column_urls(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "urls.csv"
            p.write_text("https://bellsystem-sharjah.blogspot.com/\n", encoding="utf-8")
            self.assertEqual(len(load_urls(p)), 1)


if __name__ == "__main__":
    unittest.main()
