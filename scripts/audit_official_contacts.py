#!/usr/bin/env python3
"""Read-only, limited check of public WordPress contact details.

This retrieves the currently served HTML from thirty-eight explicitly named URLs.
It does not access WordPress admin, change content, or test Google indexing.
HTTP 403/429 or network errors are inconclusive rather than SEO failures.
"""
import json
import os
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlsplit
from urllib.request import Request, urlopen

BASE = "https://bellsystem35.com"
NEW_PHONE = "0559550350"
OLD_PHONE = "0528913062"
PAGES = [
    ("الرئيسية", "/"),
    ("نموذج الحجز", "/book-service/"),
    # Prioritize two Sharjah pages with cached old-number snippets, including
    # a guide linked directly from GitHub Pages. Do not infer live HTML from snippets.
    ("دليل مناطق تنظيف البالوعات", "/تنظيف-بالوعات-المجاري-في-مناطق-الشارقة/"),
    ("مقال تنظيف البالوعات بحسب المنطقة - أبريل", "/2026/04/12/تنظيف-البالوعات-في-مناطق-الشارقة/"),
    # Dubai/Al Nahrayn pages shown in stale search snippets; determine live recipients.
    # Different company brands may legitimately use different phone numbers.
    # Audit is read-only and flags mismatches for verification, never auto-replaces.
    ("مركز خدمات شركة النهرين - دبي", "/al-nahrayn/"),
    ("تسليك بالوعات الحمامات في دبي", "/2026/11/06/فتح-انسداد-بالوعات-الحمامات-في-دبي/"),
    ("معالجة بطء تصريف البالوعات في دبي", "/2026/11/06/معالجة-بطء-تصريف-البالوعات-في-دبي/"),
    ("تنظيف خطوط صرف البالوعات في دبي", "/2026/11/06/تنظيف-خطوط-الصرف-المتصلة-بالبالوعات-ف-2/"),
    ("تسليك مطابخ دبي", "/2026/11/06/تسليك-مجاري-المطابخ-في-دبي-فتح-انسداد/"),
    ("تسليك حمامات دبي", "/2026/11/06/تسليك-مجاري-الحمامات-في-دبي/"),
    ("تشخيص بطء تصريف دبي", "/2026/11/06/تشخيص-بطء-تصريف-المجاري-في-دبي-شركة-ال/"),
    ("دليل دبي العددي 8544", "/2026/11/06/8544/"),
    ("دليل دبي العددي 8552", "/2026/11/06/8552/"),
    # Other Sharjah guides with legacy numbers in older search snippets.
    # Their current published HTML must be checked before any CMS edit.
    ("تنظيف بالوعات المنازل والفلل - نوفمبر", "/2026/11/06/تنظيف-بالوعات-المنازل-والفلل-في-الشار/"),
    ("تنظيف بالوعات الأحواش - نوفمبر", "/2026/11/06/تنظيف-بالوعات-الأحواش-الخارجية-في-الش/"),
    ("المتجر", "/shop/"),
    # Six additional indexed public pages have old-number search snippets;
    # inspect live HTML before treating those snippets as current.
    ("ابدأ من المشكلة", "/ابدأ-من-المشكلة-bell-system-لخدمات-الصرف-الصحي-و/"),
    ("تسليك مجاري الخان", "/تسليك-مجاري-الخان-الشارقة/"),
    ("صراصير المكاتب والمحلات", "/مكافحة-الصراصير-للمكاتب-والمحلات-في-ا/"),
    ("خريطة صفحات مكافحة الصراصير", "/خريطة-صفحات-مكافحة-الصراصير-في-الشارق/"),
    ("خدماتنا الرئيسية", "/خدماتنا-bell-system-مكافحة-الآفات-والصرف-الص/"),
    ("صراصير المطابخ", "/مكافحة-صراصير-المطابخ-في-الشارقة-رش-صر/"),
    ("صيانة مجاري الصرف الصحي", "/صيانة-مجاري-الصرف-الصحي/"),
    ("باقة تسليك المجاري", "/product/باقة-تسليك-المجاري-في-الشارقة-bell-system/"),
    ("طوارئ الصرف الصحي بالمجاز", "/طوارئ-الصرف-الصحي-في-المجاز-الشارقة-24-س/"),
    ("باقة صيانة المجاري", "/product/صيانة-مجارى-الصرف-الصحي-في-الشارقة/"),
    # Check older WordPress paths and regional pages flagged by stale search snippets.
    # Their appearance in search is not proof that live HTML has an outdated number.
    ("علاج الرمة - الرابط القديم", "/علاج-الرمة-في-الشارقة/"),
    ("خدمات النمل الأبيض - الرابط القديم", "/خدمات-مكافحة-النمل-الأبيض-في-الشارقة/"),
    ("مكافحة النمل الأبيض - الرحمانية", "/مكافحة-النمل-الأبيض-في-الرحمانية-الشا/"),
    ("مكافحة النمل الأبيض - النوف", "/مكافحة-النمل-الأبيض-في-النوف-الشارقة-ف/"),
    ("حجز خدمة النمل الأبيض - المنتج", "/product/مكافحة-النمل-الأبيض-في-الشارقة-bell-system/"),
    ("خدمات الصرف الصحي", "/خدمة-صرف-صحي/"),
    ("تسليك مجاري الشارقة", "/تسليك-مجاري-في-الشارقة-فتح-الانسدادات/"),
    ("تسليك مجاري المجاز", "/تسليك-مجاري-المجاز/"),
    ("تنظيف البالوعات", "/خدمة-تنظيف-بالوعات/"),
    ("مكافحة النمل الأبيض بالشارقة", "/مكافحة-النمل-الأبيض-في-الشارقة/"),
    ("فحص النمل الأبيض بالشارقة", "/فحص-النمل-الأبيض-في-الشارقة-علامات-الإ/"),
    ("الدليل الرسمي لمكافحة الحشرات بالشارقة", "/مكافحة-الحشرات-في-الشارقة-النمل-الأبي/"),
]
# These pages describe the Dubai/Al Nahrayn business; its approved telephone
# cannot be inferred from the Sharjah BELL SYSTEM phone without verification.
DUBAI_PATHS = frozenset(path for label, path in PAGES if "دبي" in label)
PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?971[\s().-]*|0[\s().-]*)5(?:[\s().-]*\d){8}(?!\d)"
)
USER_AGENT = "BELL-SYSTEM-Contact-Consistency/1.0 (GitHub public site review)"
MAX_HTML_BYTES = 900_000


