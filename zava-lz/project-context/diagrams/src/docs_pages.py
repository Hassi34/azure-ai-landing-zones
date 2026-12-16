"""The project-context documents (../../*.md) rendered as HTML pages in ../docs/, so the gallery can link to
every one of them. A small Markdown subset (what these documents use): headings, paragraphs, lists, tables,
fenced code, block quotes, inline code, bold, italics and links. Standard library only."""
import html
import os
import re

from lib import ASSETS, navbar, pager

HERE = os.path.dirname(os.path.abspath(__file__))
DIAGRAMS = os.path.dirname(HERE)
CONTEXT = os.path.dirname(DIAGRAMS)
OUT = os.path.join(DIAGRAMS, "docs")

# Reading order (the README's table).
DOCS = ["README.md", "01-why-this-exists.md", "02-how-we-work.md", "03-architecture-at-a-glance.md", "04-progress-log.md",
        "05-trajectory.md", "06-key-decisions.md", "07-resume-guide.md"]


def out_name(md):
    return os.path.splitext(md)[0] + ".html"


def title_of(md):
    with open(os.path.join(CONTEXT, md), encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("# "):
                return line[2:].strip()
    return md


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>", "", s).lower()).strip("-")


def fix_href(href):
    """Rewrite a link written relative to project-context/ so it works from diagrams/docs/."""
    if re.match(r"^[a-z]+:|^#", href):
        return href
    path, _, frag = href.partition("#")
    target = os.path.normpath(os.path.join(CONTEXT, path))
    if os.path.dirname(target) == CONTEXT and os.path.basename(target) in DOCS:
        rel = out_name(os.path.basename(target))
    else:
        rel = os.path.relpath(target, OUT)
    return rel + ("#" + frag if frag else "")


def inline(s):
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    s = re.sub(r"`([^`]+)`", keep, s)
    s = html.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
               lambda m: f'<a href="{html.escape(fix_href(html.unescape(m.group(2))))}">{m.group(1)}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?![\s*])(.+?)(?<![\s*])\*(?![\w*])", r"<i>\1</i>", s)
    return re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{html.escape(codes[int(m.group(1))])}</code>", s)


def cells(line):
    """Split a table row on | outside backticks."""
    out, cur, code = [], "", False
    for ch in line.strip().strip("|"):
        if ch == "`":
            code = not code
        if ch == "|" and not code:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [c.strip() for c in out]


ITEM = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def render_list(lines):
    """lines: list items with continuations. Nested by indentation."""
    html_, stack = [], []  # stack of (indent, tag)
    for indent, marker, text in lines:
        tag = "ol" if marker[0].isdigit() else "ul"
        while stack and indent < stack[-1][0]:
            html_.append(f"</li></{stack.pop()[1]}>")
        if not stack or indent > stack[-1][0]:
            html_.append(f"<{tag}><li>")
            stack.append((indent, tag))
        else:
            html_.append("</li><li>")
        html_.append(inline(text))
    while stack:
        html_.append(f"</li></{stack.pop()[1]}>")
    return "".join(html_)


def md_to_html(text):
    lines = text.splitlines()
    out, i, toc, skipped_h1 = [], 0, [], False
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(lines[i + 1:j]))}</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            level, t = len(m.group(1)), inline(m.group(2).strip())
            if level == 1 and not skipped_h1:
                skipped_h1 = True  # shown in the page header
            else:
                a = slug(t)
                if level == 2:
                    toc.append((a, re.sub(r"<[^>]+>", "", t)))
                out.append(f'<h{level} id="{a}">{t}</h{level}>')
            i += 1
            continue
        if line.strip() in ("---", "***"):
            out.append("<hr>")
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|?\s*:?-{2,}", lines[i + 1]):
            head = cells(line)
            rows, j = [], i + 2
            while j < len(lines) and lines[j].startswith("|"):
                rows.append(cells(lines[j]))
                j += 1
            th = "".join(f"<th>{inline(c)}</th>" for c in head)
            tb = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f'<table class="t"><tr>{th}</tr>{tb}</table>')
            i = j
            continue
        if line.startswith(">"):
            j, buf = i, []
            while j < len(lines) and lines[j].startswith(">"):
                buf.append(lines[j].lstrip("> ").rstrip())
                j += 1
            out.append(f"<blockquote>{inline(' '.join(buf))}</blockquote>")
            i = j
            continue
        if ITEM.match(line):
            items, j = [], i
            while j < len(lines) and lines[j].strip():
                mm = ITEM.match(lines[j])
                if mm:
                    items.append([len(mm.group(1)), mm.group(2), mm.group(3).strip()])
                elif items and lines[j].startswith(" "):
                    items[-1][2] += " " + lines[j].strip()
                else:
                    break
                j += 1
            out.append(render_list(items))
            i = j
            continue
        j, buf = i, []
        while j < len(lines) and lines[j].strip() and not re.match(r"^(#{1,6}\s|```|\||>)", lines[j]) and not ITEM.match(lines[j]):
            buf.append(lines[j].strip())
            j += 1
        out.append(f"<p>{inline(' '.join(buf))}</p>")
        i = j
    return "".join(out), toc


def doc_page(md):
    with open(os.path.join(CONTEXT, md), encoding="utf-8") as fh:
        body, toc = md_to_html(fh.read())
    title = title_of(md)
    idx = DOCS.index(md)
    prev_ = DOCS[idx - 1] if idx > 0 else None
    next_ = DOCS[idx + 1] if idx + 1 < len(DOCS) else None
    pn = lambda d: (out_name(d), title_of(d)) if d else None
    bar = navbar("../index.html", [("../index.html#c-docs", "Documents", "cat"), ("#top", title, "page")], pn(prev_), pn(next_))
    docs_nav = "".join(f'<a href="{out_name(d)}"{" class=cur" if d == md else ""}>{html.escape(title_of(d))}</a>' for d in DOCS)
    here = "".join(f'<a href="#{a}">{html.escape(t)}</a>' for a, t in toc)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} — Zava</title>
<style>{ASSETS["css"]}</style>
<script>{ASSETS["js"]}</script>
</head>
<body>
{bar}
<header class="top">
  <div>
    <div class="crumb">Zava · project context · document</div>
    <h1>{html.escape(title)}</h1>
    <p class="sub">Project document <code>project-context/{html.escape(md)}</code>, shown as a page. The Markdown file is the source; edit it there.</p>
  </div>
  <div class="spacer"></div>
  <div class="toolbar"><button id="btn-theme" type="button">◐ Theme</button></div>
</header>
<div class="guide doc">
  <nav class="toc"><b>Documents</b>{docs_nav}{"<b class=sp>On this page</b>" + here if here else ""}<b class="sp">More</b><a href="../index.html">⌂ All diagrams and documents</a><a href="../13-network-guide.html">Network guide</a><a href="../14-setup-guide.html">Setup guide</a></nav>
  <article>{body}{pager(pn(prev_), pn(next_), "../index.html")}</article>
</div>
</body>
</html>
"""


def build():
    os.makedirs(OUT, exist_ok=True)
    built = []
    for md in DOCS:
        with open(os.path.join(OUT, out_name(md)), "w", encoding="utf-8") as fh:
            fh.write(doc_page(md))
        built.append("docs/" + out_name(md))
    return built


def listing():
    """(href from diagrams/, title) for the gallery."""
    return [("docs/" + out_name(md), title_of(md)) for md in DOCS]
