#!/usr/bin/env python3
"""Read-only audit of BELL SYSTEM's public Blogger pages.

Reports HTTP availability and SEO signals. It does not access Search Console,
determine whether Google has indexed a URL, or edit Blogger.
"""
import csv
from collections import Counter
from datetime import datetime, timezone
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
import xml.etree.ElementTree as ET

BLOG = "https://bellsystem-sharjah.blogspot.com"
SITEMAPS = [BLOG + "/sitemap.xml", BLOG + "/sitemap-pages.xml"]
KNOWN = [
    BLOG + "/",
    # Prioritize contact details potentially stale in archived search snippets.
    # Fetch current HTML on the existing weekly schedule; snippets are not proof.
    BLOG + "/2026/06/blog-post_51.html",
    BLOG + "/2026/05/bell-system.html",
    BLOG + "/2026/11/blog-post_440.html",
    BLOG + "/2026/11/blog-post_889.html",
    BLOG + "/2026/11/blog-post_273.html",
    BLOG + "/2026/11/blog-post_307.html",
    BLOG + "/2026/05/bell-system_01369603612.html",
    BLOG + "/2026/05/bell-system_0692234832.html",
]
UA = "BELL-SYSTEM-Public-SEO-Audit/1.0"
APPROVED_PHONE = "0559550350"
LEGACY_PHONE = "0528913062"
UAE_MOBILE = re.compile(r"(?<![0-9])(?:\+?971[\s.()-]*|0[\s.()-]*)5(?:[\s.()-]*[0-9]){8}(?![0-9])")


def mobile_numbers(value):
    """Normalize UAE mobile numbers in visible text and contact-action URLs."""
    for match in UAE_MOBILE.finditer(value):
        digits = re.sub(r"[^0-9]", "", match.group(0))
        yield "0" + digits[3:] if digits.startswith("971") else digits


def contact_action_numbers(href):
    """Extract only the dialed phone/WhatsApp recipient, not message text."""
    value = href.strip()
    if value.lower().startswith("tel:"):
        return list(mobile_numbers(value[4:]))
    parts = urlsplit(value)
    host = (parts.hostname or "").lower()
    if host in ("wa.me", "www.wa.me"):
        return list(mobile_numbers(parts.path))
    if host in ("api.whatsapp.com", "web.whatsapp.com", "www.whatsapp.com"):
        return list(mobile_numbers(" ".join(parse_qs(parts.query).get("phone", []))))
    if parts.scheme.lower() == "whatsapp" and parts.netloc.lower() in ("send", ""):
        return list(mobile_numbers(" ".join(parse_qs(parts.query).get("phone", []))))
    return []


OUTPUT = Path("blogger-public-audit.csv")
MAX_PAGES = 16  # Sample weekly instead of repeatedly crawling every article.
STOP_AFTER_RATE_LIMITS = 2  # Do not keep making requests when Blogger returns HTTP 429.


