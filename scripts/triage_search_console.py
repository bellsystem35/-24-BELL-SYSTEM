#!/usr/bin/env python3
"""Classify a local Search Console URL export; never crawl or modify websites.

Keep exports on the local machine. Never commit a private Search Console
export to a public repository. URL classification is not Google indexing data.
"""
import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path
import re
from urllib.parse import parse_qsl, unquote, urlsplit

BLOG_HOST = "bellsystem-sharjah.blogspot.com"
# Publicly documented examples in tracking issue #15. These were recorded as
# redirect errors in GSC's 2026-11-23 index snapshot. Not a live URL test.
KNOWN_NINE_REDIRECT_PATHS = (
    "/2026/11/blog-post_23.html",
    "/2026/11/blog-post_886.html",
    "/2026/11/blog-post_366.html",
    "/2026/11/blog-post_896.html",
    "/2026/11/blog-post_147.html",
    "/2026/11/blog-post.html",
    "/2026/11/bathroom-floor-drain-cleaning-sharjah-dubai.html",
    "/2026/11/building-drainage-incident-guide-sharjah-dubai.html",
    "/2026/11/drainage-work-handover-sharjah-dubai.html",
)


def known_nine_redirect_urls():
    """Return the nine prior examples for local CSV comparison only."""
    return [f"https://{BLOG_HOST}{path}" for path in KNOWN_NINE_REDIRECT_PATHS]

REASONS = {
    "redirect-error": "خطأ في إعادة التوجيه",
    "alternate-canonical": "صفحة بديلة تتضمن علامة أساسية مناسبة",
    "blocked-robots": "تم الحظر باستخدام robots.txt",
    "discovered-not-indexed": "تم اكتشاف الصفحة ولم تتم فهرستها بعد",
    "crawled-not-indexed": "تم الزحف إلى الصفحة ولم تتم فهرستها حاليًا",
}
URL_HEADERS = {
    "url", "page", "pages", "link", "address", "pageurl",
    "عنوانurl", "عنوانالرابط", "عنوانالصفحة", "الرابط", "الصفحة", "صفحة",
}


def normalized_header(value):
    return re.sub(r"[\s_\u200e\u200f:-]+", "", (value or "").lower().lstrip("\ufeff"))


