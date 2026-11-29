#!/usr/bin/env python3
"""Read-only SEO/GEO sample check of one website. Standard library only.

Usage: python3 check_site.py https://example.com [--max-pages 25] [--out report.json]
Sends requests only to the checked site. Prints JSON.
"""
import argparse
import gzip
import ipaddress
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin, urlsplit

UA = "site-checker/0.1.1 (read-only site check)"
MAX_BYTES = 2_000_000
DELAY = 0.5
SEARCH_BOTS = ["Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User",
               "Claude-SearchBot", "Claude-User", "PerplexityBot"]
TRAINING_BOTS = ["GPTBot", "ClaudeBot", "Google-Extended", "CCBot"]
LOW_PRIORITY = re.compile(r"/(privacy|terms|consent|cookies?|legal|login|signin|signup|cart|checkout)([-_/]|$)", re.I)
SKIP_EXT = re.compile(r"\.(pdf|jpe?g|png|gif|svg|webp|zip|mp4|mp3|css|js|json|xml|ico|woff2?)$", re.I)


def site_key(url):
    host = (urlsplit(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def require_public(url):
    """Refuse non-web schemes and local or private network addresses."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("only http(s) addresses are checked")
    for info in socket.getaddrinfo(parts.hostname, None):
        if not ipaddress.ip_address(info[4][0].split("%")[0]).is_global:
            raise ValueError("refusing a local or private network address")


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require_public(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(SafeRedirect)


def decode(raw, charset):
    if not charset:
        found = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", raw[:4096], re.I)
        charset = found.group(1).decode() if found else "utf-8"
    try:
        return raw.decode(charset, "replace")
    except LookupError:
        return raw.decode("utf-8", "replace")


def fetch(url):
    out = {"url": url, "status": None, "final_url": url, "type": "", "headers": {}, "body": "", "error": None}
    try:
        require_public(url)
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
        with OPENER.open(req, timeout=15) as res:
            raw = res.read(MAX_BYTES)
            if res.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)[:MAX_BYTES]
            out.update(status=res.status, final_url=res.geturl(),
                       type=res.headers.get_content_type(),
                       headers={k.lower(): v for k, v in res.headers.items()},
                       body=decode(raw, res.headers.get_content_charset()))
    except urllib.error.HTTPError as e:
        out.update(status=e.code, error=f"HTTP {e.code}")
    except Exception as e:  # report every failure instead of stopping
        out["error"] = f"{type(e).__name__}: {e}"
    time.sleep(DELAY)
    return out


class Page(HTMLParser):
    VOID_TEXT = {"script", "style", "noscript", "template", "svg"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.h1, self.h2, self.text, self.links = "", [], [], [], []
        self.meta, self.canonical, self.lang, self.hreflang = {}, [], "", []
        self.jsonld_raw, self.images, self.images_no_alt = [], 0, 0
        self.scripts = 0
        self._stack, self._buf, self._skip, self._ld = [], [], 0, False

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang", "")
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link":
            rel = a.get("rel", "").lower().split()
            if "canonical" in rel:
                self.canonical.append(a.get("href", ""))
            if "alternate" in rel and a.get("hreflang"):
                self.hreflang.append(a["hreflang"])
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "img":
            self.images += 1
            if "alt" not in a:
                self.images_no_alt += 1
        elif tag == "script":
            self.scripts += 1
            self._ld = a.get("type", "").lower() == "application/ld+json"
            if self._ld:
                self.jsonld_raw.append("")
        if tag in self.VOID_TEXT:
            self._skip += 1
        if tag in ("title", "h1", "h2"):
            self._stack.append(tag)
            self._buf = []

    def handle_endtag(self, tag):
        if tag in self.VOID_TEXT:
            self._skip = max(0, self._skip - 1)
        if tag == "script":
            self._ld = False
        if self._stack and tag == self._stack[-1]:
            self._stack.pop()
            value = " ".join("".join(self._buf).split())
            if tag == "title":
                self.title = self.title or value
            else:
                getattr(self, tag).append(value)

    def handle_data(self, data):
        if self._ld:
            self.jsonld_raw[-1] += data
            return
        if self._stack and (not self._skip or self._stack[-1] == "title"):
            self._buf.append(data)
        if not self._skip and "title" not in self._stack:
            self.text.append(data)


def jsonld_types(blocks):
    types, broken = set(), 0

    def walk(node):
        if isinstance(node, dict):
            t = node.get("@type")
            for item in t if isinstance(t, list) else [t]:
                if isinstance(item, str):
                    types.add(item)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for block in blocks:
        try:
            walk(json.loads(block))
        except ValueError:
            broken += 1
    return sorted(types), broken


def analyse(res):
    p = Page()
    p.feed(res["body"])
    text = " ".join(" ".join(p.text).split())
    types, broken = jsonld_types(p.jsonld_raw)
    robots = (p.meta.get("robots", "") + " " + res["headers"].get("x-robots-tag", "")).lower()
    info = {
        "url": res["url"], "final_url": res["final_url"], "status": res["status"],
        "title": p.title, "title_length": len(p.title),
        "description": p.meta.get("description", ""),
        "description_length": len(p.meta.get("description", "")),
        "h1": p.h1, "h2": p.h2[:15],
        "canonical": [urljoin(res["final_url"], c) for c in p.canonical],
        "noindex": "noindex" in robots,
        "lang": p.lang, "hreflang": p.hreflang,
        "viewport": bool(p.meta.get("viewport")),
        "og_title": bool(p.meta.get("og:title")), "og_image": bool(p.meta.get("og:image")),
        "jsonld_types": types, "jsonld_broken": broken,
        "words_in_raw_html": len(text.split()),
        "likely_client_rendered": len(text.split()) < 80 and p.scripts > 0,
        "images": p.images, "images_without_alt": p.images_no_alt,
        "text_start": text[:600],
    }
    return info, p.links


def sitemap_urls(candidates, home):
    found, seen, queue, status = [], set(), list(candidates), []
    while queue and len(seen) < 5:
        url = queue.pop(0)
        if url in seen or site_key(url) != site_key(home):
            continue
        seen.add(url)
        res = fetch(url)
        entry = {"url": url, "status": res["status"], "valid": False}
        status.append(entry)
        if res["status"] != 200 or "<!DOCTYPE" in res["body"][:500].upper():
            continue
        try:
            root = ET.fromstring(res["body"].strip().encode())
        except ET.ParseError:
            continue
        kind = root.tag.split("}")[-1]
        if kind not in ("urlset", "sitemapindex"):
            continue
        entry["valid"] = True
        locs = [e.text.strip() for e in root.iter() if e.tag.split("}")[-1] == "loc" and e.text]
        (queue if kind == "sitemapindex" else found).extend(locs)
    return found, status


def duplicates(pages, field):
    groups = {}
    for p in pages:
        value = p[field][0] if isinstance(p[field], list) and p[field] else p[field]
        if value:
            groups.setdefault(value, []).append(p["url"])
    return [{"value": k, "pages": v} for k, v in groups.items() if len(v) > 1]


def find_issues(report):
    issues = []

    def add(kind, page, detail=""):
        issues.append({"issue": kind, "page": page, "detail": detail})

    site = report["site"]
    if site["robots_txt"]["status"] != 200:
        add("no_robots_txt", site["robots_txt"]["url"], str(site["robots_txt"]["status"]))
    if not any(s["valid"] for s in site["sitemaps"]):
        add("no_valid_sitemap", site["start_url"])
    for bot in site["blocked_search_bots"]:
        add("search_bot_blocked_on_homepage", site["start_url"], bot)
    if not site["llms_txt"]["found"]:
        add("no_llms_txt_optional", site["llms_txt"]["url"])
    for f in report["failed"]:
        add("page_not_reachable", f["url"], f["error"])
    for p in report["pages"]:
        url = p["url"]
        if p["noindex"]:
            add("noindex", url)
        if not p["title"]:
            add("missing_title_in_raw_html", url)
        elif p["title_length"] > 65:
            add("long_title", url, str(p["title_length"]))
        if not p["description"]:
            add("missing_description_in_raw_html", url)
        if not p["h1"]:
            add("missing_h1_in_raw_html", url)
        elif len(p["h1"]) > 1:
            add("several_h1", url, str(len(p["h1"])))
        if not p["canonical"]:
            add("missing_canonical", url)
        elif p["canonical"][0].rstrip("/") != p["final_url"].rstrip("/"):
            add("canonical_points_elsewhere", url, p["canonical"][0])
        if not p["lang"]:
            add("missing_lang", url)
        if not p["viewport"]:
            add("missing_viewport", url)
        if p["jsonld_broken"]:
            add("broken_structured_data", url, str(p["jsonld_broken"]))
        if not p["jsonld_types"]:
            add("no_structured_data_in_raw_html", url)
        if p["likely_client_rendered"]:
            add("little_text_without_javascript", url, f'{p["words_in_raw_html"]} words')
        if p["images_without_alt"]:
            add("images_without_alt", url, f'{p["images_without_alt"]} of {p["images"]}')
    for field in ("title", "description"):
        for d in report["duplicates"][field]:
            add(f"duplicate_{field}", ", ".join(d["pages"]), d["value"])
    return issues


def run(start, max_pages):
    if "://" not in start:
        start = "https://" + start
    home = fetch(start)
    if home["status"] != 200:
        return {"error": f"Could not read {start}: {home['error'] or home['status']}"}
    start = home["final_url"]
    origin = "{0.scheme}://{0.netloc}".format(urlsplit(start))

    robots = fetch(origin + "/robots.txt")
    rp = urllib.robotparser.RobotFileParser()
    has_robots = robots["status"] == 200 and "<html" not in robots["body"][:500].lower()
    rp.parse(robots["body"].splitlines() if has_robots else [])
    if has_robots and not rp.can_fetch(UA, start):
        return {"error": "robots.txt does not allow this check. Stopped."}
    declared = (rp.site_maps() or []) if has_robots else []

    urls, sitemaps = sitemap_urls(declared or [origin + "/sitemap.xml"], start)
    llms = fetch(origin + "/llms.txt")

    first, links = analyse(home)
    pages, failed = [first], []
    queue, seen = [], {start.rstrip("/")}
    for link in [urljoin(start, h) for h in links] + urls:
        link = urldefrag(link)[0]
        if (link.startswith(("http://", "https://")) and site_key(link) == site_key(start)
                and not urlsplit(link).query and not SKIP_EXT.search(urlsplit(link).path)
                and link.rstrip("/") not in seen):
            seen.add(link.rstrip("/"))
            queue.append(link)

    queue.sort(key=lambda u: bool(LOW_PRIORITY.search(urlsplit(u).path)))  # legal and account pages last

    skipped = []
    for link in queue:
        if len(pages) + len(failed) > max_pages:
            break
        if has_robots and not rp.can_fetch(UA, link):
            skipped.append(link)
            continue
        res = fetch(link)
        if res["status"] != 200:
            failed.append({"url": link, "error": res["error"] or str(res["status"])})
        elif site_key(res["final_url"]) == site_key(start) and res["type"] == "text/html":
            pages.append(analyse(res)[0])

    report = {
        "checked_on": date.today().isoformat(),
        "site": {
            "start_url": start,
            "robots_txt": {"url": origin + "/robots.txt", "status": robots["status"] if has_robots else
                           (robots["status"] if robots["status"] != 200 else "not a robots file")},
            "blocked_search_bots": [b for b in SEARCH_BOTS if has_robots and not rp.can_fetch(b, start)],
            "blocked_training_bots": [b for b in TRAINING_BOTS if has_robots and not rp.can_fetch(b, start)],
            "sitemaps": sitemaps,
            "sitemap_url_count": len(urls),
            "llms_txt": {"url": origin + "/llms.txt",
                         "found": llms["status"] == 200 and llms["type"] != "text/html"},
        },
        "pages_found": len(queue) + 1,
        "pages_checked": len(pages),
        "skipped_by_robots": skipped,
        "failed": failed,
        "pages": pages,
        "duplicates": {f: duplicates(pages, f) for f in ("title", "description")},
    }
    report["issues"] = find_issues(report)
    return report


def main():
    ap = argparse.ArgumentParser(description="Read-only SEO/GEO sample check of one website.")
    ap.add_argument("url")
    ap.add_argument("--max-pages", type=int, default=25, help="pages beyond the homepage (max 50)")
    ap.add_argument("--out", help="also save the JSON to this file")
    args = ap.parse_args()
    report = run(args.url, max(0, min(args.max_pages, 50)))
    text = json.dumps(report, ensure_ascii=False, indent=2)
    print(text)
    if args.out and "error" not in report:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    return 1 if "error" in report else 0


if __name__ == "__main__":
    sys.exit(main())
