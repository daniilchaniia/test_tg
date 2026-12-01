#!/usr/bin/env python3
"""Publish a weekly issue page into the Mini App repository.

Example:
    python tools/publish_issue.py "C:/path/issue03.html" --slug 2026-12-05 --number 03

The script
  * copies the self-contained issue HTML to issues/<slug>.html,
  * injects the shared Telegram glue (config.js, telegram-web-app.js, tg.js, tg.css),
  * adds an "Архив" link to the section nav,
  * reads number / period / event count from the page itself,
  * updates issues/index.json (newest first).
"""
import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
ISSUES = ROOT / "issues"
INDEX = ISSUES / "index.json"

CSS_TAG = '<link rel="stylesheet" href="../assets/tg.css"/>'
SCRIPTS = (
    '<script src="../assets/config.js"></script>'
    '<script src="https://telegram.org/js/telegram-web-app.js"></script>'
    '<script src="../assets/tg.js" defer></script>'
)
ARCHIVE_LINK = '<a href="../archive.html" class="tg-archive">Архив</a>'


def text_of(fragment: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", fragment)).strip()


def extract(html: str, fallback_number: str) -> dict:
    number = fallback_number
    m = re.search(r"№\s*0*(\d+)", html)
    if m:
        number = m.group(1).zfill(2)

    title = "Мировое рабочее движение"
    subtitle = ""
    m = re.search(r"<title>(.*?)</title>", html, re.S)
    if m:
        parts = [p.strip() for p in text_of(m.group(1)).split("·")]
        if parts:
            title = parts[0]
        if len(parts) > 2:
            subtitle = parts[2]

    period = ""
    m = re.search(
        r'<div class="issue-date">\s*<strong>(.*?)</strong>\s*<span>(.*?)</span>(?:\s*<small>(.*?)</small>)?',
        html, re.S,
    )
    if m:
        head = text_of(m.group(1))
        tail = text_of(m.group(2)).lower()
        period = f"{head} {tail}".strip()
        updated = text_of(m.group(3) or "")
    else:
        updated = ""

    return {
        "number": number,
        "title": title,
        "subtitle": subtitle,
        "period": period,
        "updated": updated,
        "events": len(re.findall(r'<article class="story"', html)),
        "regions": len(re.findall(r'id="rail\d+"', html)),
    }


def patch(html: str) -> str:
    if "</head>" not in html or "</body>" not in html:
        sys.exit("Source is not a complete HTML document (missing </head> or </body>).")
    if 'href="../assets/tg.css"' not in html:
        html = html.replace("</head>", CSS_TAG + "</head>", 1)
    if 'tg.js' not in html:
        html = html.replace("</body>", SCRIPTS + "</body>", 1)
    if ".." + "/archive.html" not in html:
        html = re.sub(r"</nav>", ARCHIVE_LINK + "</nav>", html, count=1)
    return html


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--slug", required=True, help="publication date, e.g. 2026-12-05")
    ap.add_argument("--number", default="", help="issue number, e.g. 03")
    ap.add_argument("--title", default="")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--period", default="")
    ap.add_argument("--updated", default="")
    args = ap.parse_args()

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.slug):
        sys.exit("--slug must look like 2026-12-05")

    src = pathlib.Path(args.source)
    html = src.read_text(encoding="utf-8")
    meta = extract(html, args.number or "00")
    for key in ("title", "subtitle", "period", "updated"):
        if getattr(args, key):
            meta[key] = getattr(args, key)

    out = ISSUES / f"{args.slug}.html"
    out.write_text(patch(html), encoding="utf-8")

    entries = []
    if INDEX.exists():
        entries = json.loads(INDEX.read_text(encoding="utf-8"))
    entry = {
        "slug": args.slug,
        "file": f"{args.slug}.html",
        "number": meta["number"],
        "title": meta["title"],
        "subtitle": meta["subtitle"],
        "period": meta["period"],
        "updated": meta["updated"],
        "events": meta["events"],
        "regions": meta["regions"],
    }
    entries = [e for e in entries if e.get("slug") != args.slug]
    entries.append(entry)
    entries.sort(key=lambda e: e["slug"], reverse=True)
    INDEX.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"published {out.relative_to(ROOT)}")
    print(f"  № {entry['number']} · {entry['period']} · {entry['events']} событий · {entry['regions']} регионов")
    print(f"  {out.stat().st_size / 1024:.0f} KB · index entries: {len(entries)}")


if __name__ == "__main__":
    main()
