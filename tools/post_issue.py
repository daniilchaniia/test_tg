#!/usr/bin/env python3
"""Publish a weekly announcement to a Telegram channel with a Mini App button.

Token is read from --token-file, $TELEGRAM_BOT_TOKEN, or .token in the repo root.
It is never echoed, never logged and never committed.

Dry run (no network, no token needed) — prints the exact payload:
    python tools/post_issue.py --chat @testforbotlabour --slug 2026-11-28 --dry-run

Real post:
    python tools/post_issue.py --chat @testforbotlabour --slug 2026-11-28
"""
import argparse
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = ROOT / "issues" / "index.json"
API = "https://api.telegram.org/bot{token}/{method}"


def load_token(path_arg):
    candidates = []
    if path_arg:
        candidates.append(pathlib.Path(path_arg))
    if os.environ.get("TELEGRAM_BOT_TOKEN"):
        return os.environ["TELEGRAM_BOT_TOKEN"].strip()
    candidates.append(ROOT / ".token")
    for c in candidates:
        if c and c.is_file():
            t = c.read_text(encoding="utf-8").strip()
            if t:
                return t
    sys.exit("No token: pass --token-file, set TELEGRAM_BOT_TOKEN, or write it to .token")


def bot_username():
    import re
    cfg = (ROOT / "assets" / "config.js").read_text(encoding="utf-8")
    m = re.search(r"botUsername\s*:\s*['\"]([^'\"]*)['\"]", cfg)
    return m.group(1).strip() if m else ""


def issue(slug):
    for it in json.loads(INDEX.read_text(encoding="utf-8")):
        if it["slug"] == slug:
            return it
    sys.exit(f"slug {slug} not found in issues/index.json")


def compose(it, site):
    lines = [
        f"Мировое рабочее движение · выпуск № {it['number']}",
        f"{it['period']}",
        "",
        f"{it['events']} событий · {it['regions']} регионов",
    ]
    if it.get("subtitle"):
        lines.append(f"Приоритетный раздел: {it['subtitle']}")
    lines += ["", "Международный обзор забастовок, коллективных действий и профсоюзных движений.", "", site]
    return "\n".join(lines)


def call(token, method, payload):
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        API.format(token=token, method=method), data=body,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read())
        except Exception:
            return {"ok": False, "description": f"HTTP {e.code}"}
    except OSError as e:
        return {"ok": False, "description": f"network: {e}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chat", required=True, help="@channel or -100… id")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--text", default="")
    ap.add_argument("--button", default="Читать выпуск")
    ap.add_argument("--site", default="https://daniilchaniia.github.io/test_tg/")
    ap.add_argument("--token-file", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    it = issue(args.slug)
    bot = bot_username()
    if not bot:
        sys.exit("assets/config.js has no botUsername")
    link = f"https://t.me/{bot}?startapp={args.slug}"
    text = args.text or compose(it, args.site)
    payload = {
        "chat_id": args.chat,
        "text": text,
        "link_preview_options": {"url": args.site, "prefer_large_media": True},
        "reply_markup": {"inline_keyboard": [[{"text": args.button, "url": link}]]},
    }

    if args.dry_run:
        print(f"POST sendMessage -> chat {args.chat}")
        print(f"button: {args.button} -> {link}")
        print("payload:")
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    token = load_token(args.token_file)
    me = call(token, "getMe", {})
    if not me.get("ok"):
        sys.exit(f"getMe failed: {me.get('description')}")
    print("bot:", "@" + me["result"]["username"])

    res = call(token, "sendMessage", payload)
    if not res.get("ok"):
        d = res.get("description", "")
        print("FAILED:", d)
        if "not enough rights" in d.lower() or "chat not found" in d.lower() or "administrator" in d.lower():
            print("hint: add the bot to the channel as an administrator with 'Post messages'.")
        sys.exit(1)
    r = res["result"]
    print(f"posted message_id={r.get('message_id')} in chat {r['chat'].get('username') or r['chat'].get('id')}")


if __name__ == "__main__":
    main()