def numbers(value):
    """Normalize UAE mobile formats to a local 10-digit form."""
    for match in PHONE_PATTERN.finditer(value):
        digits = re.sub(r"\D", "", match.group(0))
        normalized = "0" + digits[3:] if digits.startswith("971") else digits
        if len(normalized) == 10:
            yield normalized


def contact_destination_numbers(href):
    """Inspect contact recipients, never numbers embedded in WhatsApp message text."""
    value = href.strip()
    if value.lower().startswith("tel:"):
        return list(numbers(value[4:]))
    parts = urlsplit(value)
    host = (parts.hostname or "").lower()
    if host in ("wa.me", "www.wa.me"):
        return list(numbers(parts.path))
    if host in ("api.whatsapp.com", "web.whatsapp.com", "www.whatsapp.com"):
        return list(numbers(" ".join(parse_qs(parts.query).get("phone", []))))
    return []


class Contacts(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.text = []
        self.targets = []
        self.schema_targets = []
        self.in_jsonld = False
        self.jsonld_data = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and (dict(attrs).get("type") or "").lower().split(";")[0].strip() == "application/ld+json":
            self.in_jsonld = True
            self.jsonld_data = []
        if tag in ("script", "style", "template", "noscript"):
            self.skip += 1
        if tag == "a":
            href = dict(attrs).get("href") or ""
            self.targets.extend(contact_destination_numbers(href))

    def handle_endtag(self, tag):
        if tag == "script" and self.in_jsonld:
            try:
                structured = json.loads("".join(self.jsonld_data))
                self.schema_targets.extend(self._schema_contact_numbers(structured))
            except (ValueError, TypeError):
                pass  # Invalid JSON-LD is inconclusive, not proof of a stale number.
            self.in_jsonld = False
            self.jsonld_data = []
        if tag in ("script", "style", "template", "noscript"):
            self.skip = max(0, self.skip - 1)

    @staticmethod
    def _schema_contact_numbers(item):
        """Collect JSON-LD telephone fields without counting unrelated description text."""
        found = []
        if isinstance(item, dict):
            for key, value in item.items():
                if key.lower() in ("telephone", "phone", "contactnumber", "phonenumber"):
                    if isinstance(value, str):
                        found.extend(numbers(value))
                    elif isinstance(value, list):
                        for entry in value:
                            if isinstance(entry, str):
                                found.extend(numbers(entry))
                elif isinstance(value, (dict, list)):
                    found.extend(Contacts._schema_contact_numbers(value))
        elif isinstance(item, list):
            for value in item:
                found.extend(Contacts._schema_contact_numbers(value))
        return found

    def handle_data(self, data):
        if self.in_jsonld:
            self.jsonld_data.append(data)
        elif self.skip == 0:
            self.text.append(data)

    def counts(self):
        shown = list(numbers(" ".join(self.text)))
        return {
            "old_text": shown.count(OLD_PHONE),
            "new_text": shown.count(NEW_PHONE),
            "old_contact_actions": self.targets.count(OLD_PHONE),
            "new_contact_actions": self.targets.count(NEW_PHONE),
            "old_schema": self.schema_targets.count(OLD_PHONE),
            "new_schema": self.schema_targets.count(NEW_PHONE),
        }


def assess_contacts(row, path):
    """Review Dubai contacts without assuming Sharjah's number is universally correct."""
    seen_052 = bool(row["old_text"] or row["old_contact_actions"] or row["old_schema"])
    seen_055 = bool(row["new_text"] or row["new_contact_actions"] or row["new_schema"])
    if path in DUBAI_PATHS:
        if seen_052:
            return ("رُصد رقم 052 في صفحة دبي؛ تحقق من الرقم المعتمد للجهة "
                    "ومن مستلم الاتصال قبل أي تغيير؛ لا تستبدله تلقائيًا")
        if seen_055:
            return ("رُصد رقم 055 في صفحة دبي؛ تحقق من أنه رقم الجهة "
                    "المعنية، ولا تعتمد صحته من بيانات الشارقة وحدها")
        return "لم يُرصد 052 أو 055 في صفحة دبي؛ راجع رقم الجهة ووجهة الاتصال"
    if seen_052:
        return "رقم قديم في النص أو رابط اتصال أو JSON-LD الحالي؛ يحتاج تصحيحًا في WordPress"
    if seen_055:
        return "رُصد الرقم المعتمد دون رصد القديم في النص وروابط الاتصال وحقول JSON-LD"
    return "لم يُرصد أي من الرقمين؛ تحقق من روابط الاتصال برمجيًا"


def inspect(name, path, fetch=None):
    url = BASE + quote(path, safe="/%")
    row = {
        "label": name, "url": BASE + path, "http": None, "final_url": "",
        "old_text": "", "new_text": "", "old_contact_actions": "",
        "new_contact_actions": "", "old_schema": "", "new_schema": "",
        "assessment": "غير حاسم",
    }
    if fetch is None:
        def fetch(target):
            request = Request(target, headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml",
            }, method="GET")
            return urlopen(request, timeout=14)
    try:
        response = fetch(url)
    except HTTPError as error:
        row["http"] = error.code
        row["assessment"] = ("وصول مقيّد أو غير حاسم" if error.code in (401, 403, 429)
                             else "تحقق من عنوان الصفحة" if error.code in (404, 410)
                             else "استجابة HTTP لا تؤكد بيانات الاتصال")
        return row
    except (URLError, TimeoutError, OSError) as error:
        row["assessment"] = "خطأ شبكة؛ لا نستنتج وجود رقم قديم"
        return row
    with response:
        row["http"] = response.status
        row["final_url"] = response.geturl()
        if response.status != 200:
            row["assessment"] = "لا يوجد HTML صالح للفحص"
            return row
        raw = response.read(MAX_HTML_BYTES + 1)
        if len(raw) > MAX_HTML_BYTES:
            row["assessment"] = "الصفحة كبيرة؛ نتيجة جزئية ولا يمكن اعتمادها"
            return row
        html = raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
    parser = Contacts()
    parser.feed(html)
    row.update(parser.counts())
    row["assessment"] = assess_contacts(row, path)
    return row


