#!/usr/bin/env python3
"""Validate GitHub Pages HTML links and basic SEO locally without network access."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import posixpath
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://bellsystem35.github.io/-24-BELL-SYSTEM/"
PROJECT_PREFIX = "/-24-BELL-SYSTEM/"
OLD_PHONE = re.compile(r"(?:\+?971[\s\-]*)?0?52[\s\-]*891[\s\-]*3062")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.refs = []
        self.canonical = []
        self.h1 = 0
        self.noindex = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "h1":
            self.h1 += 1
        if tag in {"a", "link", "script", "img", "iframe", "source"}:
            for name in ("href", "src"):
                if a.get(name):
                    self.refs.append((name, a[name]))
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical.append(a.get("href"))
        if tag == "meta" and (a.get("name") or "").lower() == "robots":
            self.noindex |= "noindex" in (a.get("content") or "").lower()


def target_path(current, href):
    parsed = urlsplit(href)
    if parsed.scheme or parsed.netloc:
        return None
    path = unquote(parsed.path)
    if not path:
        return current, unquote(parsed.fragment)
    if path.startswith("/"):
        if not path.startswith(PROJECT_PREFIX):
            raise ValueError("Root-relative URL leaves project: " + href)
        path = path[len(PROJECT_PREFIX):]
        combined = path
    else:
        combined = posixpath.join(posixpath.dirname(current), path)
    is_dir = path.endswith("/") or not posixpath.splitext(path)[1]
    normalized = posixpath.normpath(combined)
    if normalized.startswith("../") or normalized == "..":
        raise ValueError("URL escapes project: " + href)
    if is_dir:
        normalized = posixpath.normpath(posixpath.join(normalized, "index.html"))
    return normalized, unquote(parsed.fragment)


def check():
    html_paths = sorted(p for p in ROOT.rglob("index.html") if ".git" not in p.parts)
    if len(html_paths) != 21:
        print("ERROR: expected 21 index pages, found", len(html_paths))
        return 1
    docs = {}
    for file in html_paths:
        path = file.relative_to(ROOT).as_posix()
        raw = file.read_text(encoding="utf-8")
        parser = Page()
        parser.feed(raw)
        docs[path] = parser
        parser.raw = raw
    problems = []
    checked = 0
    for path, page in docs.items():
        directory = "" if path == "index.html" else posixpath.dirname(path) + "/"
        expected_canonical = BASE + directory
        if page.canonical != [expected_canonical]:
            problems.append(f"{path}: canonical should be {expected_canonical}, got {page.canonical}")
        if page.h1 != 1:
            problems.append(f"{path}: expected one H1, found {page.h1}")
        if page.noindex:
            problems.append(f"{path}: page has noindex")
        if OLD_PHONE.search(page.raw):
            problems.append(f"{path}: old contact phone appears")
        for _, href in page.refs:
            try:
                target = target_path(path, href)
            except ValueError as exc:
                problems.append(f"{path}: {exc}")
                continue
            if target is None:
                continue
            checked += 1
            target_file, fragment = target
            if not (ROOT / target_file).is_file():
                problems.append(f"{path}: missing file {href} -> {target_file}")
            elif fragment and target_file in docs and fragment not in docs[target_file].ids:
                problems.append(f"{path}: missing anchor {href} -> {target_file}#{fragment}")
    print(f"Checked {len(docs)} HTML pages and {checked} local links/assets")
    if problems:
        print("\n".join("ERROR: " + p for p in problems))
        return 1
    print("PASS: canonical, H1, noindex, contact phone, local files and anchors")
    return 0


if __name__ == "__main__":
    sys.exit(check())
