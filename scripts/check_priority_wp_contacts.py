#!/usr/bin/env python3
"""Read only two priority public Sharjah WordPress pages, without CMS changes."""
import json
import sys
import time
from scripts.audit_official_contacts import inspect

TARGETS = [
    ("دليل مناطق تنظيف البالوعات", "/تنظيف-بالوعات-المجاري-في-مناطق-الشارقة/"),
    ("تنظيف البالوعات حسب المنطقة", "/2026/04/12/تنظيف-البالوعات-في-مناطق-الشارقة/"),
]


def main():
    for index, (label, path) in enumerate(TARGETS):
        if index:
            time.sleep(2)
        row = inspect(label, path)
        print(json.dumps(row, ensure_ascii=False))
        if row["http"] == 429:
            print("INCONCLUSIVE: rate limited. Stop without more requests.")
            break
    print("Read-only check complete; review current HTML results before editing WordPress.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
