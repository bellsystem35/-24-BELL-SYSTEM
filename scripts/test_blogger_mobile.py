"""Offline checks of Blogger mobile redirect classification without crawling."""
import unittest
from scripts.check_blogger_mobile import BLOG, audit_one, mobile_target, normalize_path, is_google_sorry_redirect


class BloggerMobileTests(unittest.TestCase):
    def test_only_local_article_paths_are_accepted(self):
        self.assertEqual(normalize_path('/2026/11/blog-post_889.html?m=1'),
                         '/2026/11/blog-post_889.html')
        for bad in ('https://example.org/', '//example.org/', '/search?q=foo',
                    '/2026/11/blog.html?redirect=other', '/../../../api',
                    '/2026/13/out.html'):
            with self.assertRaises(ValueError):
                normalize_path(bad)

    def test_normal_mobile_redirect(self):
        path = '/2026/11/blog-post_307.html'
        calls = []
        def fake(url):
            calls.append(url)
            if len(calls) == 1:
                return {'status': 302, 'location': path + '?m=1'}
            return {'status': 200, 'canonical': BLOG + path}
        item = audit_one(path, fake, lambda: None)
        self.assertEqual(item['initial_http'], 302)
        self.assertEqual(item['mobile_http'], 200)
        self.assertIn('معتاد', item['assessment'])
        self.assertEqual(len(calls), 2)

    def test_external_or_wrong_redirect_not_followed(self):
        path = '/2026/11/blog-post_307.html'
        calls = []
        def fake(url):
            calls.append(url)
            return {'status': 302, 'location': 'https://somewhere.example/path'}
        item = audit_one(path, fake, lambda: None)
        self.assertEqual(len(calls), 1)
        self.assertIn('يحتاج مراجعة', item['assessment'])
        self.assertFalse(mobile_target('https://somewhere.example/path', BLOG + path))

    def test_rate_limit_not_called_broken(self):
        path = '/2026/11/blog-post_307.html'
        item = audit_one(path, lambda url: {'status': 429}, lambda: None)
        self.assertIn('غير', item['assessment'])
        self.assertNotIn('يحتاج مراجعة', item['assessment'])

    def test_google_sorry_redirect_is_not_blogger_error(self):
        path = '/2026/11/blog-post_307.html'
        calls = []
        def fake(url):
            calls.append(url)
            return {'status': 302, 'location': 'https://www.google.com/sorry/index?continue=https%3A%2F%2Fexample.com'}
        item = audit_one(path, fake, lambda: None)
        self.assertTrue(item['rate_limited'])
        self.assertIn('غير حاسم', item['assessment'])
        self.assertNotIn('يحتاج مراجعة', item['assessment'])
        self.assertEqual(len(calls), 1)
        self.assertTrue(is_google_sorry_redirect('https://www.google.com/sorry/index', BLOG + path))
        self.assertFalse(is_google_sorry_redirect('https://www.google.com.evil.example/sorry', BLOG + path))

    def test_second_redirect_to_google_sorry_is_inconclusive(self):
        path = '/2026/11/blog-post_307.html'
        calls = []
        def fake(url):
            calls.append(url)
            if len(calls) == 1:
                return {'status': 302, 'location': path + '?m=1'}
            return {'status': 302, 'location': 'https://www.google.com/sorry/index?continue=1'}
        item = audit_one(path, fake, lambda: None)
        self.assertEqual(item['mobile_http'], 302)
        self.assertTrue(item['rate_limited'])
        self.assertIn('غير حاسم', item['assessment'])
        self.assertEqual(len(calls), 2)

    def test_second_redirect_to_new_target_is_reported_without_following(self):
        path = '/2026/11/blog-post_307.html'
        responses = iter([
            {'status': 302, 'location': path + '?m=1'},
            {'status': 302, 'location': '/2026/11/blog-post_889.html?m=1'},
        ])
        calls = []
        def fake(url):
            calls.append(url)
            return next(responses)
        item = audit_one(path, fake, lambda: None)
        self.assertEqual(item['mobile_http'], 302)
        self.assertEqual(item['mobile_redirect_location'],
                         '/2026/11/blog-post_889.html?m=1')
        self.assertIn('تحويل ثانٍ', item['assessment'])
        self.assertEqual(len(calls), 2)

    def test_mobile_redirect_loop_is_reviewed(self):
        path = '/2026/11/blog-post_307.html'
        responses = iter([{'status': 302, 'location': path + '?m=1'},
                          {'status': 302, 'location': path + '?m=1'}])
        item = audit_one(path, lambda url: next(responses), lambda: None)
        self.assertIn('اشتباه بحلقة', item['assessment'])

if __name__ == '__main__':
    unittest.main()
