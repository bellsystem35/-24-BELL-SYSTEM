#!/usr/bin/env python3
"""Validate GitHub Pages HTML links and basic SEO locally without network access."""
from html.parser import HTMLParser
from collections import Counter
from datetime import datetime
import json
import xml.etree.ElementTree as ET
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
        self.description = []
        self.city_contacts = {}
        self.h1 = 0
        self.noindex = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and a.get("id") in {"whatsapp-dubai", "whatsapp-sharjah"}:
            self.city_contacts[a["id"]] = a.get("href") or ""
        if tag == "h1":
            self.h1 += 1
        if tag in {"a", "link", "script", "img", "iframe", "source"}:
            for name in ("href", "src"):
                if a.get(name):
                    self.refs.append((name, a[name]))
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical.append(a.get("href"))
        if tag == "meta":
            name = (a.get("name") or "").lower()
            content = (a.get("content") or "").strip()
            if name == "robots":
                self.noindex |= "noindex" in content.lower()
            elif name == "description":
                self.description.append(content)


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



def check_sitemap(docs, problems):
    """Require sitemap URLs to match the current canonical HTML pages."""
    sitemap = ROOT / "sitemap.xml"
    if not sitemap.is_file():
        problems.append("sitemap.xml missing")
        return 0
    try:
        root = ET.parse(sitemap).getroot()
    except ET.ParseError as error:
        problems.append(f"sitemap.xml is invalid XML: {error}")
        return 0
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    if root.tag != ns + "urlset":
        problems.append("sitemap.xml must have a sitemap namespace urlset")
        return 0
    listed = []
    for entry in root.findall(ns + "url"):
        location = entry.findtext(ns + "loc")
        if not location or not location.startswith(BASE):
            problems.append(f"sitemap.xml has invalid URL: {location!r}")
        else:
            listed.append(location)
        lastmod = entry.findtext(ns + "lastmod")
        if lastmod:
            try:
                datetime.fromisoformat(lastmod.replace("Z", "+00:00"))
            except ValueError:
                problems.append(f"sitemap.xml invalid lastmod for {location}: {lastmod}")
    repeated = [url for url, n in Counter(listed).items() if n > 1]
    if repeated:
        problems.append(f"sitemap.xml repeats URL(s): {repeated}")
    expected = {
        BASE + ("" if path == "index.html" else path[:-len("index.html")])
        for path in docs
    }
    actual = set(listed)
    if expected - actual:
        problems.append(f"sitemap.xml missing canonical URL(s): {sorted(expected - actual)}")
    if actual - expected:
        problems.append(f"sitemap.xml has URLs without canonical HTML pages: {sorted(actual - expected)}")
    return len(listed)


def check_jsonld(path, page, problems):
    """Validate syntax and canonical destination of breadcrumb structured data."""
    blocks = re.findall(
        r'<script\b[^>]*\btype=["\']application/ld\+json["\'][^>]*>(.*?)</script\s*>',
        page.raw, flags=re.IGNORECASE | re.DOTALL,
    )
    for block in blocks:
        try:
            objects = json.loads(block)
        except json.JSONDecodeError as error:
            problems.append(f"{path}: invalid JSON-LD: {error}")
            continue
        objects = objects if isinstance(objects, list) else [objects]
        for obj in objects:
            if not isinstance(obj, dict) or obj.get("@type") != "BreadcrumbList":
                continue
            items = obj.get("itemListElement", [])
            if not isinstance(items, list) or len(items) < 2:
                problems.append(f"{path}: BreadcrumbList requires at least two items")
                continue
            positions = [item.get("position") if isinstance(item, dict) else None for item in items]
            if positions != list(range(1, len(items) + 1)):
                problems.append(f"{path}: BreadcrumbList positions must be sequential")
            if not page.canonical or items[-1].get("item") != page.canonical[0]:
                problems.append(f"{path}: final breadcrumb item must equal canonical URL")


def check():
    html_paths = sorted(p for p in ROOT.rglob("index.html") if ".git" not in p.parts)
    if not html_paths:
        print("ERROR: no HTML pages found")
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
    sitemap_urls = check_sitemap(docs, problems)
    checked = 0
    descriptions = {}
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
        if len(page.description) != 1 or not page.description[0]:
            problems.append(f"{path}: expected a single non-empty meta description")
        elif page.description[0] in descriptions:
            problems.append(f"{path}: meta description duplicates {descriptions[page.description[0]]}")
        else:
            descriptions[page.description[0]] = path
        if "dubai" in page.ids and path != "index.html":
            dubai = urlsplit(page.city_contacts.get("whatsapp-dubai", ""))
            sharjah = urlsplit(page.city_contacts.get("whatsapp-sharjah", ""))
            if (dubai.scheme, dubai.hostname) != ("https", "bellsystem35.com") or dubai.path in ("", "/"):
                problems.append(f"{path}: the Dubai CTA must point to an official service page")
            if (sharjah.scheme, sharjah.hostname, sharjah.path) != ("https", "wa.me", "/971559550350"):
                problems.append(f"{path}: the Sharjah CTA must retain the published WhatsApp recipient")
        if path.startswith("insulation-") and "dubai" in page.ids:
            problems.append(f"{path}: insulation guides must serve Sharjah only")
        for _, href in page.refs:
            if href.startswith("https://wa.me/971559550350") and "دبي" in unquote(href):
                problems.append(f"{path}: a Dubai message uses the Sharjah WhatsApp recipient")
        if re.search(r'<a\b[^>]*href=["\']https://wa\.me/971559550350[^"\']*["\'][^>]*>\s*واتساب دبي\s*</a>',
                     page.raw, flags=re.IGNORECASE):
            problems.append(f"{path}: a Dubai WhatsApp CTA uses the Sharjah recipient")
        check_jsonld(path, page, problems)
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
    print(f"Checked {len(docs)} HTML pages, {sitemap_urls} sitemap URLs and {checked} local links/assets")
    if problems:
        print("\n".join("ERROR: " + p for p in problems))
        return 1
    print("PASS: sitemap, canonical, descriptions, H1, noindex, JSON-LD, contact routing, local files and anchors")
    return 0


if __name__ == "__main__":
    sys.exit(check())
