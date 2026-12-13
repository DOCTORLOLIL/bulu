#!/usr/bin/env python3
"""Put the Hebrew text of index.html into the static HTML, so crawlers and AI
bots that don't run JavaScript can read the page. The page looks the same:
the script still fills every element on load.

Run after changing texts or PROJECTS in index.html:
    python3 scripts/prerender.py
Needs Google Chrome (or Chromium) on PATH.
"""
import html, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "index.html"
START, END = "<!--prerender-->", "<!--/prerender-->"


def chrome():
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(n):
            return shutil.which(n)
    sys.exit("Chrome/Chromium not found")


def main():
    src = PAGE.read_text(encoding="utf-8")

    # 1. Every [data-he] leaf element gets its Hebrew text as static content.
    #    Elements marked data-keep keep their own static text.
    def fill(m):
        open_tag, tag, he, close = m.group(1), m.group(2), m.group(3), m.group(5)
        if "data-keep" in open_tag:
            return m.group(0)
        return open_tag + html.unescape(he) + close
    src = re.sub(r'(<(\w+)\b(?:[^>"]|"[^"]*")*?\bdata-he="([^"]*)"(?:[^>"]|"[^"]*")*>)(.*?)(</\2>)', fill, src, flags=re.S)

    # 2. The project grid, rendered by the page's own script in Hebrew.
    #    A temporary copy with the language forced to Hebrew.
    tmp = ROOT / "_prerender_tmp.html"
    forced = re.sub(r"try\{var s=localStorage.*?\n", "\n", src, count=1)
    tmp.write_text(forced, encoding="utf-8")
    try:
        dom = subprocess.run(
            [chrome(), "--headless", "--disable-gpu", "--no-sandbox",
             "--virtual-time-budget=3000", "--dump-dom", tmp.as_uri()],
            capture_output=True, text=True, timeout=90).stdout
    finally:
        tmp.unlink(missing_ok=True)
    m = re.search(r'<div class="grid" id="grid">(.*?)</div>\s*(?:<!--prerender|\n\n<section|\n\n<!--)', dom, re.S)
    if not m or 'class="card' not in m.group(1):
        sys.exit("Could not read the rendered grid")
    grid = m.group(1).replace(START, "").replace(END, "")
    if 'dir="rtl"' not in dom[:300] and 'lang="he"' not in dom[:300]:
        sys.exit("Chrome rendered the page in English; aborting")
    src = re.sub(r'(<div class="grid" id="grid">).*?(</div>\n)(?=\n)',
                 lambda x: x.group(1) + START + grid + END + x.group(2), src, count=1, flags=re.S)

    PAGE.write_text(src, encoding="utf-8")
    print("index.html prerendered")


if __name__ == "__main__":
    main()
