#!/usr/bin/env python3
"""Limited, read-only check of Blogger's mobile redirects (not Googlebot or GSC).

Uses one Android-like browser UA, never follows redirects automatically, and
checks a maximum of three pre-approved paths. Does not attempt to edit Blogger.
"""
import json
import os
import re
import time
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

BLOG = 'https://bellsystem-sharjah.blogspot.com'
DEFAULT_PATHS = ['/2026/11/blog-post_307.html', '/2026/11/blog-post_889.html']
MOBILE_UA = ('Mozilla/5.0 (Linux; Android 13; Pixel 5) AppleWebKit/537.36 '
             '(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36')
MAX_PAGES = 3


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


class CanonicalParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'link' and 'canonical' in (attributes.get('rel') or '').lower().split():
            self.urls.append(attributes.get('href') or '')


def normalize_path(raw):
    """Accept Blogger paths only, disallow hostnames, credentials and URL schemes."""
    raw = raw.strip()
    parts = urlsplit(raw)
    if parts.scheme or parts.netloc or parts.fragment:
        raise ValueError('Provide a relative Blogger path only, without hostname or fragment')
    # ?m=1 from an inspection export is stripped only for the original probe.
    if parts.query and parse_qsl(parts.query, keep_blank_values=True) != [('m', '1')]:
        raise ValueError('Only ?m=1 is permitted as an input query')
    if not re.fullmatch(r'/(?:20\d{2}/(?:0[1-9]|1[0-2])/[\w%.-]+\.html)?', parts.path, flags=re.UNICODE):
        raise ValueError('Path must be homepage or a Blogger article permalink')
    return parts.path


def mobile_target(url, source):
    """True for a normal Blogger 302 to the same article with only ?m=1."""
    candidate = urljoin(source, url)
    a, b = urlsplit(candidate), urlsplit(source)
    return (a.scheme == 'https' and a.netloc == urlsplit(BLOG).netloc
            and a.path == b.path and parse_qsl(a.query, keep_blank_values=True) == [('m', '1')])



def is_google_sorry_redirect(location, source):
    """Detect Google's request-throttling page without fetching that URL."""
    if not location:
        return False
    target = urlsplit(urljoin(source, location))
    host = (target.hostname or '').lower()
    return (target.scheme in ('http', 'https')
            and (host == 'google.com' or host.endswith('.google.com'))
            and (target.path == '/sorry' or target.path.startswith('/sorry/')))


def fetch_once(url):
    req = Request(url, headers={'User-Agent': MOBILE_UA, 'Accept': 'text/html'}, method='GET')
    opener = build_opener(NoRedirect())
    try:
        result = opener.open(req, timeout=12)
    except HTTPError as exc:
        result = exc
    except (OSError, TimeoutError, URLError) as exc:
        return {'status': None, 'error': str(exc)[:120]}
    with result:
        raw = result.read(120_000) if result.status == 200 else b''
        parser = CanonicalParser()
        if raw:
            parser.feed(raw.decode('utf-8', errors='replace'))
        return {
            'status': result.status,
            'location': result.headers.get('Location', ''),
            'vary': result.headers.get('Vary', ''),
            'canonical': parser.urls[0] if len(parser.urls) == 1 else '',
        }


