#!/usr/bin/env python3
"""Set each page's date in sitemap.xml to the day the page last changed.
A page changed in this build gets today's date. Needs git history."""
import datetime
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://sohelprsnl.com/"


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout.strip()


def date_for(match):
    page = match.group(2)[len(SITE):] or "index.html"
    if not (ROOT / page).is_file():
        return match.group(0)
    day = datetime.date.today().isoformat() if git("status", "--porcelain", "--", page) else git("log", "-1", "--format=%cs", "--", page)
    return f"{match.group(1)}{day}{match.group(4)}" if day else match.group(0)


path = ROOT / "sitemap.xml"
old = path.read_text(encoding="utf-8")
new = re.sub(r"(<loc>([^<]+)</loc>\s*<lastmod>)([^<]*)(</lastmod>)", date_for, old)
if new != old:
    path.write_text(new, encoding="utf-8")
print("Sitemap dates checked")
