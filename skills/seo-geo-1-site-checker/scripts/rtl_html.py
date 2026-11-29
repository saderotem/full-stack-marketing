#!/usr/bin/env python3
"""Turn a site check report (.md) into a right-to-left .html page. Standard library only.

Usage: python3 rtl_html.py report.md [--lang he]
Writes report.html next to the input. Handles the report's headings, lists, tables and quotes.
"""
import argparse
import html
import os
import re

LTR = re.compile(r"(\b\d{4}-\d{2}-\d{2}\b|https?://[^\s<|)]+|(?<![\w/<])/[A-Za-z0-9][\w\-./]*)")
STYLE = """body{font-family:-apple-system,"Segoe UI",Arial,sans-serif;max-width:860px;margin:32px auto;
padding:0 16px;line-height:1.6;color:#1c2526;background:#fff}
table{border-collapse:collapse;width:100%;font-size:.92em}
th,td{border:1px solid #d5dbdb;padding:6px 10px;text-align:start;vertical-align:top;min-width:6em;overflow-wrap:break-word}
blockquote{border-inline-start:4px solid #ccc;margin:0;padding-inline-start:12px}
bdi{overflow-wrap:anywhere}
h1{font-size:1.5em}
.scroll{overflow-x:auto}"""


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
                out.append(f'<bdi dir="ltr">{safe}</bdi>')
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


def main():
    ap = argparse.ArgumentParser(description="Right-to-left HTML copy of a report.")
    ap.add_argument("report")
    ap.add_argument("--lang", default="he")
    args = ap.parse_args()
    with open(args.report, encoding="utf-8") as f:
        body = convert(f.read())
    target = os.path.splitext(args.report)[0] + ".html"
    with open(target, "w", encoding="utf-8") as f:
        f.write(f'<!doctype html>\n<html lang="{html.escape(args.lang)}" dir="rtl">\n<head><meta charset="utf-8">'
                f'<meta name="viewport" content="width=device-width,initial-scale=1">'
                f"<title>{html.escape(os.path.basename(target))}</title><style>{STYLE}</style></head>\n"
                f"<body>\n{body}\n</body></html>\n")
    print(target)


if __name__ == "__main__":
    main()
