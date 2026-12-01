#!/usr/bin/env python3
"""Read-only, one-sample inspection of old Blogger pages; no Search Console access.

Runs only on a small explicit list, one request per URL. Does not edit Blogger.
HTTP 429 means stop immediately, and network errors are inconclusive.
"""
import json
import os
import time
from datetime import datetime, timezone
from scripts.audit_blogger import BLOG, ContactSignals, Signals, request

PAGES = [
    ("واجهة قديمة - رقم الاتصال", BLOG + "/2026/05/bell-system.html"),
    ("رابط الروائح القديم", BLOG + "/2026/05/bell-system_0692234832.html"),
    ("مقال الروائح الجديد", BLOG + "/2026/11/blog-post_307.html"),
]


def inspect(label, url, requester=request):
    status, body, final_url, xrobots = requester(url)
    item = {
        "label": label, "url": url, "http": status, "final": final_url,
        "title": "", "canonical": "", "old_visible": "", "old_actions": "",
        "approved_actions": "", "classification": "غير حاسم",
    }
    if status == 429:
        item["classification"] = "تقييد الطلبات: لا تُعده حذفًا"
    elif status in (403, 401) or status is None:
        item["classification"] = "لا يمكن تحديد حالة الصفحة من استجابة الوصول"
    elif status in (404, 410):
        item["classification"] = "عنوان غير موجود وقت الفحص؛ راجع Blogger قبل أي تحويل"
    elif status != 200:
        item["classification"] = "استجابة HTTP تحتاج مراجعة"
    else:
        signals = Signals()
        contacts = ContactSignals()
        signals.feed(body)
        contacts.feed(body)
        item["title"] = signals.title.strip()[:130]
        item["canonical"] = signals.canonicals[0] if len(signals.canonicals) == 1 else ""
        item["old_visible"] = contacts.legacy_text_mentions
        item["old_actions"] = contacts.legacy_action_links
        item["approved_actions"] = contacts.approved_action_links
        if item["old_visible"] or item["old_actions"]:
            item["classification"] = "رقم قديم في HTML الحالي؛ راجع النص وروابط الاتصال في Blogger"
        else:
            item["classification"] = "لم يرصد الرقم القديم في النص الظاهر وروابط الاتصال"
    return item


def main():
    rows = []
    for idx, (label, url) in enumerate(PAGES):
        if idx:
            time.sleep(2)
        result = inspect(label, url)
        rows.append(result)
        print(json.dumps(result, ensure_ascii=False))
        if result["http"] == 429:
            print("Stopping remaining probes after HTTP 429.")
            break

    lines = [
        "## فحص محدود لصفحات Blogger القديمة",
        "",
        "نتائج HTTP مباشرة لمتصفح تدقيق عام، لا تمثل Googlebot أو بيانات Search Console.",
        "لا تبرر 403/429 أو فشل الشبكة إنشاء تحويلات. لا يعد وجود 404 وحده إثبات تكافؤ الصفحة البديلة.",
        "فُحصت الصفحات عند " + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "",
        "| الصفحة | HTTP | الرقم القديم: ظاهر/أزرار | الرقم المعتمد: أزرار | ملاحظة |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        text = str(row["old_visible"]) + "/" + str(row["old_actions"])
        lines.append(f"| [{row['label']}]({row['url']}) | {row['http']} | "
                     f"{text} | {row['approved_actions']} | {row['classification']} |")
    report = "\n".join(lines) + "\n"
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