def load_urls(file_path):
    """Accept English/Arabic Google CSV exports, BOM, comma, semicolon, or tab."""
    with Path(file_path).open("r", encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.reader(handle, dialect)
        header = next(reader, [])
        if not header:
            raise ValueError("CSV is empty")
        match = next((i for i, item in enumerate(header)
                      if normalized_header(item) in URL_HEADERS), None)
        if match is None:
            if len(header) == 1 and header[0].strip().startswith(("http://", "https://")):
                urls = [header[0].strip()]
                match = 0
            else:
                raise ValueError("No URL column: expected URL, Page, الرابط, or عنوان URL")
        else:
            urls = []
        for row in reader:
            if len(row) > match and row[match].strip().startswith(("https://", "http://")):
                urls.append(row[match].strip())
        return list(dict.fromkeys(urls))


def classify_url(url):
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    path = unquote(parts.path or "/")
    params = parse_qsl(parts.query, keep_blank_values=True)
    mobile = any(k == "m" and v == "1" for k, v in params)
    desktop = any(k == "m" and v == "0" for k, v in params)
    if host != BLOG_HOST:
        category = "خارج المدونة"
    elif path.startswith("/search"):
        category = "بحث أو تصنيف"
    elif path.startswith("/feeds/") or path in ("/atom.xml", "/rss.xml"):
        category = "تغذية RSS/Atom"
    elif mobile:
        category = "نسخة هاتف ?m=1"
    elif desktop:
        category = "نسخة سطح مكتب ?m=0"
    elif re.fullmatch(r"/20\d{2}/(?:0[1-9]|1[0-2])/.+\.html", path):
        category = "مقال"
    elif path.startswith("/p/") and path.endswith(".html"):
        category = "صفحة ثابتة"
    elif path == "/":
        category = "الرئيسية"
    else:
        category = "مسار آخر"
    # Grouping variants does NOT establish Google's selected canonical.
    group_key = (host, path.rstrip("/") or "/")
    # Omit query contents so shareable reports do not expose private tokens.
    display = path + ("?m=1" if mobile else "?m=0" if desktop
                      else "?…" if params else "")
    return {"category": category, "group": group_key, "display": display}


def recommendation(category, reason):
    if category in ("نسخة هاتف ?m=1", "نسخة سطح مكتب ?m=0"):
        return "افحص canonical والتحويل؛ لا تُنشئ تحويلًا لمجرد وجود نسخة هاتف"
    if category in ("بحث أو تصنيف", "تغذية RSS/Atom"):
        return "قد يكون الاستبعاد متوقعًا؛ لا تعتبر العنوان مقالًا مفقودًا"
    if category == "خارج المدونة":
        return "تحقق من اختيار خاصية Blogger الصحيحة في Search Console"
    if reason == "redirect-error":
        return ("قد يكون تحويل Blogger 302 إلى ?m=1 طبيعيًا؛ افحص سلسلة التحويل "
                "ونسخة الهاتف وcanonical قبل تغيير أي إعداد")
    if reason == "blocked-robots":
        return "افحص المسار وقواعد robots.txt قبل أي تعديل"
    if reason == "alternate-canonical":
        return "قارن canonical المختار مع الصفحة المقصودة؛ قد لا يلزم إصلاح"
    if reason in ("discovered-not-indexed", "crawled-not-indexed"):
        return "راجع المحتوى الفريد والروابط الداخلية وURL Inspection"
    return "راجع فحص عنوان URL في Search Console"


def safe_cell(value):
    return str(value).replace("|", "/").replace("\r", " ").replace("\n", " ")


def url_identity(url):
    """Compare full URLs safely without exposing query strings in reports.

    Query parameters remain part of the comparison: ?m=1 is distinct from
    the original Blogger post URL, even when the path is the same.
    """
    parts = urlsplit(url)
    return (parts.scheme.lower(), (parts.hostname or "").lower(),
            unquote(parts.path or "/"),
            tuple(sorted(parse_qsl(parts.query, keep_blank_values=True))))


def render_baseline_comparison(urls, baseline_urls, limit=20):
    """Compare an exported redirect-error example set with a private baseline.

    No HTTP or Google requests are made; a Search Console example export may
    be partial and does not provide live indexing status.
    """
    current = {url_identity(url): url for url in urls}
    baseline = {url_identity(url): url for url in baseline_urls}
    common = set(current) & set(baseline)
    extra = sorted(set(current) - set(baseline),
                   key=lambda key: classify_url(current[key])["display"])
    missing = sorted(set(baseline) - set(current),
                     key=lambda key: classify_url(baseline[key])["display"])
    lines = [
        "## مقارنة أخطاء التحويل مع القائمة المرجعية المحلية",
        "",
        f"**عناوين في القائمة المرجعية:** {len(baseline)}",
        f"**عناوين مطابقة في تصدير Google:** {len(common)}",
        f"**عناوين إضافية غير موجودة في المرجع:** {len(extra)}",
        f"**عناوين مرجعية غير موجودة في التصدير:** {len(missing)}",
        "",
        "تتم المقارنة بعنوان URL الكامل، لذلك تعتبر ?m=1 مختلفة عن المقال الأصلي.",
        "هذه مقارنة بين قائمتين، وليست اختبارًا حيًا أو تأكيدًا لإصلاح أو سبب التحويل.",
        "تصدير Search Console قد يحتوي أمثلة غير مكتملة؛ غياب عنوان لا يثبت إصلاحه.",
        "لا تعرض هذه المقارنة معاملات الاستعلام الحساسة أو ترسل الملفات إلى GitHub.",
        "",
        "### العناوين الإضافية",
        "",
        "| المسار المعروض بأمان | النوع | الخطوة التالية |",
        "|---|---|---|",
    ]
    for key in extra[:limit]:
        record = classify_url(current[key])
        lines.append("| " + " | ".join((
            safe_cell(record["display"]), safe_cell(record["category"]),
            "افحص العنوان في Search Console للتأكد من سبب الاستبعاد",
        )) + " |")
    if not extra:
        lines.append("| لا يوجد عنوان إضافي في التصدير | — | راجع اكتمال أمثلة التقرير |")
    if len(extra) > limit:
        lines.append(f"\nعرض أول {limit} عنوان إضافي من {len(extra)}.")
    lines += ["", "### عناوين من المرجع لا تظهر في هذا التصدير", "",
              "| المسار المعروض بأمان | ملاحظة |",
              "|---|---|"]
    for key in missing[:limit]:
        record = classify_url(baseline[key])
        lines.append(f'| {safe_cell(record["display"])} | الغياب لا يثبت إصلاحًا |')
    if not missing:
        lines.append("| لا يوجد | جميع عناوين المرجع موجودة في التصدير |")
    if len(missing) > limit:
        lines.append(f"\nعرض أول {limit} عنوان مرجعي غائب من {len(missing)}.")
    if len(baseline) == 9 and len(common) == 9 and len(extra) == 1 and not missing:
        lines += ["",
                  "**مرشح محتمل للعنوان العاشر:** هناك عنوان إضافي واحد إلى جانب "
                  "العناوين المرجعية التسعة. طابقه مع أمثلة Google قبل تأكيده."]
    lines.append("")
    return "\n".join(lines)


def render_report(urls, reason, limit=20, baseline_urls=None):
    records = [classify_url(url) for url in urls]
    counts = Counter(r["category"] for r in records)
    groups = defaultdict(list)
    for record in records:
        groups[record["group"]].append(record)
    variants = sum(len(items) > 1 for items in groups.values())
    lines = [
        "# تصنيف عناوين Search Console لمدونة BELL SYSTEM",
        "",
        f"**نوع تقرير Google (يدخله المستخدم):** {REASONS[reason]}",
        f"**عدد الروابط المختلفة في التصدير:** {len(records)}",
        f"**عدد مسارات المحتوى التقريبية:** {len(groups)}",
        f"**مسارات ذات أكثر من صيغة:** {variants}",
        "",
        "هذا تصنيف محلي للروابط؛ ليس فحصًا بـ Googlebot، ولا يثبت سبب الاستبعاد.",
        "التجميع بحسب المسار لا يعني أن Google اختاره كعنوان أساسي (canonical).",
        "لا تنشر ملفات التصدير الخاصة في مستودع GitHub العام.",
        "",
        "## أنواع الروابط",
        "",
        "| النوع | العدد |",
        "|---|---:|",
    ]
    for category, count in counts.most_common():
        lines.append(f"| {safe_cell(category)} | {count} |")
    lines += ["", "## عينة العناوين للمتابعة", "",
              "| المسار دون استعلامات حساسة | النوع | الخطوة المقترحة |",
              "|---|---|---|"]
    for record in records[:limit]:
        path = safe_cell(record["display"]).replace("&#124;", "/")
        lines.append("| " + " | ".join((
            path, safe_cell(record["category"]),
            safe_cell(recommendation(record["category"], reason))
        )) + " |")
    if len(records) > limit:
        lines.append(f"\nعرض أول {limit} عنوانًا من {len(records)}. استخدم --limit لعرض المزيد.")
    if reason == "redirect-error":
        lines.extend([
            "",
            "## تنبيه خاص بتحويلات Blogger للهاتف",
            "",
            "قد يُظهر Search Console حالة Redirect error بسبب تحويل Blogger التلقائي "
            "من المقال إلى عنوانه نفسه مع ?m=1 للمستخدمين على الهاتف؛ "
            "وهذا ليس إثباتًا لقاعدة تحويل خاطئة.",
            "افحص عنوانًا ممثلًا عبر اختبار عنوان URL المنشور، وتأكد من أن نسخة "
            "الهاتف تستجيب بمحتوى المقال (HTTP 200) وتعلن canonical للعنوان الأصلي. "
            "إذا ظهرت وجهة أخرى أو حلقة تحويل أو noindex، حقق فيها على حدة.",
            "لا تحظر ?m=1، ولا تُنشئ تحويلات متبادلة أو تطلب التحقق من الإصلاح "
            "لمجرد وجود التحويل المعتاد.",
        ])
    if not records:
        lines.append("\nلا توجد روابط صالحة ضمن العمود المختار.")
    if baseline_urls is not None and reason == "redirect-error":
        lines.extend(["", render_baseline_comparison(urls, baseline_urls, limit)])
    lines += ["", "## ما لا يمكن إثباته من CSV وحده", "",
              "- لا يمكن الجزم بأسباب أخطاء التحويل دون تتبع HTTP لكل رابط.",
              "- لا تعتبر نسخة الهاتف والمقال الأصلي محتويين مستقلين.",
              "- لا تضف تحويلات أو تغيّر robots.txt لمجرد ظهور عدد من الصفحات المستبعدة.",
              "- وجود صفحة في sitemap لا يضمن فهرستها، وHTTP 200 لا يثبت فهرستها.",
              "- نفذ تحسينات حقيقية بعد فحص URL Inspection ثم راقب النتائج.",
              ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path, help="Local Search Console CSV export")
    parser.add_argument("--reason", required=True, choices=sorted(REASONS))
    parser.add_argument("--output", type=Path, help="Optional path for a local Markdown report")
    comparison = parser.add_mutually_exclusive_group()
    comparison.add_argument("--baseline", type=Path,
                            help="Private local CSV/TXT of previously known redirect-error URLs")
    comparison.add_argument("--known-nine", action="store_true",
                            help="Use the nine publicly documented Blogger redirect errors as baseline")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()
    if not 1 <= args.limit <= 500:
        parser.error("--limit must be between 1 and 500")
    try:
        urls = load_urls(args.csv_file)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(str(exc))
    baseline_urls = None
    if args.baseline or args.known_nine:
        if args.reason != "redirect-error":
            parser.error("--baseline and --known-nine require --reason redirect-error")
        if args.known_nine:
            baseline_urls = known_nine_redirect_urls()
        else:
            try:
                baseline_urls = load_urls(args.baseline)
            except (OSError, UnicodeError, ValueError) as exc:
                parser.error(f"Cannot read baseline: {exc}")
            if not baseline_urls:
                parser.error("The baseline has no valid URLs")
    report = render_report(urls, args.reason, args.limit, baseline_urls=baseline_urls)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
        print(f"Report written locally to {args.output}")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