def main():
    results = []
    for index, (name, path) in enumerate(PAGES):
        if index:
            time.sleep(2)
        item = inspect(name, path)
        results.append(item)
        print(json.dumps(item, ensure_ascii=False))
        if item["http"] == 429:
            print("Stopping after HTTP 429 (WordPress rate limit caution).")
            break
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    report = [
        "## فحص رقم الاتصال في صفحات WordPress المنشورة",
        "",
        f"فحص HTML عام للقراءة فقط بتاريخ {date}؛ لا يثبت فهرسة Google.",
        "نميز النص وروابط tel وWhatsApp وحقول telephone في JSON-LD. 403/429 وأخطاء الشبكة غير حاسمة.",
        "تكرار الرقم في القالب قد يزيد العدد ولا يمثل عدد العملاء.",
        "صفحات دبي تُراجع حسب بيانات جهة النشاط؛ ظهور 052 فيها لا يثبت خطأه ولا يُستبدل تلقائيًا.",
        "",
        "| الصفحة | HTTP | 052: نص/اتصال/JSON-LD | 055: نص/اتصال/JSON-LD | التقييم |",
        "|---|---|---|---|---|",
    ]
    for row in results:
        report.append(
            f"| [{row['label']}]({row['url']}) | {row['http']} | "
            f"{row['old_text']}/{row['old_contact_actions']}/{row['old_schema']} | "
            f"{row['new_text']}/{row['new_contact_actions']}/{row['new_schema']} | {row['assessment']} |"
        )
    summary = "\n".join(report) + "\n"
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
