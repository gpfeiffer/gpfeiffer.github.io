#!/usr/bin/env python3
"""
Build a static publications page from publications.tex.

Requirements:
    - Python 3
    - Pandoc (https://pandoc.org/)

Usage:
    python3 build_publications.py publications.tex publications.html

Each entry also gets its own page, papers/<slug>.html, with the abstract and
a figure from the paper.  These come from papers.yml (next to this script),
which needs PyYAML; the figures are in images/papers/.
"""

from pathlib import Path
import html
import re
import shutil
import struct
import subprocess
import sys
import tempfile

import yaml

HERE = Path(__file__).resolve().parent


def masthead(root: str, current: str) -> str:
    """The page header, with links relative to the site root `root`."""
    def link(page, label):
        mark = ' aria-current="page"' if page == current else ""
        return f'<a href="{root}{page}"{mark}>{label}</a>'

    return f"""<header class="masthead">
      <div>
          <h1><a href="{root}index.html">Götz Pfeiffer</a></h1>

          <div class="subtitle">Mathematics · University of Galway</div>

          <nav>
              {link("publications.html", "Publications")}
              {link("research.html", "Research")}
              {link("talks.html", "Talks")}
              {link("teaching.html", "Teaching")}
          </nav>
      </div>

      <img class="portrait" src="{root}images/goetz.jpg" width="600" height="400"
           alt="Photo of Götz Pfeiffer">
  </header>"""


def load_papers() -> list:
    return yaml.safe_load((HERE / "papers.yml").read_text(encoding="utf-8"))


def find_paper(papers: list, entry: str) -> dict:
    """The record of papers.yml whose `match` occurs in the entry."""
    found = [p for p in papers if p["match"] in entry]
    if len(found) != 1:
        title = re.sub(r"<[^>]+>", "", entry)[:80]
        raise SystemExit(f"papers.yml: {len(found)} records match entry {title!r}")
    return found[0]


