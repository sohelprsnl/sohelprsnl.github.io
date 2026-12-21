#!/usr/bin/env python3
"""Check the pages before they are published. Stops the build if it finds:
  - a link or picture that points to a missing file on this site
  - a link to a page section (#name) that does not exist
  - the same id used twice on one page
  - a page with no title or description
Links to other websites are not checked."""
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parent.parent
HOST = "sohelprsnl.com"
# These live in their own GitHub repositories, so their files are not here.
OTHER_REPOS = ("/pgd-gb-archive", "/pgd-gb-results", "/pgdgb-attachment")


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids, self.links, self.title, self.desc, self.noindex, self._t = [], [], "", "", False, False
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        for k in ("href", "src", "poster"):
            if a.get(k) and not (tag == "link" and a.get("rel") in ("preconnect", "dns-prefetch")):
                self.links.append(a[k])
        for part in (a.get("srcset") or "").split(","):
            if part.strip() and not part.strip().startswith("data:"):
                self.links.append(part.split()[0])
        if tag == "title" and not self.title:
            self._t = True
        if tag == "meta" and a.get("name") == "description":
            self.desc = a.get("content") or ""
        if tag == "meta" and a.get("name") == "robots" and "noindex" in (a.get("content") or ""):
            self.noindex = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._t = False

    def handle_data(self, data):
        if self._t:
            self.title += data


def main():
    files = [p for p in sorted(ROOT.glob("*.html")) if not p.name.startswith("google")]
    pages = {p.name: Page(p.read_text(encoding="utf-8")) for p in files}
    problems, checked = [], 0
    for name, page in pages.items():
        problems += [f"{name}: id \"{i}\" is used {n} times" for i, n in Counter(page.ids).items() if n > 1]
        if not page.title.strip():
            problems.append(f"{name}: no page title")
        if not page.desc.strip() and not page.noindex:
            problems.append(f"{name}: no description")
        for link in page.links:
            url = urlsplit(urljoin(f"https://{HOST}/{name}", link.strip()))
            if url.scheme not in ("http", "https") or url.hostname != HOST:
                continue
            path = unquote(url.path)
            if any(path == r or path.startswith(r + "/") for r in OTHER_REPOS):
                continue
            checked += 1
            target = ROOT / path.lstrip("/")
            if target.is_dir():
                target = target / "index.html"
            if not target.is_file():
                problems.append(f"{name}: broken link {link}")
            elif url.fragment and target.parent == ROOT and target.name in pages \
                    and unquote(url.fragment) not in pages[target.name].ids:
                problems.append(f"{name}: link {link} points to a section that does not exist")
    if problems:
        sys.exit("Check failed. Nothing was published from this build:\n  " + "\n  ".join(problems))
    print(f"Checked {len(pages)} pages and {checked} links on this site. No problems.")


if __name__ == "__main__":
    main()
