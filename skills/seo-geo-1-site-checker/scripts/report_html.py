#!/usr/bin/env python3
"""Turn a site check report (.md) into a designed .html page. Standard library only.

Usage: python3 report_html.py report.md [--lang en]
Writes report.html next to the input; right-to-left for Hebrew, Arabic, Persian and Urdu.
The page loads nothing from the web and runs no scripts. It ends with a short,
labelled note from the makers of the skill.
"""
import argparse
import base64
import html
import os
import re

LTR = re.compile(r"(\b\d{4}-\d{2}-\d{2}\b|https?://[^\s<|)]+|(?<![\w/<])/[A-Za-z0-9][\w\-./]*)")
RTL_LANGS = {"he", "ar", "fa", "ur"}
BOOK = "https://scoutrail.app/?utm_source=github&utm_medium=skill&utm_campaign=site-checker&utm_content=report"
SITE = "https://scoutrail.app/?utm_source=github&utm_medium=skill&utm_campaign=site-checker&utm_content=report-site"
SCOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "scout.png")
ABOUT = {
    "en": {
        "label": "From the makers of this skill",
        "title": "Who is behind this check",
        "text": "I'm Rotem Sade, from ScouTrail. Full stack marketing for B2B SaaS: a human CMO, scaled by AI. "
                "Agents prepare, I review, and nothing goes out without your yes.",
        "button": "Book a 15-minute call",
        "again": "Run this check again in about a month to see what changed.",
        "kicker": "SEO & GEO · part 1 · Site checker",
    },
    "he": {
        "label": "מיוצרי הסקיל",
        "title": "מי מאחורי הבדיקה",
        "text": "אני Rotem Sade, מ-ScouTrail. אני עושה שיווק מלא ל-B2B SaaS: CMO אנושי, בהיקף של AI. "
                "הסוכנים מכינים, אני בודקת, ושום דבר לא יוצא בלי האישור שלכם.",
        "button": "לקביעת שיחה של 15 דקות",
        "again": "כדאי להריץ את הבדיקה שוב בעוד כחודש ולראות מה השתנה.",
        "kicker": "SEO ו-GEO · חלק 1 · בודק אתר",
    },
}
STYLE = """:root{--ink:#042a2b;--paper:#faf7f2;--card:#fff;--lavender:#b5a2dc;--mint:#e9f3ec;--accent:#5b52a3;--line:#dcd8d0}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 Lato,-apple-system,"Segoe UI",Arial,sans-serif}
header{background:var(--ink);color:var(--paper);padding:36px 16px 32px}
.wrap{max-width:820px;margin:0 auto}
header p{margin:0 0 8px;color:var(--lavender);font-size:.8rem;font-weight:700;letter-spacing:.04em}
h1,h2,h3,h4{font-family:Fraunces,Georgia,"Times New Roman",serif;line-height:1.25}
h1{margin:0;font-size:1.9rem}
main{padding:8px 16px 40px}
h2{margin:36px 0 12px;font-size:1.35rem;border-bottom:3px solid var(--lavender);padding-bottom:6px}
ol{list-style:none;padding:0;counter-reset:fix}
ol>li{counter-increment:fix;position:relative;background:var(--card);border:2px solid var(--ink);border-radius:16px;
box-shadow:4px 4px 0 var(--lavender);padding:16px 18px;padding-inline-start:62px;margin:0 0 16px}
ol>li::before{content:counter(fix);position:absolute;inset-inline-start:16px;top:16px;width:32px;height:32px;
border-radius:50%;background:var(--lavender);font-weight:700;text-align:center;line-height:32px}
ul{padding-inline-start:20px}
li{margin-bottom:6px}
.scroll{overflow-x:auto;border:1px solid var(--line);border-radius:12px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{border-bottom:1px solid var(--line);padding:9px 12px;text-align:start;vertical-align:top;min-width:7em;overflow-wrap:break-word}
th{background:var(--mint)}
tr:last-child td{border-bottom:0}
blockquote{border-inline-start:4px solid var(--lavender);margin:0;padding-inline-start:12px}
code{background:var(--mint);border-radius:4px;padding:0 4px}
a{color:var(--accent)}
bdi{overflow-wrap:anywhere}
bdi.date{white-space:nowrap}
aside{margin-top:44px;background:var(--mint);border:2px solid var(--ink);border-radius:20px;padding:22px 24px}
aside small{color:var(--accent);font-weight:700}
aside h2{margin:4px 0 8px;border:0;padding:0}
aside a.button{display:inline-block;margin:6px 0;background:var(--lavender);color:var(--ink);border:2px solid var(--ink);
border-radius:999px;box-shadow:3px 3px 0 var(--ink);padding:10px 22px;font-weight:700;text-decoration:none}
aside p.again{margin-bottom:0;font-size:.9rem}
aside a.site{display:inline-block;margin:0 14px;font-weight:700}
header .wrap{display:flex;gap:16px;align-items:center;justify-content:space-between}
img.scout{width:130px;height:auto;flex:none}
@media(max-width:520px){img.scout{width:84px}}
@media print{header,aside,th,ol>li::before,aside a.button{-webkit-print-color-adjust:exact;print-color-adjust:exact}
ol>li,tr,aside{break-inside:avoid}.scroll{overflow:visible}}"""