def is_google_sorry_url(url):
    """Recognize Google's throttle challenge, not a Blogger page redirect."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    return (parts.scheme in ("http", "https")
            and (host == "google.com" or host.endswith(".google.com"))
            and (parts.path == "/sorry" or parts.path.startswith("/sorry/")))


def request(url):
    req = Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xml,text/xml,*/*"}, method="GET")
    try:
        with urlopen(req, timeout=14) as res:
            final = res.geturl()
            if is_google_sorry_url(final):
                # A challenge can return HTTP 200; do not parse it as Blogger HTML.
                # Strip Google challenge query parameters from public audit logs.
                return 429, "", "https://www.google.com/sorry/", ""
            raw = res.read(600_000)
            encoding = res.headers.get_content_charset() or "utf-8"
            return res.status, raw.decode(encoding, errors="replace"), final, res.headers.get("X-Robots-Tag", "")
    except HTTPError as exc:
        if is_google_sorry_url(exc.geturl()):
            return 429, "", "https://www.google.com/sorry/", ""
        return exc.code, "", exc.geturl(), exc.headers.get("X-Robots-Tag", "")
    except (URLError, TimeoutError, OSError) as exc:
        return None, "", str(exc)[:100], ""


def local_url(url):
    parts = urlsplit(url)
    return parts.hostname == "bellsystem-sharjah.blogspot.com" and parts.scheme == "https"


def parse_sitemap(xml_text):
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return [], [], False
    kind = root.tag.rsplit("}", 1)[-1]
    children = []
    for el in root:
        if kind == "urlset" and el.tag.rsplit("}", 1)[-1] == "url":
            loc = next((x.text for x in el if x.tag.rsplit("}", 1)[-1] == "loc"), None)
            if loc:
                children.append(loc)
        if kind == "sitemapindex" and el.tag.rsplit("}", 1)[-1] == "sitemap":
            loc = next((x.text for x in el if x.tag.rsplit("}", 1)[-1] == "loc"), None)
            if loc:
                children.append(loc)
    return (children, [], True) if kind == "urlset" else ([], children, kind == "sitemapindex")


class Signals(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.in_title = False
        self.canonicals = []
        self.meta_robots = []
        self.description = ""
        self.h1_count = 0
        self.h1_parts = []
        self.in_h1 = False
        self.image_count = 0
        self.images_without_alt = 0
        self.links_official = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.h1_count += 1
            self.h1_parts.append("")
            self.in_h1 = True
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonicals.append(a.get("href") or "")
        if tag == "meta":
            name = (a.get("name") or "").lower()
            if name in ("robots", "googlebot"):
                self.meta_robots.append(a.get("content") or "")
            if name == "description":
                self.description = a.get("content") or ""
        if tag == "img":
            self.image_count += 1
            if not (a.get("alt") or "").strip():
                self.images_without_alt += 1
        if tag == "a":
            target = urlsplit(a.get("href") or "")
            if target.scheme.lower() in ("https", "http") and (
                target.hostname or ""
            ).lower() in ("bellsystem35.com", "www.bellsystem35.com"):
                self.links_official += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "h1":
            self.in_h1 = False

    def handle_data(self, value):
        if self.in_title:
            self.title += value
        if self.in_h1 and self.h1_parts:
            self.h1_parts[-1] += value


class PostBodyLinks(HTMLParser):
    """Count links inside Blogger post-body separately from theme navigation.

    Uses nested div depth so header/footer/sidebar links are never presented
    as contextual links. A missing post-body marker is reported as unknown.
    """
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.div_depth = 0
        self.post_depth = None
        self.detected = False
        self.count = 0
        self.destinations = set()
        self.nofollow_count = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            self.div_depth += 1
            classes = (attrs.get("class") or "").split()
            itemprops = (attrs.get("itemprop") or "").split()
            if self.post_depth is None and (
                "post-body" in classes or "articleBody" in itemprops
            ):
                self.post_depth = self.div_depth
                self.detected = True
        if tag != "a" or self.post_depth is None:
            return
        href = attrs.get("href") or ""
        parsed = urlsplit(href)
        if parsed.scheme.lower() not in ("http", "https") or (
            parsed.hostname or ""
        ).lower() not in ("bellsystem35.com", "www.bellsystem35.com"):
            return
        self.count += 1
        self.destinations.add(parsed.scheme + "://" + parsed.hostname
                              + parsed.path.rstrip("/"))
        rel = (attrs.get("rel") or "").lower().split()
        if "nofollow" in rel or "sponsored" in rel:
            self.nofollow_count += 1

    def handle_endtag(self, tag):
        if tag == "div":
            if self.post_depth == self.div_depth:
                self.post_depth = None
            self.div_depth = max(0, self.div_depth - 1)


class ContactSignals(HTMLParser):
    """Flag legacy contact details without changing anything on Blogger."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.legacy_text_mentions = 0
        self.legacy_action_links = 0
        self.approved_action_links = 0
        self.ignored = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.ignored += 1
        if tag != "a":
            return
        href = dict(attrs).get("href") or ""
        recipients = set(contact_action_numbers(href))
        self.legacy_action_links += LEGACY_PHONE in recipients
        self.approved_action_links += APPROVED_PHONE in recipients

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.ignored = max(0, self.ignored - 1)

    def handle_data(self, value):
        if self.ignored == 0:
            self.legacy_text_mentions += sum(
                number == LEGACY_PHONE for number in mobile_numbers(value)
            )