def audit_one(path, fetch=fetch_once, pause=lambda: time.sleep(2)):
    original = BLOG + path
    first = fetch(original)
    result = {'path': path, 'initial_http': first.get('status'),
              'redirect_location': first.get('location', ''), 'mobile_http': '',
              'mobile_redirect_location': '',
              'canonical': first.get('canonical', ''), 'rate_limited': False,
              'assessment': 'غير حاسم'}
    status = first.get('status')
    if status == 429 or is_google_sorry_redirect(first.get('location', ''), original):
        result['rate_limited'] = True
        result['assessment'] = 'غير حاسم: تقييد من Google (HTTP 429 أو google.com/sorry)؛ ليس خطأ تحويل مثبتًا في Blogger'
        return result
    if status == 403 or status is None:
        result['assessment'] = 'وصول مقيّد أو غير متاح للفحص؛ لا تستنتج عطل فهرسة'
        return result
    if status == 200:
        result['assessment'] = ('صفحة متاحة دون تحويل للهاتف؛ راجع canonical' if
                                first.get('canonical', '') != original else
                                'الصفحة متاحة ورابط canonical مطابق')
        return result
    if status not in (301, 302, 303, 307, 308):
        result['assessment'] = ('يحتاج مراجعة: HTTP ' + str(status))
        return result
    if not mobile_target(first.get('location', ''), original):
        result['assessment'] = 'يحتاج مراجعة: تحويل إلى وجهة مختلفة عن ?m=1 المعتاد'
        return result
    pause()
    second = fetch(urljoin(original, first['location']))
    result['mobile_http'] = second.get('status')
    result['mobile_redirect_location'] = second.get('location', '')
    result['canonical'] = second.get('canonical', '')
    if second.get('status') == 429 or is_google_sorry_redirect(second.get('location', ''), urljoin(original, first['location'])):
        result['rate_limited'] = True
        result['assessment'] = 'غير حاسم: تقييد من Google (HTTP 429 أو google.com/sorry) أثناء تحميل نسخة الهاتف'
    elif second.get('status') == 403 or second.get('status') is None:
        result['assessment'] = 'غير حاسم: تقييد أو تعذّر تحميل نسخة الهاتف'
    elif second.get('status') == 200 and second.get('canonical') == original:
        result['assessment'] = 'تحويل هاتف معتاد إلى ?m=1 مع canonical صحيح؛ لا يلزم تغييره لمجرد تنبيه Search Console'
    elif second.get('status') == 200:
        result['assessment'] = 'راجع canonical في نسخة الهاتف قبل اتخاذ قرار'
    elif second.get('status') in (301, 302, 303, 307, 308):
        destination = urljoin(urljoin(original, first['location']), second.get('location', ''))
        current = urljoin(original, first['location'])
        if destination in (original, current):
            result['assessment'] = 'اشتباه بحلقة إعادة توجيه؛ راجع وجهة التحويل الثاني'
        else:
            result['assessment'] = 'تحويل ثانٍ إلى عنوان آخر؛ الوجهة مسجلة وتحتاج مراجعة، دون الجزم بوجود عطل'
    else:
        result['assessment'] = 'يحتاج مراجعة: نسخة الهاتف لا تعيد HTTP 200'
    return result


def main():
    raw_paths = os.environ.get('BLOG_PATHS', '').strip()
    inputs = [p.strip() for p in raw_paths.split(',') if p.strip()] if raw_paths else DEFAULT_PATHS
    if len(inputs) > MAX_PAGES:
        raise SystemExit(f'Only {MAX_PAGES} paths allowed per run')
    try:
        paths = list(dict.fromkeys(normalize_path(path) for path in inputs))
    except ValueError as exc:
        raise SystemExit(f'Invalid Blogger path: {exc}')
    results = []
    for path in paths:
        if results:
            time.sleep(2)
        row = audit_one(path)
        results.append(row)
        print(json.dumps(row, ensure_ascii=False))
        if row['rate_limited']:
            print('Stopped remaining probes after Google request throttling (HTTP 429 or google.com/sorry).')
            break
    summary = [
        '## فحص تحوّل Blogger إلى نسخة الهاتف (فحص عام محدود)', '',
        'هذا الفحص لا يمثل Googlebot، ولا يمكنه معرفة أسباب حالات Search Console العشر دون روابطها.',
        'HTTP 403 و429 والتحويل إلى google.com/sorry وأخطاء الشبكة نتائج **غير حاسمة**؛ لا تنشئ تحويلات جديدة بسببها.',
        '', '| الرابط | الاستجابة الأولى | نسخة الهاتف | وجهة التحويل الثاني | canonical | التقييم |',
        '|---|---|---|---|---|---|',
    ]
    for item in results:
        summary.append('| ' + ' | '.join([
            item['path'], str(item['initial_http']), str(item['mobile_http']),
            item['mobile_redirect_location'], item['canonical'], item['assessment'].replace('|', '/')
        ]) + ' |')
    report = '\n'.join(summary) + '\n'
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as out:
            out.write(report)
    print(report)
    return 0  # Do not declare SEO failure from an inconclusive public request.


if __name__ == '__main__':
    raise SystemExit(main())
