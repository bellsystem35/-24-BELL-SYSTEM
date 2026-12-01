#!/usr/bin/env python3
"""Non-blocking review of a few important external service and Blogger URLs.

This does not test Google indexing or backlink attribution. HTTP 429, 403 and
network errors are inconclusive; they are never described as broken links.
An official service link redirected to the homepage or another host is flagged
for manual review even if the final HTTP response is 200.
"""
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit, urlunsplit
from urllib.request import Request, urlopen
import os
import time

ROOT = Path(__file__).resolve().parent.parent
TARGETS = [
    ("الموقع الرسمي", "https://bellsystem35.com/"),
    ("نموذج الحجز", "https://bellsystem35.com/book-service/"),
    ("تنظيف البالوعات", "https://bellsystem35.com/خدمة-تنظيف-بالوعات/"),
    ("تسليك المجاري — صفحة الخدمة", "https://bellsystem35.com/تسليك-مجاري-في-الشارقة-فتح-الانسدادات/"),
    ("خدمات الصرف الصحي — الصفحة الأم", "https://bellsystem35.com/خدمة-صرف-صحي/"),
    ("مقال تسليك المجاري في WordPress", "https://bellsystem35.com/2026/04/12/تسليك-مجاري-في-الشارقة/"),
    ("شفط المجاري", "https://bellsystem35.com/شفط-المجاري/"),
    ("مكافحة الآفات دبي", "https://bellsystem35.com/dubai-pest-control/"),
    ("مقال اختيار خدمة الصرف", "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_440.html"),
    ("مقال تنظيف البالوعات", "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_889.html"),
    ("مقال تسليك المجاري", "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_273.html"),
    ("مقال روائح المجاري", "https://bellsystem-sharjah.blogspot.com/2026/11/blog-post_307.html"),
    ("موقع BELL SYSTEM على 2GIS", "https://2gis.ae/sharjah/firm/70000001097609823"),
]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def key(url):
    """Compare URL destinations ignoring tracking params and fragments."""
    parts = urlsplit(url)
    return (parts.hostname or "", unquote(parts.path).rstrip("/") or "/")


def discover():
    links = set()
    for file in ROOT.rglob("index.html"):
        if ".git" in file.parts:
            continue
        p = Links()
        p.feed(file.read_text(encoding="utf-8"))
        links.update(key(url) for url in p.hrefs if url.startswith(("https://", "http://")))
    return links


def request_status(url, method):
    headers = {
        "User-Agent": "BELL-SYSTEM-Link-Audit/1.0 (GitHub Actions; selected external links)",
        "Accept": "text/html,application/xhtml+xml",
    }
    parts = urlsplit(url)
    safe_url = urlunsplit((parts.scheme, parts.netloc, quote(parts.path, safe="/%"), quote(parts.query, safe="=&%"), parts.fragment))
    req = Request(safe_url, headers=headers, method=method)
    try:
        with urlopen(req, timeout=14) as result:
            if method == "GET":
                result.read(256)
            return result.status, result.geturl()
    except HTTPError as error:
        return error.code, error.geturl()
    except (URLError, TimeoutError, OSError) as error:
        return None, str(error).replace("\n", " ")[:120]


def official_destination_warning(source_url, final_url):
    """Flag an official service link that resolves somewhere unrelated.

    Preserve legitimate same-site canonical redirects as usable redirects;
    never conclude that a redirected URL is the originally requested content.
    """
    official_hosts = {"bellsystem35.com", "www.bellsystem35.com"}
    source = urlsplit(source_url)
    destination = urlsplit(final_url)
    if source.hostname not in official_hosts or destination.scheme not in ("http", "https"):
        return None
    if not destination.hostname or key(source_url) == key(final_url):
        return None
    if destination.hostname not in official_hosts:
        return "رابط خدمة ينتقل إلى نطاق آخر"
    if key(source_url)[1] != "/" and key(final_url)[1] == "/":
        return "رابط خدمة ينتقل إلى الصفحة الرئيسية"
    return "تحويل طبيعي إلى عنوان خدمة آخر"


def review(url):
    status, detail = request_status(url, "HEAD")
    # A successful HEAD status does not always represent a readable HTML page.
    # In particular, a 204 response contains no representation to inspect.
    if status in (204, 403, 404, 405):
        status, detail = request_status(url, "GET")
    if status is None:
        return "غير محسوم", "تعذر الاتصال"
    if status == 204:
        return "يحتاج فحصًا يدويًا", "HTTP 204: لا يوجد محتوى HTML في الاستجابة"
    if 200 <= status < 300:
        warning = official_destination_warning(url, detail)
        if warning:
            label = ("متاح عبر تحويل" if warning == "تحويل طبيعي إلى عنوان خدمة آخر"
                     else "يحتاج مراجعة")
            return label, f"HTTP {status}; {warning}: {detail}"
        return "متاح", f"HTTP {status}"
    if 300 <= status < 400:
        return "يحتاج مراجعة", f"HTTP {status}: لم تتأكد وجهة التحويل"
    if status in (404, 410):
        return "يحتاج فحصًا يدويًا", f"HTTP {status}"
    if status in (401, 403, 429):
        return "مقيّد أو مؤقت", f"HTTP {status}"
    if status >= 500:
        return "خطأ مؤقت محتمل", f"HTTP {status}"
    return "غير محسوم", f"HTTP {status}"


def main():
    found = discover()
    results = []
    include_blogger = os.environ.get("INCLUDE_BLOGGER", "").strip().lower() in ("1", "true", "yes")
    attempted = 0
    for label, url in TARGETS:
        if key(url) not in found:
            results.append((label, url, "غير موجود في روابط الأدلة", "لم يُختبر"))
            continue
        if urlsplit(url).hostname == "bellsystem-sharjah.blogspot.com" and not include_blogger:
            results.append((label, url, "مستثنى من الفحص التلقائي", "يُفحص يدويًا فقط"))
            continue
        if attempted:
            time.sleep(1.5)
        status, detail = review(url)
        attempted += 1
        results.append((label, url, status, detail))
        # Never probe more Blogger URLs after a rate limit.
        if status == "مقيّد أو مؤقت" and detail == "HTTP 429" and urlsplit(url).hostname == "bellsystem-sharjah.blogspot.com":
            include_blogger = False

    summary = [
        "## فحص الروابط الخارجية المهمة",
        "",
        "فحص محدود للروابط المستخدمة في صفحات GitHub Pages. "
        "لا يثبت فهرسة Google أو احتساب الباك لينكات، "
        "ولا يعتبر 403 أو 429 أو انقطاع الشبكة رابطًا مكسورًا. "
        "روابط Blogger مستثناة من التشغيل الآلي وتحتاج اختيارًا يدويًا صريحًا.",
        "",
        "| الوجهة | الحالة | النتيجة |",
        "|---|---|---|",
    ]
    for label, url, status, detail in results:
        summary.append(f"| [{label}]({url}) | {status} | {detail} |")
        print(f"{label}: {status} ({detail})")

    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as file:
            file.write("\n".join(summary) + "\n")
    # Avoid blocking unrelated GitHub Pages deployments on rate limits.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
