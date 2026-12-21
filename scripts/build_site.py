#!/usr/bin/env python3
"""Rebuild the editable parts of the site from the files in data/.

Each data file fills one or more marked regions in the HTML pages:

  data/newsletter.json      articles.html archive, index.html latest three, issue counts
  data/publications.json    publications.html cards, publication counts
  data/home-stats.json      index.html number band
  data/achievements.json    index.html "Latest achievements"
  data/projects.json        projects.html cards (three sections), project counts
  data/coursework.json      ai-learning.html "Coursework"
  data/journal.json         ai-learning.html "Learning journal"
  data/certifications.json  resources.html "Certifications and training"
  scripts/menu.html         the menu on every page
  scripts/footer.html       the footer on every page

A region sits between <!-- NAME:START ... --> and <!-- NAME:END -->.
Anything inside a region is replaced on every build, so edit the data, not the HTML.
Everything outside the regions is left exactly as it is.

Run from anywhere:  python3 scripts/build_site.py
Standard library only. If any data file has an error, no page is written.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
ACCENTS = {"a-ops", "a-edu", "a-ai", "a-build", "a-write"}
STATUS_STYLES = {"progress", "live"}
PROJECT_SECTIONS = {"tools": "PROJECTS-TOOLS", "web": "PROJECTS-WEB", "open": "PROJECTS-OPEN"}
NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
                "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
                "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]


class DataError(ValueError):
    pass


# ---------- helpers ----------

def esc(value):
    """Plain text for element content."""
    return html.escape(str(value).strip(), quote=False)


def attr(value):
    """Plain text for an attribute value."""
    return html.escape(str(value).strip(), quote=True)


def link_target(url):
    return ' target="_blank" rel="noopener"' if str(url).startswith(("http://", "https://")) else ""


def month_label(value, where):
    m = re.fullmatch(r"(\d{4})-(\d{2})(?:-\d{2})?", str(value).strip())
    if not m or not 1 <= int(m.group(2)) <= 12:
        raise DataError(f"{where}: month must look like 2026-09, got {value!r}")
    return f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"


def number_word(n, capital=False):
    word = NUMBER_WORDS[n] if n < len(NUMBER_WORDS) else str(n)
    return word.capitalize() if capital else word


def load(name, required, choices=None):
    """Load a JSON list and check required fields and fixed-choice fields."""
    path = DATA / name
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise DataError(f"{name} is not valid JSON: {err}") from None
    if not isinstance(items, list) or not items:
        raise DataError(f"{name} must be a non-empty list")
    for n, item in enumerate(items, 1):
        where = f"{name}, item {n} ({item.get('title') or item.get('label') or 'no title'})"
        missing = [k for k in required if not str(item.get(k) or "").strip()]
        if missing:
            raise DataError(f"{where} is missing: {', '.join(missing)}")
        for key, allowed in (choices or {}).items():
            if item.get(key) not in allowed:
                raise DataError(f"{where}: {key} must be one of {', '.join(sorted(allowed))}")
        item["_where"] = where
        item["_n"] = n
    return items


def fill(text, name, body, indent, page):
    pad = " " * indent
    pattern = re.compile(rf"(<!-- {name}:START[^>]*-->\n).*?[ ]*<!-- {name}:END -->", re.S)
    if not pattern.search(text):
        raise DataError(f"{page}: markers {name}:START / {name}:END not found")
    return pattern.sub(lambda m: f"{m.group(1)}{body}\n{pad}<!-- {name}:END -->", text, count=1)


def sub(text, pattern, repl, label, page, required=True):
    new, n = re.subn(pattern, repl, text)
    if required and n == 0:
        raise DataError(f"{page}: could not find the {label} to update")
    return new


def indent_block(block, indent):
    pad = " " * indent
    return "\n".join(pad + line if line.strip() else "" for line in str(block).strip().splitlines())


# ---------- newsletter ----------

def row(when, title, url, note, text, indent):
    """One dated row: date on the left, linked title and summary on the right."""
    pad = " " * indent
    return "\n".join([
        f"{pad}<article>",
        f'{pad}  <p class="when">{when}<br>{esc(note)}</p>',
        f'{pad}  <div><h3><a href="{attr(url)}" target="_blank" rel="noopener">{esc(title)}</a></h3>',
        f"{pad}  <p>{esc(text)}</p></div>",
        f"{pad}</article>",
    ])


def build_newsletter(pages):
    issues = load("newsletter.json", ("title", "url", "category", "month", "summary"))
    for i in issues:
        if not str(i["url"]).startswith("https://"):
            raise DataError(f"{i['_where']}: url must start with https://")
        i["_label"] = month_label(i["month"], i["_where"])
    # Newest first: later month first; within a month, the later entry first.
    issues.sort(key=lambda i: (str(i["month"])[:7], i["_n"]), reverse=True)
    total = len(issues)

    p = "articles.html"
    pages[p] = fill(pages[p], "NEWSLETTER-ARCHIVE",
                    "\n".join(row(i["_label"], i["title"], i["url"], i["category"], i["summary"], 6) for i in issues), 6, p)
    pages[p] = sub(pages[p], r"All \d+ issues", f"All {total} issues", "'All N issues' text", p)
    p = "index.html"
    pages[p] = fill(pages[p], "NEWSLETTER-LATEST",
                    "\n".join(row(i["_label"], i["title"], i["url"], i["category"], i["summary"], 6) for i in issues[:3]), 6, p)
    pages[p] = sub(pages[p], r"All \d+ newsletter issues", f"All {total} newsletter issues", "home page issue count", p)
    return f"{total} newsletter issues"


# ---------- publications ----------

def build_publications(pages):
    pubs = load("publications.json", ("title", "url", "tag", "month", "summary", "meta"))
    for i in pubs:
        if not str(i["url"]).startswith("https://"):
            raise DataError(f"{i['_where']}: link must start with https://")
        i["_label"] = month_label(i["month"], i["_where"])
    pubs.sort(key=lambda i: (str(i["month"])[:7], i["_n"]), reverse=True)
    total = len(pubs)

    p = "publications.html"
    body = "\n".join(row(i["_label"], i["title"], i["url"], i["tag"], i["summary"], 6)
                     .replace("</p></div>", f'</p><p class="small">{esc(i["meta"])}</p></div>') for i in pubs)
    pages[p] = fill(pages[p], "PUBLICATIONS", body, 6, p)
    pages[p] = sub(pages[p], r"All \d+ publications", f"All {total} publications", "'All N publications' text", p)
    p = "index.html"
    pages[p] = sub(pages[p], r"All \d+ publications", f"All {total} publications", "home page publication count", p)
    return f"{total} publications"


# ---------- home stats ----------

def build_stats(pages):
    stats = load("home-stats.json", ("number", "label"))
    body = "\n".join(f'    <div><dt>{esc(s["label"])}</dt><dd>{esc(s["number"])}</dd></div>' for s in stats)
    pages["index.html"] = fill(pages["index.html"], "HOME-STATS", body, 4, "index.html")
    return f"{len(stats)} home numbers"


# ---------- achievements ----------

def build_achievements(pages):
    items = load("achievements.json", ("when", "title", "text", "accent"), {"accent": ACCENTS})
    blocks = []
    for a in items:
        text = esc(a["text"])
        url, label = str(a.get("link_url") or "").strip(), str(a.get("link_label") or "").strip()
        if url and label:
            text += f' <a href="{attr(url)}"{link_target(url)}>{esc(label)}</a>'
        elif url or label:
            raise DataError(f"{a['_where']}: fill both link text and link, or leave both empty")
        blocks.append("\n".join([
            "      <article>",
            f'        <p class="when">{esc(a["when"])}</p>',
            f'        <div><h3>{esc(a["title"])}</h3><p>{text}</p></div>',
            "      </article>",
        ]))
    pages["index.html"] = fill(pages["index.html"], "ACHIEVEMENTS", "\n".join(blocks), 6, "index.html")
    return f"{len(items)} achievements"


# ---------- learning journal ----------

def build_journal(pages):
    items = load("journal.json", ("when", "title", "text"))
    blocks = ["\n".join([
        '      <article>',
        f'        <p class="when">{esc(j["when"])}</p>',
        f'        <div><h3>{esc(j["title"])}</h3><p>{esc(j["text"])}</p></div>',
        "      </article>",
    ]) for j in items]
    pages["ai-learning.html"] = fill(pages["ai-learning.html"], "JOURNAL", "\n".join(blocks), 6, "ai-learning.html")
    return f"{len(items)} journal entries"


# ---------- projects ----------

def newsletter_count():
    try:
        return len(json.loads((DATA / "newsletter.json").read_text(encoding="utf-8")))
    except Exception:
        return None


def pair(pr, url_key, label_key, what):
    url, label = str(pr.get(url_key) or "").strip(), str(pr.get(label_key) or "").strip()
    if bool(url) != bool(label):
        raise DataError(f"{pr['_where']}: fill both {what} text and link, or leave both empty")
    return f'<a href="{attr(url)}"{link_target(url)}>{esc(label)}</a>' if url else ""


def project_card(pr):
    """Cover on the left. Problem, result and links on the right. The rest is behind More detail."""
    pid = str(pr.get("id") or "").strip()
    id_attr = f' id="{attr(pid)}"' if pid else ""
    out = [f'      <article class="project"{id_attr}>']
    video = str(pr.get("video_url") or "").strip()
    cover = str((pr.get("video_cover") if video else "") or pr.get("cover") or "").strip()
    if cover:
        size = 'width="1280" height="720"' if video and pr.get("video_cover") else 'width="1200" height="630"'
        img = f'<img loading="lazy" decoding="async" {size} src="{attr(cover)}" alt="{attr(pr.get("cover_alt") or pr["title"])}">'
        if video:
            img = f'<a href="{attr(video)}"{link_target(video)}>{img}<span>Watch the video on YouTube</span></a>'
        out.append(f'        <div class="cover">{img}</div>')
    else:
        out.append("        <div></div>")
    out += ["        <div>", f'          <h3>{esc(pr["title"])}</h3>', f'          <p class="small">{esc(pr["meta"])}</p>',
            f'          <p>{esc(pr["intro"])}</p>']
    if str(pr.get("result") or "").strip():
        out.append(f'          <p>{esc(pr["result"])}</p>')
    links = [pair(pr, "link_url", "link_label", "button"), pair(pr, "video_url", "video_label", "video button"),
             pair(pr, "video2_url", "video2_label", "second video button")]
    out.append(f'          <p class="go">{"".join(x for x in links if x)}</p>')
    points = [p for p in (pr.get("points") or []) if str(p).strip()]
    foot = str(pr.get("footnote") or "").strip()
    if points:
        out.append("          <details>")
        out.append(f'            <summary>{esc(pr.get("list_label") or "More detail")}</summary>')
        out.append("            <ul>" + "".join(f"<li>{esc(p)}</li>" for p in points) + "</ul>")
        if foot:
            out.append(f"            <p>{foot}</p>")
        out.append("          </details>")
    elif foot:
        out.append(f'          <p class="small">{foot}</p>')
    out += ["        </div>", "      </article>"]
    return "\n".join(out)


def build_projects(pages):
    projects = load("projects.json", ("section", "title", "meta", "intro", "accent"),
                    {"section": set(PROJECT_SECTIONS), "accent": ACCENTS})
    issues = newsletter_count()
    if issues:
        for pr in projects:
            for key in ("points", "intro", "footnote"):
                val = pr.get(key)
                if isinstance(val, list):
                    pr[key] = [re.sub(r"(RMG Xpress Insights by Sohel, with )\d+( issues)", rf"\g<1>{issues}\2", str(x)) for x in val]
                elif isinstance(val, str):
                    pr[key] = re.sub(r"(RMG Xpress Insights by Sohel, with )\d+( issues)", rf"\g<1>{issues}\2", val)
    p = "projects.html"
    for section, marker in PROJECT_SECTIONS.items():
        cards = [project_card(pr) for pr in projects if pr["section"] == section]
        if not cards:
            raise DataError(f"projects.json has no project in section '{section}'")
        pages[p] = fill(pages[p], marker, "\n".join(cards), 6, p)

    total = len(projects)
    tools = sum(1 for pr in projects if pr["section"] == "tools")
    for page in ("index.html", "projects.html"):
        pages[page] = sub(pages[page], r"\b([A-Za-z]+) merchandising tools\b",
                          lambda m: (f"{number_word(tools, m.group(1)[0].isupper())} merchandising tools"
                                     if m.group(1).lower() in NUMBER_WORDS else m.group(0)), "tool count", page)
    return f"{total} projects ({tools} tools)"


# ---------- coursework and certifications ----------

def course_block(c):
    """A course with its class list."""
    k = c["console"]
    nodes = k.get("nodes") or []
    if not nodes:
        raise DataError(f"{c['_where']}: add at least one class")
    out = ["      <article>", f'        <p class="when">{esc(k.get("dates", ""))}<br>{esc(c["status"])}</p>', "        <div>",
           f'          <h3>{esc(c["title"])}</h3>', f'          <p>{esc(k.get("summary") or "")}</p>', "          <ol>"]
    for nd in nodes:
        if (nd.get("kind") or "session") == "session":
            out.append(f'            <li>{esc(nd.get("label") or nd["code"])}</li>')
    out.append("          </ol>")
    shops = [f'{esc(nd.get("label") or nd["code"])} ({esc(nd.get("date") or "")})' for nd in nodes if nd.get("kind") == "workshop"]
    if shops:
        out.append(f'          <p>Workshops: {", ".join(shops)}.</p>')
    links = []
    if k.get("certificate"):
        links.append(f'<a href="{attr(k["certificate"])}" target="_blank" rel="noopener">Certificate</a>')
    if k.get("website"):
        links.append(f'<a href="{attr(k["website"])}" target="_blank" rel="noopener">'
                     '<img src="assets/logos/myai.png" alt="" width="55" height="34" loading="lazy"> myAi website</a>')
    if links:
        out.append(f'          <p class="logos">{" ".join(links)}</p>')
    out += ["          <details>", f'            <summary>{esc(k.get("more_label") or "Notes")}</summary>',
            indent_block(c["details"], 12), "          </details>", "        </div>", "      </article>"]
    return "\n".join(out)


def res_blocks(items, console=False):
    blocks = []
    for c in items:
        if console and isinstance(c.get("console"), dict) and c["console"].get("nodes"):
            blocks.append(course_block(c))
            continue
        blocks.append("\n".join([
            "      <article>", f'        <p class="when">{esc(c["status"])}</p>',
            f'        <div><h3>{esc(c["title"])}</h3>', indent_block(c["details"], 8), "        </div>", "      </article>"]))
    return "\n".join(blocks)


def build_courses(pages):
    rules = (("title", "status", "status_style", "accent", "details"),
             {"accent": ACCENTS, "status_style": STATUS_STYLES})
    course = load("coursework.json", *rules)
    certs = load("certifications.json", *rules)
    pages["ai-learning.html"] = fill(pages["ai-learning.html"], "COURSEWORK", res_blocks(course, console=True), 6, "ai-learning.html")
    pages["resources.html"] = fill(pages["resources.html"], "CERTIFICATIONS", res_blocks(certs), 6, "resources.html")
    return f"{len(course)} courses, {len(certs)} certifications"


# ---------- shared menu and footer ----------

MENU = (("about.html", "About"), ("journey.html", "Career"), ("articles.html", "Writing"),
        ("projects.html", "Projects"), ("ai-automation.html", "Automation"), ("ai-learning.html", "AI Learning"),
        ("resources.html", "Resources"), ("contact.html", "Contact"))
SAME_MENU = {"publications.html": "articles.html"}


def build_frame(pages):
    """The same menu and footer on every page. Edit scripts/menu.html and scripts/footer.html."""
    menu = (ROOT / "scripts/menu.html").read_text(encoding="utf-8").rstrip()
    foot = (ROOT / "scripts/footer.html").read_text(encoding="utf-8").rstrip()
    foot_links = "\n".join(f'        <a href="/{u}">{t}</a>' for u, t in MENU + (("publications.html", "Publications"),))
    for p in pages:
        here = SAME_MENU.get(p, p)
        links = "\n".join(f'      <a href="/{u}"{" aria-current=" + chr(34) + "page" + chr(34) if u == here else ""}>{t}</a>'
                          for u, t in MENU)
        pages[p] = fill(pages[p], "MENU", menu.replace("{{links}}", links), 0, p)
        pages[p] = fill(pages[p], "FOOTER", foot.replace("{{links}}", foot_links), 0, p)
    return "menu and footer"


# ---------- main ----------

PAGES = ("index.html", "about.html", "journey.html", "articles.html", "publications.html", "projects.html",
         "ai-automation.html", "ai-learning.html", "resources.html", "contact.html", "404.html")
STEPS = (build_newsletter, build_publications, build_stats, build_achievements,
         build_journal, build_projects, build_courses, build_frame)


def main():
    original = {p: (ROOT / p).read_text(encoding="utf-8") for p in PAGES}
    pages = dict(original)
    report = [step(pages) for step in STEPS]   # any DataError stops here, before writing
    changed = [p for p in PAGES if pages[p] != original[p]]
    for p in changed:
        (ROOT / p).write_text(pages[p], encoding="utf-8")
    print("Built: " + "; ".join(report))
    print("Pages changed: " + (", ".join(changed) if changed else "none"))


if __name__ == "__main__":
    try:
        main()
    except DataError as err:
        sys.exit(f"Build stopped, no page was changed: {err}")