def plain(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def neighbour_links(prev: tuple, next_: tuple) -> str:
    """Links to the previous and next publication, as (slug, title) pairs."""
    links = []
    if prev:
        links.append(f'''<a class="prev" href="{prev[0]}.html" rel="prev">
          <span class="dir">← Previous</span>
          <span class="name">{prev[1]}</span>
        </a>''')
    if next_:
        links.append(f'''<a class="next" href="{next_[0]}.html" rel="next">
          <span class="dir">Next →</span>
          <span class="name">{next_[1]}</span>
        </a>''')
    return "\n        ".join(links)


def clean_title(title_html: str) -> str:
    """The title without the trailing full stop of the list entry."""
    return re.sub(r"\.?(</span>)?\s*$", r"\1", title_html.strip())


def paper_page(paper: dict, title_html: str, with_line: str, details: str,
               prev: tuple = None, next_: tuple = None) -> str:
    """The page for one publication, with links to its neighbours in the list."""
    title_html = clean_title(title_html)
    title = plain(title_html)
    authors = "Götz Pfeiffer"
    if with_line:
        authors = f"Götz Pfeiffer, with {with_line}"
    details = details.replace("http://dx.doi.org/", "https://doi.org/")
    details = details.replace("http://arxiv.org/", "https://arxiv.org/")
    parts = []
    downloads = []
    for item in paper.get("downloads", []):
        size = (HERE / "files" / item["file"]).stat().st_size
        size = f"{size / 2**20:.1f} MB" if size >= 2**20 else f"{round(size / 1024)} KB"
        downloads.append(
            f'<a href="../files/{item["file"]}">{item["label"]}</a> ({size})'
        )
    if downloads:
        parts.append(
            '<p class="paper-downloads">Download: ' + ", ".join(downloads) + "</p>"
        )
    if paper.get("abstract"):
        heading = paper.get("abstract_heading", "Abstract")
        lang = paper.get("abstract_lang")
        lang_attr = f' lang="{lang}"' if lang else ""
        parts.append(f"""<section class="abstract"{lang_attr}>
        <h3>{heading}</h3>
        {paper["abstract"].strip()}
      </section>""")
    if paper.get("figure"):
        note = paper.get("figure_note", "")
        # The figures are rendered at 150 dpi; show them at about print size.
        with open(HERE / "images" / "papers" / paper["figure"], "rb") as f:
            w, h = struct.unpack(">II", f.read(24)[16:24])
        size = f'width="{round(w * 0.7)}" height="{round(h * 0.7)}"'
        parts.append(f"""<figure class="paper-figure">
        <img src="../images/papers/{paper["figure"]}" {size} alt="{html.escape(paper.get("figure_alt", f"A figure from “{title}”"), quote=True)}" loading="lazy">
        <figcaption>{note}</figcaption>
      </figure>""")
    body = "\n      ".join(parts)
    description = html.escape(f"{title}. {authors}.", quote=True)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{description}">
  <link rel="icon" href="../favicon.svg" type="image/svg+xml">
  <title>{html.escape(title)} — Götz Pfeiffer</title>
  <link rel="stylesheet" href="../style.css">
  <script>
    window.MathJax = {{ tex: {{ macros: {{
      Symm: "\\\\mathfrak{{S}}",
      Grin: "\\\\mathfrak{{S}}^{{(r)}}",
      sym: ["\\\\mathfrak{{S}}_{{#1}}", 1],
      Q: "\\\\mathbb{{Q}}"
    }} }} }};
  </script>
  <script defer src="https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-chtml.js"></script>
  <script defer src="../paper-nav.js"></script>
</head>
<body>
<div class="container">
  {masthead("../", "publications.html")}
  <main class="paper">
    <p class="back"><a href="../publications.html">← Publications</a></p>
    <article>
      <h2>{title_html}</h2>
      <p class="paper-authors">{authors}</p>
      <p class="paper-details">{details.strip()}</p>
      {body}
    </article>
    <nav class="paper-nav" aria-label="Other publications">
        {neighbour_links(prev, next_)}
    </nav>
  </main>
  <footer>© Götz Pfeiffer</footer>
</div>
</body>
</html>
"""


def expand_mr_macros(source: str) -> str:
    """Expand the custom \\MR{number}{optional annotation} macro.

    Pandoc has its own \\MR macro, so the definition in the source preamble
    is not reliably honoured. Expand our bibliography entries explicitly.
    """
    pattern = re.compile(r"\\MR\s*\{([^{}]+)\}\s*\{([^{}]*)\}")

    def replace(match):
        number, annotation = match.groups()
        annotation = annotation.replace(r"\relax", "").strip()
        url = f"https://mathscinet.ams.org/mathscinet-getitem?mr={number}"
        result = f"MR \\href{{{url}}}{{{number}}}"
        if annotation:
            result += f" ({annotation})"
        return result

    return pattern.sub(replace, source)


def build_pdf(source_path: Path) -> str:
    """Compile the LaTeX list to files/publications.pdf; return a link to it."""
    target = HERE / "files" / "publications.pdf"
    if shutil.which("latexmk") is None:
        print("Warning: latexmk not found; keeping the old publications.pdf",
              file=sys.stderr)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(source_path, Path(tmp) / "publications.tex")
            run = subprocess.run(
                ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error",
                 "publications.tex"],
                cwd=tmp, capture_output=True, text=True,
            )
            if run.returncode:
                log = Path(tmp) / "publications.log"
                errors = [l for l in log.read_text(errors="replace").splitlines()
                          if l.startswith("!")] if log.exists() else []
                raise SystemExit("latexmk failed: " + "; ".join(errors or ["see log"]))
            target.parent.mkdir(exist_ok=True)
            shutil.copy(Path(tmp) / "publications.pdf", target)
    if not target.exists():
        return ""
    kb = target.stat().st_size / 1024
    return (f'<div class="publications-pdf">Also available as a '
            f'<a href="files/publications.pdf">PDF</a> ({kb:.0f} KB).</div>')


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2

    source_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    if not source_path.is_file():
        print(f"Error: source file not found: {source_path}", file=sys.stderr)
        return 1
    if shutil.which("pandoc") is None:
        print("Error: pandoc is required but was not found in PATH.", file=sys.stderr)
        return 1

    source = source_path.read_text(encoding="utf-8")
    source = expand_mr_macros(source)

    # Pandoc converts the LaTeX enumerate environments, formatting commands,
    # hyperlinks, DOI/arXiv/Zbl macros, and the remaining bibliography text.
    result = subprocess.run(
        [
            "pandoc",
            "--from=latex",
            "--to=html",
            "--wrap=none",
            "--mathjax",
        ],
        input=source,
        text=True,
        encoding="utf-8",
        capture_output=True,
    )
    if result.returncode:
        print(result.stderr, file=sys.stderr)
        return result.returncode

    papers = load_papers()
    pages = {}

    # Make each title link to the entry's own page, papers/<slug>.html,
    # and collect what goes on that page.
    def improve_entry(match):
        entry = match.group(1)

        author = '<span class="self-author">G. Pfeiffer</span>'
        # Co-authored entries begin with "(with ...)".
        # if entry.lstrip().startswith("(with "):
        #     entry = author + " " + entry.lstrip()
        # else:
        #     entry = author + "<br />\n" + entry

        # The title is the first line of a single-author entry, and the
        # line after the "(with ...)" line of a co-authored one.
        if entry.lstrip().startswith("(with "):
            title_pattern = r'(<br\s*/>\s*)(.*?)(<br\s*/>)'
        else:
            title_pattern = r'^(\s*)(.*?)(<br\s*/>)'
        title_match = re.search(
            title_pattern,
            entry,
            flags=re.DOTALL | re.IGNORECASE,
        )
        if title_match is not None:
            paper = find_paper(papers, entry)
            href = f"papers/{paper['slug']}.html"
            title_html = title_match.group(2)
            with_match = re.match(r"\s*\(with\s+(.*?)\)\s*<br", entry, flags=re.DOTALL)
            pages[paper["slug"]] = (
                paper,
                title_html,
                with_match.group(1) if with_match else "",
                entry[title_match.end(3):],
            )
            linked_title = (
                f'<a class="publication-title" href="{href}">'
                f'{title_html}</a>'
            )
            entry = (
                entry[:title_match.start(2)]
                + linked_title
                + entry[title_match.end(2):]
            )

        return "<li><p>" + entry + "</p></li>"

    bibliography_html = re.sub(
        r"<li><p>(.*?)</p></li>",
        improve_entry,
        result.stdout,
        flags=re.DOTALL,
    )

    pdf_link = build_pdf(source_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Publications of Götz Pfeiffer: books, articles, preprints and theses, with links to DOIs, arXiv, MathSciNet and zbMATH.">
  <link rel="icon" href="favicon.svg" type="image/svg+xml">
  <title>Publications — Götz Pfeiffer</title>
  <link rel="stylesheet" href="style.css">
  <script defer src="https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-chtml.js"></script>
</head>
<body>
<div class="container">
  {masthead("", "publications.html")}
  <main class="publications">
    <div class="publication-search">
      <label for="publication-query">Search publications</label>
      <input id="publication-query" type="search"
             placeholder="Search by title, co-author, journal, year, DOI, arXiv…"
             autocomplete="off">
      <div id="search-status" class="search-status" aria-live="polite"></div>
    </div>
    {pdf_link}
{bibliography_html}
  </main>
  <footer>© Götz Pfeiffer</footer>
</div>
<script>
  (() => {{
    const input = document.getElementById("publication-query");
    const status = document.getElementById("search-status");
    const lists = Array.from(document.querySelectorAll("main > ol"));
    const entries = lists.flatMap(list =>
      Array.from(list.querySelectorAll(":scope > li")).map(item => ({{ item, list }}))
    );
    const total = entries.length;

    function filterPublications() {{
      const query = input.value.trim().toLocaleLowerCase();
      let visible = 0;

      for (const {{ item, list }} of entries) {{
        const matches = item.textContent.toLocaleLowerCase().includes(query);
        item.hidden = !matches;
        if (matches) visible++;
      }}

      for (const list of lists) {{
        const hasVisible = Array.from(list.children).some(item => !item.hidden);
        list.hidden = !hasVisible;
        const heading = list.previousElementSibling;
        if (heading && heading.matches("p")) heading.hidden = !hasVisible;
      }}

      status.textContent = query
        ? `${{visible}} of ${{total}} publications`
        : `${{total}} publications`;
    }}

    input.addEventListener("input", filterPublications);
    filterPublications();
  }})();
</script>
</body>
</html>
"""
    output_path.write_text(page, encoding="utf-8")
    print(f"Wrote {output_path}")

    missing = {p["slug"] for p in papers} - set(pages)
    if missing:
        print(f"Warning: no entry for {sorted(missing)}", file=sys.stderr)
    paper_dir = output_path.parent / "papers"
    paper_dir.mkdir(exist_ok=True)
    # Pages follow the order of the publications list.
    order = [(slug, plain(clean_title(args[1]))) for slug, args in pages.items()]
    for i, (slug, args) in enumerate(pages.items()):
        prev = order[i - 1] if i > 0 else None
        next_ = order[i + 1] if i + 1 < len(order) else None
        text = paper_page(*args, prev=prev, next_=next_)
        (paper_dir / f"{slug}.html").write_text(text, encoding="utf-8")
    print(f"Wrote {len(pages)} pages in {paper_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
