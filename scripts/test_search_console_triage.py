"""Offline tests for Blogger Search Console CSV classification."""
import tempfile
import unittest
from pathlib import Path
from scripts.triage_search_console import (
    classify_url, load_urls, render_report, render_baseline_comparison,
    known_nine_redirect_urls, KNOWN_NINE_REDIRECT_PATHS,
)


class SearchConsoleTriageTests(unittest.TestCase):
    def test_blogger_redirect_errors_can_be_normal_mobile_redirects(self):
        url = "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_23.html"
        report = render_report([url], "redirect-error")
        self.assertIn("تنبيه خاص بتحويلات Blogger للهاتف", report)
        self.assertIn("302", report)
        self.assertIn("?m=1", report)
        self.assertIn("canonical", report)
        self.assertIn("لا تحظر ?m=1", report)
        self.assertNotIn("حلقة تحويل مؤكدة", report)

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

    def test_baseline_comparison_finds_single_extra_redirect_example(self):
        base = "https://bellsystem-sharjah.blogspot.com/2026/11/"
        previous = [base + "blog-post_" + str(i) + ".html" for i in range(1, 10)]
        current = previous + [base + "new-guide-sharjah.html"]
        report = render_baseline_comparison(current, previous)
        self.assertIn("**عناوين مطابقة في تصدير Google:** 9", report)
        self.assertIn("**عناوين إضافية غير موجودة في المرجع:** 1", report)
        self.assertIn("/2026/11/new-guide-sharjah.html", report)
        self.assertIn("مرشح محتمل للعنوان العاشر", report)

    def test_mobile_variant_is_distinct_and_query_values_not_leaked(self):
        base = "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_23.html"
        report = render_baseline_comparison(
            [base, base + "?m=1&secret=PRIVATE_VALUE"], [base])
        self.assertIn("**عناوين مطابقة في تصدير Google:** 1", report)
        self.assertIn("**عناوين إضافية غير موجودة في المرجع:** 1", report)
        self.assertNotIn("PRIVATE_VALUE", report)
        self.assertIn("?m=1", report)

    def test_missing_baseline_url_does_not_mean_fixed(self):
        base = "https://bellsystem-sharjah.blogspot.com/2026/11/"
        report = render_baseline_comparison(
            [base + "blog-post_1.html"],
            [base + "blog-post_1.html", base + "blog-post_2.html"])
        self.assertIn("**عناوين مرجعية غير موجودة في التصدير:** 1", report)
        self.assertIn("الغياب لا يثبت إصلاحًا", report)

    def test_comparison_appears_only_when_requested_for_redirects(self):
        base = "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_23.html"
        report = render_report([base], "redirect-error", baseline_urls=[base])
        self.assertIn("مقارنة أخطاء التحويل مع القائمة المرجعية", report)
        non_redirect = render_report([base], "crawled-not-indexed",
                                     baseline_urls=[base])
        self.assertNotIn("مقارنة أخطاء التحويل مع القائمة المرجعية", non_redirect)

    def test_built_in_nine_baseline_matches_documented_issues(self):
        urls = known_nine_redirect_urls()
        self.assertEqual(len(urls), 9)
        self.assertEqual(len(set(urls)), 9)
        self.assertEqual(len(KNOWN_NINE_REDIRECT_PATHS), 9)
        self.assertIn("/2026/11/blog-post_23.html", KNOWN_NINE_REDIRECT_PATHS)
        self.assertIn("/2026/11/drainage-work-handover-sharjah-dubai.html",
                      KNOWN_NINE_REDIRECT_PATHS)
        report = render_baseline_comparison(
            urls + ["https://bellsystem-sharjah.blogspot.com/2026/11/new-example.html"],
            urls)
        self.assertIn("**عناوين مطابقة في تصدير Google:** 9", report)
        self.assertIn("**عناوين إضافية غير موجودة في المرجع:** 1", report)
        self.assertIn("/2026/11/new-example.html", report)
        self.assertIn("مرشح محتمل للعنوان العاشر", report)

    def test_builtin_nine_absence_is_not_proof_of_fix(self):
        urls = known_nine_redirect_urls()
        report = render_baseline_comparison(urls[:8], urls)
        self.assertIn("**عناوين مرجعية غير موجودة في التصدير:** 1", report)
        self.assertIn("الغياب لا يثبت إصلاحًا", report)

    def test_plain_one_column_urls(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "urls.csv"
            p.write_text("https://bellsystem-sharjah.blogspot.com/\n", encoding="utf-8")
            self.assertEqual(len(load_urls(p)), 1)


if __name__ == "__main__":
    unittest.main()
