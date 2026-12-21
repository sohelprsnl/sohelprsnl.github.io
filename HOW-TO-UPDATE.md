# How to update sohelprsnl.com

The site is plain HTML on GitHub Pages. Nothing to pay for, nothing to log in to except GitHub.

## Everyday edits: use the forms

1. Go to https://app.pagescms.org and sign in with GitHub.
2. Open `sohelprsnl.github.io`.
3. Pick a form on the left, make the change, click Save.
4. Wait about two minutes. Reload the site.

| Form | What it changes |
|---|---|
| Newsletter issues | The archive page and the three newest issues on the home page |
| Publications | The publications page and the count on the home page |
| Home page numbers | The five numbers near the top |
| Home page achievements | The "Recent results" list |
| Projects | Every project, in three sections. "Result" is the line under the introduction |
| AI learning journal | The dated log on AI Learning |
| AI coursework | The Courses list on AI Learning. Fill "Course facts" to show dates, a summary and the class list. |
| Certifications and training | The list on Resources |

Counts such as "All 36 issues", "Twelve projects" and the newsletter issue count on the Projects page update by themselves.

The tool lists on Home, Automation and Resources have no form. Edit them under "Pages (raw HTML)" when you add a tool.

## Menu and footer

The menu and footer are the same on every page. Edit `scripts/menu.html` or `scripts/footer.html` once.
The list of menu links is in `scripts/build_site.py`, under `MENU`. The build copies them to every page.

## Sitemap dates

The build also updates the page dates in `sitemap.xml`.

## Everything else: Pages (raw HTML)

Headings, paragraphs, the About page, the Career Journey and so on have no form.
Open the page under "Pages (raw HTML)" and edit the text in place.
Leave the blocks between `<!-- NAME:START -->` and `<!-- NAME:END -->` alone.
The build rewrites those from the data files, so edits there are lost.

## If a save does not show up

1. Open the repo on GitHub and click the Actions tab.
2. The latest "Build site from data" run should have a green tick.
3. A red cross means a data error, a broken link or a repeated id. Open the run; the last lines name the file and the item.
4. For edits made in the forms, the live pages stay as they were until you fix it. If you edit an .html file directly, the page goes live anyway and the red cross is your warning.
   The live site is unchanged until you fix it and save again.

## On a computer, without the form

Edit a file in `data/`, then run `python3 scripts/build_site.py` and push.
The script needs Python 3 and nothing else.
