# SEO baseline — 2026-12-01

## Scope and sources
This is a dated measurement baseline, **not proof of Google indexing, backlink attribution, or new deployments**.

- Public site: https://bellsystem35.com/
- Blogger: https://bellsystem-sharjah.blogspot.com/
- GitHub Pages: https://bellsystem35.github.io/-24-BELL-SYSTEM/
- Primary evidence: Google Search Console URL Inspection and Search Performance via the connected OpenSEO project for Blogger, retrieved on 2026-12-01.
- Performance window (Google Search Console Pacific dates): **2026-08-28 through 2026-11-28**, finalized data, dimension `page`.

## Blogger search performance
| Page | Impressions | Clicks | CTR | Average position |
| --- | ---: | ---: | ---: | ---: |
| /2026/10/washer-water-bathroom-floor-drain.html | 3 | 0 | 0% | 7.3 |
| /2026/10/water-pooling-clean-floor-drain.html | 3 | 0 | 0% | 7.7 |
| **Total returned** | **6** | **0** | **0%** | — |

Search Performance returned exactly two page rows and no query rows for this window. This does **not** imply that Blogger has only two published or indexed pages: low-volume query data can be omitted, and Search Performance is not an index coverage inventory.

## URL Inspection snapshots
| Blogger path | Latest reported crawl (UTC) | Coverage | Google canonical |
| --- | --- | --- | --- |
| /2026/06/blog-post_51.html | 2026-09-21 07:59:12 | Crawled — currently not indexed | Self |
| /2026/05/bell-system.html | 2026-11-02 06:28:18 | Crawled — currently not indexed | Self |
| /2026/10/washer-water-bathroom-floor-drain.html | 2026-10-28 18:50:34 | Crawled — currently not indexed | Self |
| /2026/10/water-pooling-clean-floor-drain.html | 2026-10-29 16:34:33 | Crawled — currently not indexed | Self |

For all four inspections: robots.txt **ALLOWED**, indexing **INDEXING_ALLOWED**, and last reported page fetch **SUCCESSFUL**. This is historical Google data, not a live fetch. Performance impressions and inspection coverage are different measurements and may reflect different periods/systems.

## GitHub Pages check
- Current repository `sitemap.xml` lists **21 URLs**, including the landing page and services directory.
- Current repository `robots.txt` permits crawlers and references that sitemap.
- The connected Search Console account showed `sc-domain:bellsystem35.com` and `https://bellsystem-sharjah.blogspot.com/`; no GitHub Pages property was visible in that connected account. It may exist elsewhere.
- **Do not claim the 21 URLs are indexed.** The required next measurement is a verified URL-prefix property for `https://bellsystem35.github.io/-24-BELL-SYSTEM/`; see [issue #47](https://github.com/bellsystem35/-24-BELL-SYSTEM/issues/47).

## Backlink measurement caveat
The backlink report was **not available** because the OpenSEO organization lacked credits at the time of request. Do not convert the presence of links in Blogger HTML into a claim of recognized backlinks or search ranking improvement. `scripts/audit_blogger.py` separately counts `official_links` (whole HTML including template) and `contextual_official_links` (detected post body); only compare contextual counts from a successful run with a detected post body.

## Actionable follow-up and acceptance criteria
1. **Blogger**: review currently published page HTML for the former phone on the two identified URLs and the shared template before editing. Historical snippets are not proof of current HTML. See [issue #43](https://github.com/bellsystem35/-24-BELL-SYSTEM/issues/43).
2. **Blogger structure**: inspect the Header1 theme markup after backing up the XML; repeated H1 is not in itself a Google penalty. See [issue #50](https://github.com/bellsystem35/-24-BELL-SYSTEM/issues/50).
3. **GitHub property**: verify ownership in Google Search Console, submit the existing sitemap, and capture indexing/last-crawl data for representative guide URLs. See [issue #47](https://github.com/bellsystem35/-24-BELL-SYSTEM/issues/47).
4. **Repeatable comparison**: after future crawls, capture a **new** finalized 3-month Search Performance window, record exact dates and page rows, and compare impressions, clicks, and inspected URL statuses separately. Do not attribute a change to backlinks without additional evidence.
5. **Keep scope**: water/thermal insulation remains Sharjah-only; service guides may cover Sharjah and Dubai as specified. Do not change contact numbers for Dubai/Al Nahrayn without verifying business ownership first.

No Blogger, WordPress, Search Console or published service-page settings were changed by this baseline.
