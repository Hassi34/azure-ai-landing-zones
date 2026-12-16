"""HTML building blocks shared by every page of the lab guide. Pure standard library.

Use these instead of hand-written HTML so every page looks and links the same:
  chips, cmd, todo/todos, table, call, check, path      — setup-style blocks: numbered instructions with Check lines
  pg, adr, term, test_link                              — cross-links (every reference becomes a link)
  learn_list, talk, labprod, pill, figure, kv, steps_ol — new building blocks for this guide
"""
import html
import re

from lib import NAMES, NAV

E = html.escape


# ------------------------------------------------------------------ cross-links
def pg(fname_or_num, text=None, anchor=None):
    """Link to a page by file name or by its two-digit number: pg("05") or pg("05-ai-gateway.html", "the gateway")."""
    f = fname_or_num
    if len(f) == 2 and f.isdigit():
        f = next(n for n, _, _ in NAV if n.startswith(f))
    label = text or f"{f[:2]} · {NAMES[f]}"
    return f'<a class="xref" href="{f}{"#" + anchor if anchor else ""}">{label}</a>'


def adr(n, text=None):
    """Link to a decision on page 15: adr(7) → ADR-007."""
    code = f"ADR-{int(n):03d}"
    return f'<a class="xref adr" href="15-decisions.html#adr-{int(n):03d}" title="Decision {code}">{text or code}</a>'


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def term(word, text=None):
    """Link a glossary term (page 16): term("private endpoint")."""
    return f'<a class="xref term" href="16-reference.html#g-{slug(word)}" title="Glossary: {E(word)}">{text or word}</a>'


def test_link(tid, text=None):
    """Link to a test on page 13: test_link("T5")."""
    return f'<a class="xref test" href="13-prove-it-tests.html#{tid.lower()}">{text or tid}</a>'


# ------------------------------------------------------------------ setup-style blocks
def chips(where, who, cost, needs=None, time=None):
    out = [f'<span class="chip where"><b>Where</b> {where}</span>', f'<span class="chip who"><b>Who</b> {who}</span>',
           f'<span class="chip cost"><b>Cost</b> {cost}</span>']
    if needs:
        out.append(f'<span class="chip needs"><b>Needs</b> {needs}</span>')
    if time:
        out.append(f'<span class="chip time"><b>Time</b> {time}</span>')
    return f'<div class="chips">{"".join(out)}</div>'


# File contents shown in a command block (not shell): their comments are copied as they are.
_NOT_SHELL = (".yaml", ".yml", ".tfvars", ".tf", ".hcl", ".xml", ".json", ".py", "excerpt", "(part)", "kql")


def _comment_at(line):
    """Index where a shell comment starts in line, or -1: a # outside quotes, at the start or after whitespace.
    ${k#*=} and ${#VAR} are not comments (no whitespace before the #); "^  # " inside quotes is not either."""
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
            elif ch == "\\" and quote == '"':
                continue
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return i
    return -1


def cmd(code, title="Terminal"):
    """A command block with a Copy button. In shell blocks the comments are shown but greyed out and left out of what is
    copied (the Copy button and a manual selection): zsh, the macOS shell, doesn't treat a pasted # as a comment, so a
    copied comment would reach the command as extra arguments."""
    code = code.strip()
    if any(s in title.lower() for s in _NOT_SHELL):
        return (f'<div class="cmd"><div class="cmd-h"><span>{E(title)}</span><button class="copy" type="button">Copy</button></div>'
                f'<pre><code>{E(code)}</code></pre></div>')
    out = []
    for line in code.split("\n"):
        i = _comment_at(line)
        if i < 0:
            out.append(E(line))
        elif line[:i].strip() == "":
            out.append(f'<span class="cmt cmt-line">{E(line)}</span>')
        else:
            body = line[:i].rstrip()
            out.append(E(body) + f'<span class="cmt">{E(line[len(body):])}</span>')
    return (f'<div class="cmd"><div class="cmd-h"><span>{E(title)}</span><button class="copy" type="button">Copy</button></div>'
            f'<pre><code>{chr(10).join(out)}</code></pre></div>')


def todo(key, text, detail=""):
    """One numbered instruction with its details underneath (a plain list item: nothing to tick, nothing saved).
    key: a short name for the instruction, kept for readability of the page source."""
    return (f'<li class="todo" data-k="{E(key)}"><div class="todo-t">{text}</div>'
            f'{f"<div class=todo-d>{detail}</div>" if detail else ""}</li>')


def todos(*items):
    return f'<ol class="todos">{"".join(items)}</ol>'


def table(head, rows, cls="t"):
    th = "".join(f"<th>{h}</th>" for h in head)
    tb = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><tr>{th}</tr>{tb}</table>'


def call(text, warn=False):
    return f'<div class="callout{" warn" if warn else ""}">{text}</div>'


def check(*lines):
    """The "Check:" lines of a step: what you see when it worked."""
    return '<div class="done-when"><b>Check</b><ul>' + "".join(f"<li>{x}</li>" for x in lines) + "</ul></div>"


def path(*parts):
    """Portal click path: path("Subscriptions", "sub-platform", "Overview")."""
    return " → ".join(f"<b>{p}</b>" if i == len(parts) - 1 else E(p) for i, p in enumerate(parts))


# ------------------------------------------------------------------ new blocks
def learn_list(*items):
    return list(items)


def talk(*points):
    """'In the hospital' box: what changes in production and how to explain the choice in an interview."""
    return '<div class="talk"><b>In the hospital</b><ul>' + "".join(f"<li>{p}</li>" for p in points) + "</ul></div>"


def labprod(rows):
    """Lab vs production table. rows: (topic, lab, production)."""
    return table(["Topic", '<span class="pill lab">Lab</span>', '<span class="pill prod">Production</span>'], rows, "t labprod")


def pill(kind, text):
    """Pill. kind: done (green) | now (blue) | todo / grey (neutral) | blocked (red) | lab | prod."""
    return f'<span class="pill {kind}">{E(text)}</span>'


def figure(d, caption, label=None):
    """Embed a lib.D diagram inside a guide page."""
    return f'<figure>{d.svg(label or caption)}<figcaption>{caption}</figcaption></figure>'


def kv(rows):
    """Two-column key/value table."""
    return table(["", ""], rows, "t kv")


def steps_ol(*items):
    """Numbered list with big step numbers (for short procedures inside a section)."""
    return '<ol class="bigsteps">' + "".join(f"<li>{x}</li>" for x in items) + "</ol>"