def main():
    robots_status, robots_text, _, _ = request(BLOG + "/robots.txt")
    rp = None
    if robots_status == 200:
        rp = RobotFileParser()
        rp.parse(robots_text.splitlines())

    discovered = []
    map_report = []
    extra_sitemaps = []
    # A 429 at robots.txt or a sitemap means stop all subsequent network
    # requests, not only article requests. Keep a valid deferred report.
    preflight_throttled = robots_status == 429
    for url in SITEMAPS:
        if preflight_throttled:
            map_report.append((url, "deferred-429", 0, False))
            continue
        status, body, final, _ = request(url)
        urls, children, valid = parse_sitemap(body) if status == 200 else ([], [], False)
        map_report.append((url, status, len(urls), valid))
        discovered.extend(u for u in urls if local_url(u))
        extra_sitemaps.extend(u for u in children if local_url(u))
        if status == 429:
            preflight_throttled = True
    for url in extra_sitemaps[:5]:
        if preflight_throttled:
            map_report.append((url, "deferred-429", 0, False))
            continue
        status, body, _, _ = request(url)
        urls, _, valid = parse_sitemap(body) if status == 200 else ([], [], False)
        map_report.append((url, status, len(urls), valid))
        discovered.extend(u for u in urls if local_url(u))
        if status == 429:
            preflight_throttled = True

    # Always inspect a few important articles, and rotate the remaining
    # sitemap URLs between weeks. The full sitemap counts are still recorded.
    rotating = [u for u in dict.fromkeys(discovered)
                if ("/2026/" in u or "/p/" in u) and u not in KNOWN]
    room = max(0, MAX_PAGES - len(KNOWN))
    week = datetime.now(timezone.utc).isocalendar().week
    offset = ((week - 1) * room) % len(rotating) if rotating else 0
    selected = (rotating[offset:] + rotating[:offset])[:room]
    urls = list(dict.fromkeys(KNOWN + selected))[:MAX_PAGES]
    records = []
    rate_limits = STOP_AFTER_RATE_LIMITS if preflight_throttled else 0
    for i, url in enumerate(urls):
        if rate_limits >= STOP_AFTER_RATE_LIMITS:
            records.append({
                "url": url, "http": "deferred-429",
                "title": "", "canonical": "", "robots": "", "description": "",
                "h1": "", "h1_texts": "", "secondary_h1": "",
                "official_links": "", "post_body_detected": "",
                "contextual_official_links": "", "contextual_unique_destinations": "",
                "contextual_nofollow_or_sponsored": "", "images_missing_alt": "",
                "note": ("Skipped after preflight HTTP 429; no article was fetched"
                         if preflight_throttled else
                         "Skipped after repeated article HTTP 429; do not classify as missing"),
            })
            continue
        if rp is not None and not rp.can_fetch(UA, url):
            records.append({"url": url, "http": "robots-disallowed", "title": "", "canonical": "", "robots": "", "description": "", "h1": "", "h1_texts": "", "secondary_h1": "", "official_links": "",
                "post_body_detected": "", "contextual_official_links": "",
                "contextual_unique_destinations": "", "contextual_nofollow_or_sponsored": "",
                "images_missing_alt": "", "note": "Crawler access disallowed for audit UA"})
            continue
        status, content, final, xrobots = request(url)
        s = Signals()
        body_links = PostBodyLinks()
        contacts = ContactSignals()
        if status == 200:
            try:
                s.feed(content)
                body_links.feed(content)
                contacts.feed(content)
            except Exception:
                pass
        robots = "; ".join(s.meta_robots + ([xrobots] if xrobots else []))
        canonical = "; ".join(s.canonicals)
        note = []
        if status in (403, 429) or status is None:
            note.append("Inconclusive / possibly blocked")
        if status == 429:
            rate_limits += 1
        if status in (404, 410):
            note.append("Missing at audit time; check prior URL and equivalent replacement")
        if status == 200 and not canonical:
            note.append("No canonical detected in fetched HTML")
        if status == 200 and "noindex" in robots.lower():
            note.append("Noindex detected")
        if status == 200 and final != url:
            note.append("Redirected to " + final)
        if status == 200 and (contacts.legacy_text_mentions or contacts.legacy_action_links):
            note.append("Legacy 052 891 3062 phone: verify Blogger text and contact links")
        records.append({"url": url, "http": status or "network-error", "title": s.title.strip()[:150],
                        "canonical": canonical, "robots": robots, "description": s.description[:180],
                        "h1": s.h1_count if status == 200 else "",
                        "h1_texts": " | ".join(" ".join(part.split())[:160] for part in s.h1_parts) if status == 200 else "",
                        "secondary_h1": " ".join(s.h1_parts[1].split())[:160] if status == 200 and len(s.h1_parts) > 1 else "",
                        "official_links": s.links_official if status == 200 else "",
                        "post_body_detected": "yes" if body_links.detected else "no" if status == 200 else "",
                        "contextual_official_links": body_links.count if status == 200 and body_links.detected else "",
                        "contextual_unique_destinations": len(body_links.destinations) if status == 200 and body_links.detected else "",
                        "contextual_nofollow_or_sponsored": body_links.nofollow_count if status == 200 and body_links.detected else "",
                        "images_missing_alt": s.images_without_alt if status == 200 else "",
                        "legacy_phone_text": contacts.legacy_text_mentions if status == 200 else "",
                        "legacy_phone_actions": contacts.legacy_action_links if status == 200 else "",
                        "approved_phone_actions": contacts.approved_action_links if status == 200 else "",
                        "note": "; ".join(note)})
        if i < len(urls) - 1:
            # Respect Blogger resources; rate limits are inconclusive, not missing pages.
            time.sleep(2.5 if status != 429 else 6.0)

    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["url", "http", "title", "canonical", "robots", "description", "h1", "h1_texts", "secondary_h1", "official_links", "post_body_detected", "contextual_official_links", "contextual_unique_destinations", "contextual_nofollow_or_sponsored", "images_missing_alt", "legacy_phone_text", "legacy_phone_actions", "approved_phone_actions", "note"])
        writer.writeheader()
        writer.writerows(records)

    counts = Counter(str(r["http"]) for r in records)
    html_ok = [r for r in records if r["http"] == 200]
    self_canonical = sum(r["canonical"] == r["url"] for r in html_ok)
    multiple_h1 = sum(int(r["h1"] or 0) > 1 for r in html_ok)
    explicit_noindex = sum("noindex" in r["robots"].lower() for r in html_ok)
    official_links = sum(int(r["official_links"] or 0) for r in html_ok)
    legacy_phone_pages = [r for r in html_ok if int(r.get("legacy_phone_text") or 0)
                          or int(r.get("legacy_phone_actions") or 0)]
    legacy_phone_actions = sum(int(r.get("legacy_phone_actions") or 0) for r in html_ok)
    approved_phone_actions = sum(int(r.get("approved_phone_actions") or 0) for r in html_ok)
    contextual_pages = [r for r in html_ok if r.get("post_body_detected") == "yes"]
    contextual_links = sum(int(r["contextual_official_links"]) for r in contextual_pages)
    repeated_heading = Counter(r.get("secondary_h1", "") for r in html_ok if r.get("secondary_h1")).most_common(1)
    repeated_theme_note = (f"Most common secondary H1: {repeated_heading[0][0]} "
                           f"({repeated_heading[0][1]}/{len(html_ok)} HTTP 200 pages).") if repeated_heading else "No secondary H1 captured."
    summary = ["## Public Blogger SEO audit (read-only)", "",
        "This audits public HTML signals only; it is **not** a Google indexing report.",
        "A redirect to google.com/sorry counts as inconclusive throttling, even if the challenge returns HTTP 200.",
        f"Crawl budget: up to {MAX_PAGES} URLs per run, rotating via sitemap weekly. "
        f"Stop immediately if robots.txt or a sitemap returns HTTP 429, or "
        f"after {STOP_AFTER_RATE_LIMITS} article HTTP 429 responses.",
        f"Preflight rate limited: {'yes; article probes deferred' if preflight_throttled else 'no'}.",
        f"Robots.txt GET: {robots_status} (an inconclusive 404 here is not proof of Google blocking).",
        "", "| Sitemap | HTTP | URLs | Valid XML |", "|---|---:|---:|---|"]
    for u, status, count, valid in map_report:
        summary.append(f"| {u} | {status} | {count} | {'yes' if valid else 'unverified'} |")
    summary.extend(["", f"Checked {len(records)} URLs. HTTP statuses: {dict(counts)}.",
                    f"Self-canonical: {self_canonical}/{len(html_ok)} successfully fetched pages.",
                    f"Explicit noindex: {explicit_noindex}.",
                    f"Pages with more than one H1: {multiple_h1}/{len(html_ok)}. This may be a theme layout pattern, not proof of failed indexing.",
                    repeated_theme_note,
                    f"All official-site links in fetched HTML: {official_links} (includes header and footer).",
                    f"Official-site links in post body: {contextual_links} across {len(contextual_pages)} pages with a detected post-body container.",
                    "If the post-body marker is absent, body-link counts are unknown, not zero.",
                    f"Pages mentioning legacy 052 891 3062: {len(legacy_phone_pages)}; "
                    f"legacy tel/WhatsApp actions: {legacy_phone_actions}; "
                    f"approved 055 955 0350 actions: {approved_phone_actions}.",
                    "Phone mismatch is a CMS review item; the audit does not change phone numbers.",
                    "", "| URL | HTTP | Canonical | Noindex | All official links | Links in post body | Old phone text/actions | Note |",
                    "|---|---|---|---|---:|---:|---|---|"])
    for row in records:
        short = row["url"].replace(BLOG, "")
        summary.append(f"| {short} | {row['http']} | {'yes' if row['canonical'] else 'no'} | {'yes' if 'noindex' in row['robots'].lower() else 'no'} | {row['official_links']} | {row.get('contextual_official_links', '')} | {row.get('legacy_phone_text', '')}/{row.get('legacy_phone_actions', '')} | {row['note']} |")
    report = "\n".join(summary) + "\n"
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(report)
    print(f"robots={robots_status}, sitemaps={map_report}, checked={len(records)}, statuses={dict(counts)}")
    for row in records:
        if row["note"]:
            print(row["http"], row["url"], row["note"])
    return 0  # Inconclusive HTTP responses should not break Pages deployments.


if __name__ == "__main__":
    raise SystemExit(main())
