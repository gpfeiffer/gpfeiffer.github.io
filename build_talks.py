#!/usr/bin/env python3
"""Build talks.html from talks.yml.  Usage: python3 build_talks.py"""

import html
import re
from datetime import date
from itertools import groupby
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def paper_title(slug):
    """The title of a paper page, as rendered by build_publications_v3.py."""
    page = (HERE / "papers" / f"{slug}.html").read_text(encoding="utf-8")
    m = re.search(r"<h2><span>(.*?)</span></h2>", page, re.S)
    if not m:
        raise SystemExit(f"no title in papers/{slug}.html")
    return m.group(1)


def size(path):
    kb = path.stat().st_size / 1024
    return f"{kb / 1024:.1f} MB" if kb >= 1024 else f"{kb:.0f} KB"


def talk_item(t):
    pdf = HERE / "talks" / t["file"]
    if not pdf.exists():
        raise SystemExit(f"missing {pdf}")
    d = t["date"]
    if not isinstance(d, date):
        d = date.fromisoformat(str(d))
    when = f"{MONTHS[d.month - 1]} {d.year}"
    if t.get("day", True):
        when = f"{d.day} {when}"

    lines = [f'<li class="talk" id="{pdf.stem}">',
             f'  <div class="talk-title"><a href="talks/{t["file"]}">{t["title"]}</a>'
             f' <span class="when">PDF, {size(pdf)}</span></div>']
    if t.get("with"):
        lines.append(f'  <div class="who">with {html.escape(t["with"])}</div>')
    lines.append(f'  <div class="talk-event">{html.escape(t["event"])}, '
                 f'{html.escape(t["place"])} · <time datetime="{d.isoformat()}">{when}</time></div>')
    if t.get("note"):
        lines.append(f'  <div class="talk-note">{html.escape(t["note"])}</div>')
    if t.get("papers"):
        links = ", ".join(f'<a href="papers/{s}.html">{paper_title(s)}</a>' for s in t["papers"])
        label = "Paper" if len(t["papers"]) == 1 else "Papers"
        lines.append(f'  <div class="talk-papers">{label}: {links}</div>')
    if t.get("abstract"):
        lines.append(f'  <details><summary>Abstract</summary>\n{t["abstract"].strip()}\n  </details>')
    lines.append("</li>")
    return "\n".join(lines)


def main():
    talks = yaml.safe_load((HERE / "talks.yml").read_text(encoding="utf-8"))
    for t in talks:
        if not isinstance(t["date"], date):
            t["date"] = date.fromisoformat(str(t["date"]))
    talks.sort(key=lambda t: t["date"], reverse=True)

    sections = []
    for year, group in groupby(talks, key=lambda t: t["date"].year):
        items = "\n".join(talk_item(t) for t in group)
        sections.append(f'<section>\n<h2>{year}</h2>\n<ul class="talks">\n{items}\n</ul>\n</section>')

    page = TEMPLATE.replace("{{SECTIONS}}", "\n\n".join(sections))
    (HERE / "talks.html").write_text(page, encoding="utf-8")
    print(f"Wrote talks.html with {len(talks)} talks")


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="description" content="Selected talks of Götz Pfeiffer, with slides.">
    <link rel="icon" href="favicon.svg" type="image/svg+xml">

    <title>Talks — Götz Pfeiffer</title>

    <link rel="stylesheet" href="style.css">
    <script defer src="https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-chtml.js"></script>
</head>

<body>

<div class="container">

    <header class="masthead">
        <div>
            <h1><a href="index.html">Götz Pfeiffer</a></h1>

            <div class="subtitle">Mathematics · University of Galway</div>

            <nav>
                <a href="publications.html">Publications</a>
                <a href="research.html">Research</a>
                <a href="talks.html" aria-current="page">Talks</a>
                <a href="teaching.html">Teaching</a>
            </nav>
        </div>

        <img class="portrait" src="images/goetz.jpg" width="600" height="400"
             alt="Photo of Götz Pfeiffer">
    </header>

    <main>

        <section class="intro">
            <p>
                Slides of selected talks, newest first. Each links to a
                PDF of the slides, and to the papers the talk is based on.
            </p>
        </section>

{{SECTIONS}}

    </main>

</div>

</body>
</html>
"""

if __name__ == "__main__":
    main()
