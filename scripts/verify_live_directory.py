#!/usr/bin/env python3
"""Read-only GitHub Pages deployment check. Network errors are inconclusive."""
import sys
from pathlib import Path
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://bellsystem35.github.io/-24-BELL-SYSTEM/"

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items = []
        self.active = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.active = {"href": dict(attrs).get("href", ""), "text": ""}

    def handle_data(self, value):
        if self.active is not None:
            self.active["text"] += value

    def handle_endtag(self, tag):
        if tag == "a" and self.active is not None:
            self.items.append(self.active)
            self.active = None


def verify(html, script):
    parser = Links()
    parser.feed(html)
    sharjah = [a for a in parser.items if a["href"] == "tel:+971559550350"]
    dubai = [a for a in parser.items if "دبي" in a["text"]]
    problems = []
    if len(sharjah) < 4 or any("الشارقة" not in a["text"] for a in sharjah):
        problems.append("Sharjah phone links are missing labels")
    if sum(a["href"] == "https://bellsystem35.com/al-nahrayn/" for a in dubai) < 3:
        problems.append("Dubai business page contact links are missing")
    if any("wa.me/971559550350" in a["href"] for a in dubai):
        problems.append("Dubai CTA still uses Sharjah WhatsApp recipient")
    if "if (citySelect.value === 'dubai')" not in script or "https://bellsystem35.com/al-nahrayn/" not in script:
        problems.append("Dubai request-form guard is missing")
    return problems



def sitemap_urls(xml_text):
    """Return project URL set, or fail on malformed/duplicate/off-project entries."""
    root = ET.fromstring(xml_text)
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    if root.tag != ns + "urlset":
        raise ValueError("Sitemap root is not a namespaced urlset")
    urls = []
    for entry in root.findall(ns + "url"):
        loc = entry.findtext(ns + "loc")
        if not loc or not loc.startswith(BASE):
            raise ValueError("Sitemap has an off-project or empty URL")
        urls.append(loc)
    if not urls or len(urls) != len(set(urls)):
        raise ValueError("Sitemap is empty or contains duplicate URLs")
    return set(urls)


def verify_sitemap(published_xml, repository_xml):
    """Check live sitemap parity; this does not measure Google indexing."""
    try:
        live = sitemap_urls(published_xml)
        expected = sitemap_urls(repository_xml)
    except ET.ParseError as error:
        return [f"Published or repository sitemap XML is invalid: {error}"]
    except ValueError as error:
        return [str(error)]
    if live != expected:
        return [f"Published sitemap differs: {len(expected - live)} missing, {len(live - expected)} unexpected URL(s)"]
    return []


def fetch(path):
    request = Request(BASE + path, headers={"User-Agent": "BELL-SYSTEM-Live-Pages-Check/1.0",
                                            "Cache-Control": "no-cache"})
    with urlopen(request, timeout=15) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}")
        return response.read(450000).decode("utf-8", "replace")


def main():
    try:
        html, script = fetch("services/"), fetch("assets/service-request.js")
        published_sitemap = fetch("sitemap.xml")
    except (HTTPError, URLError, TimeoutError, OSError, RuntimeError) as error:
        print(f"INCONCLUSIVE: live GitHub Pages could not be fetched: {error}")
        return 2
    problems = verify(html, script)
    repository_sitemap = (Path(__file__).resolve().parent.parent / "sitemap.xml").read_text(encoding="utf-8")
    problems.extend(verify_sitemap(published_sitemap, repository_sitemap))
    if problems:
        for problem in problems:
            print("MISMATCH: " + problem)
        return 1
    print("PASS: live directory contact routing and published sitemap match repository")
    print("This does not verify Google indexing or backlink attribution.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