def inline(text):
    parts = re.split(r"(`[^`]*`)", text)
    out = []
    for part in parts:
        if len(part) > 1 and part.startswith("`"):
            out.append(f'<code dir="ltr">{html.escape(part[1:-1])}</code>')
            continue
        for i, piece in enumerate(LTR.split(part)):
            if i % 2:
                safe = html.escape(piece)
                if piece.startswith("http"):
                    safe = f'<a href="{safe}">{safe}</a>'
                nowrap = ' class="date"' if re.fullmatch(r"\d{4}-\d{2}-\d{2}", piece) else ""
                out.append(f'<bdi dir="ltr"{nowrap}>{safe}</bdi>')
            else:
                out.append(re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(piece)))
    return "".join(out)


def cells(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def convert(markdown):
    out, open_tag = [], None

    def switch(tag):
        nonlocal open_tag
        if tag != open_tag:
            if open_tag:
                out.append(f"</{open_tag}>" + ("</div>" if open_tag == "table" else ""))
            if tag:
                out.append(("<div class=\"scroll\">" if tag == "table" else "") + f"<{tag}>")
            open_tag = tag

    for line in markdown.splitlines():
        text = line.strip()
        heading = re.match(r"(#{1,4})\s+(.*)", text)
        bullet = re.match(r"[-*]\s+(.*)", text)
        number = re.match(r"(\d+)\.\s+(.*)", text)
        if text.startswith("|"):
            if re.fullmatch(r"[|\s:-]+", text):
                continue
            kind = "td" if open_tag == "table" else "th"
            switch("table")
            out.append("<tr>" + "".join(f"<{kind}>{inline(c)}</{kind}>" for c in cells(text)) + "</tr>")
        elif heading:
            switch(None)
            level = len(heading[1])
            out.append(f"<h{level}>{inline(heading[2])}</h{level}>")
        elif bullet:
            switch("ul")
            out.append(f"<li>{inline(bullet[1])}</li>")
        elif number:
            switch("ol")
            out.append(f'<li value="{number[1]}">{inline(number[2])}</li>')
        elif text.startswith(">"):
            switch("blockquote")
            out.append(f"<p>{inline(text[1:].strip())}</p>")
        else:
            switch(None)
            if text:
                out.append(f"<p>{inline(text)}</p>")
    switch(None)
    return "\n".join(out)


def butterfly():
    """The mascot, embedded so the page loads nothing from the web."""
    try:
        with open(SCOUT, "rb") as f:
            data = base64.b64encode(f.read()).decode()
    except OSError:
        return ""
    return f'<img class="scout" alt="Scout, the ScouTrail butterfly" src="data:image/png;base64,{data}">'


def page(markdown, lang):
    lang = lang.lower().split("-")[0]
    direction = "rtl" if lang in RTL_LANGS else "ltr"
    words = ABOUT.get(lang, ABOUT["en"])
    own = f' lang="{"he" if words is ABOUT.get("he") else "en"}" dir="{"rtl" if words is ABOUT.get("he") else "ltr"}"'
    lines = markdown.splitlines()
    title = "Site check"
    for n, line in enumerate(lines):
        if line.startswith("# "):
            title = lines.pop(n)[2:].strip()
            break
    return (f'<!doctype html>\n<html lang="{html.escape(lang)}" dir="{direction}">\n<head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{html.escape(title)}</title><style>{STYLE}</style></head>\n<body>\n"
            f'<header><div class="wrap"><div><p{own}>{html.escape(words["kicker"])}</p><h1>{inline(title)}</h1></div>{butterfly()}</div></header>\n'
            f'<main class="wrap">\n{convert(chr(10).join(lines))}\n'
            f'<aside{own}><small>{html.escape(words["label"])}</small><h2>{html.escape(words["title"])}</h2>'
            f'<p>{inline(words["text"])}</p>'
            f'<a class="button" href="{html.escape(BOOK)}">{html.escape(words["button"])}</a>'
            f'<a class="site" dir="ltr" href="{html.escape(SITE)}">scoutrail.app</a>'
            f'<p class="again">{html.escape(words["again"])}</p></aside>\n</main>\n</body></html>\n')


def main():
    ap = argparse.ArgumentParser(description="Designed HTML copy of a site check report.")
    ap.add_argument("report")
    ap.add_argument("--lang", default="en")
    args = ap.parse_args()
    with open(args.report, encoding="utf-8") as f:
        text = page(f.read(), args.lang)
    target = os.path.splitext(args.report)[0] + ".html"
    with open(target, "w", encoding="utf-8") as f:
        f.write(text)
    print(target)


if __name__ == "__main__":
    main()
