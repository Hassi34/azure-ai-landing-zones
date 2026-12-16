"""Small SVG/HTML toolkit for the AI gateway lab guide (adapted from the Zava project-context diagrams).
Pure standard library.

Vocabulary (matches assets/diagram.css):
  containers: tenant, region, mg, sub, rg, vnet, snet, zone, plain, note, warn
  flows:      data, dns, log, mgmt, egress, peer, id
Every drawn element can carry `props` (list of (key, value)) shown on hover and in the details panel.
"""
import html
import ipaddress
import json
import re

ESC = html.escape

import os as _os
_A = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "assets")
ASSETS = {k: open(_os.path.join(_A, f), encoding="utf-8").read() for k, f in (("css", "diagram.css"), ("js", "diagram.js"))}


def usable(cidr):
    """Azure reserves 5 addresses per subnet."""
    return ipaddress.ip_network(cidr).num_addresses - 5


def span(cidr):
    n = ipaddress.ip_network(cidr)
    return f"{n.network_address} – {n.broadcast_address}"


class D:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.back = []   # containers
        self.mid = []    # flows / wires
        self.front = []  # nodes, labels
        self.box = {}

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _attrs(id_, title, kind, props, extra_cls=""):
        a = []
        if id_:
            a.append(f'data-id="{ESC(id_)}"')
        if title:
            a.append(f'data-title="{ESC(title)}"')
        if kind:
            a.append(f'data-kind="{ESC(kind)}"')
        if props:
            a.append(f"data-props='{ESC(json.dumps([[str(k), str(v)] for k, v in props]), quote=True)}'")
        if extra_cls:
            a.append(f'class="{extra_cls}"')
        return " ".join(a)

    def pt(self, id_, side="c", dx=0, dy=0):
        x, y, w, h = self.box[id_]
        return {
            "c": (x + w / 2, y + h / 2), "l": (x, y + h / 2), "r": (x + w, y + h / 2),
            "t": (x + w / 2, y), "b": (x + w / 2, y + h),
            "tl": (x, y), "tr": (x + w, y), "bl": (x, y + h), "br": (x + w, y + h),
        }[side][0] + dx, {
            "c": (x + w / 2, y + h / 2), "l": (x, y + h / 2), "r": (x + w, y + h / 2),
            "t": (x + w / 2, y), "b": (x + w / 2, y + h),
            "tl": (x, y), "tr": (x + w, y), "bl": (x, y + h), "br": (x + w, y + h),
        }[side][1] + dy

    # ------------------------------------------------------------------ containers
    def container(self, id_, x, y, w, h, kind, title, val=None, icon=None, props=None, cls="",
                  sub=None, cap=None, layer="back", rx=6):
        self.box[id_] = (x, y, w, h)
        g = [f'<g {self._attrs(id_, title, kind_label(kind), props, ("hit " + cls).strip())}>']
        g.append(f'<rect class="c-{kind} {cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/>')
        tx = x + 10
        if icon:
            g.append(f'<use href="#i-{icon}" x="{x + 8}" y="{y + 7}" width="18" height="18"/>')
            tx = x + 31
        if cap:
            g.append(f'<text class="t-cap" x="{tx}" y="{y + 13}">{ESC(cap)}</text>')
            g.append(f'<text class="t-title" x="{tx}" y="{y + 27}">{ESC(title)}</text>')
            vy = y + 40
        else:
            g.append(f'<text class="t-title" x="{tx}" y="{y + 20}">{ESC(title)}</text>')
            vy = y + 33
        if val:
            g.append(f'<text class="t-val" x="{tx}" y="{vy}">{ESC(val)}</text>')
        if sub:
            g.append(f'<text class="t-sub" x="{tx}" y="{vy + (13 if val else 0)}">{ESC(sub)}</text>')
        g.append("</g>")
        (self.back if layer == "back" else self.front).append("".join(g))

    def snet(self, id_, x, y, w, h, name, cidr, note=None, off=False, props=None, icon="snet"):
        self.box[id_] = (x, y, w, h)
        p = [("Subnet", name), ("CIDR", cidr), ("Range", span(cidr)), ("Usable IPs", usable(cidr))] + (props or [])
        cls = "c-snet off" if off else "c-snet"
        g = [f'<g {self._attrs(id_, name, "Subnet", p, "hit")}>',
             f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="3"/>',
             f'<use href="#i-{icon}" x="{x + 6}" y="{y + 6}" width="14" height="14"/>',
             f'<text class="t-label" x="{x + 24}" y="{y + 17}" font-weight="600">{ESC(name)}</text>',
             f'<text class="t-val" x="{x + 24}" y="{y + 30}">{ESC(cidr)} · {usable(cidr)} usable</text>']
        if note:
            g.append(f'<text class="t-small" x="{x + 24}" y="{y + 42}">{ESC(note)}</text>')
        g.append("</g>")
        self.back.append("".join(g))

    # ------------------------------------------------------------------ nodes
    def node(self, id_, x, y, icon, label, val=None, props=None, w=118, off=False, kind="Resource",
             sub=None, h=None):
        h = h or (74 if (val and sub) else 62 if (val or sub) else 50)
        self.box[id_] = (x, y, w, h)
        cls = "node off" if off else "node"
        g = [f'<g {self._attrs(id_, label, kind, props, cls)}>',
             f'<rect class="tile" x="{x}" y="{y}" width="{w}" height="{h}" rx="5"/>',
             f'<use href="#i-{icon}" x="{x + w / 2 - 13}" y="{y + 5}" width="26" height="26"/>',
             f'<text class="t-label" x="{x + w / 2}" y="{y + 43}" text-anchor="middle">{ESC(label)}</text>']
        yy = y + 43
        if val:
            yy += 12
            g.append(f'<text class="t-val" x="{x + w / 2}" y="{yy}" text-anchor="middle">{ESC(val)}</text>')
        if sub:
            yy += 12
            g.append(f'<text class="t-small" x="{x + w / 2}" y="{yy}" text-anchor="middle">{ESC(sub)}</text>')
        g.append("</g>")
        self.front.append("".join(g))

    def row(self, id_, x, y, icon, label, val=None, props=None, w=230, off=False, kind="Resource"):
        """Compact horizontal node: icon left, label and value right."""
        h = 34 if val else 26
        self.box[id_] = (x, y, w, h)
        cls = "node off" if off else "node"
        g = [f'<g {self._attrs(id_, label, kind, props, cls)}>',
             f'<rect class="tile" x="{x}" y="{y}" width="{w}" height="{h}" rx="4"/>',
             f'<use href="#i-{icon}" x="{x + 5}" y="{y + (h - 20) / 2}" width="20" height="20"/>',
             f'<text class="t-label" x="{x + 30}" y="{y + 15 if val else y + 17}">{ESC(label)}</text>']
        if val:
            g.append(f'<text class="t-val" x="{x + 30}" y="{y + 28}">{ESC(val)}</text>')
        g.append("</g>")
        self.front.append("".join(g))

    # ------------------------------------------------------------------ flows and text
    def flow(self, id_, pts, kind="data", label=None, lx=None, ly=None, speed=70, both=False, static=False,
             props=None, curve=False):
        if isinstance(pts, str):
            d = pts
        elif curve and len(pts) == 2:
            (x1, y1), (x2, y2) = pts
            mx = (x1 + x2) / 2
            d = f"M{x1:.1f},{y1:.1f} C{mx:.1f},{y1:.1f} {mx:.1f},{y2:.1f} {x2:.1f},{y2:.1f}"
        else:
            d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        cls = f"flow {kind}" + (" static" if static else "")
        title = label or kind_label(kind)
        attrs = self._attrs(id_, title, f"Flow · {kind_label(kind)}", props)
        both_attr = ' data-both="1"' if both else ""
        self.mid.append(f'<path id="{ESC(id_)}" {attrs} class="{cls}" d="{d}" data-speed="{speed}"{both_attr}/>')
        if label and lx is not None:
            self.front.append(f'<text class="t-flow" x="{lx}" y="{ly}" text-anchor="middle" data-id="{ESC(id_)}">{ESC(label)}</text>')

    def wire(self, pts, cls="wire"):
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.mid.append(f'<path class="{cls}" d="{d}"/>')

    def text(self, x, y, s, cls="t-label", anchor="start", id_=None, weight=None):
        a = f' data-id="{ESC(id_)}"' if id_ else ""
        w = f' font-weight="{weight}"' if weight else ""
        self.front.append(f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}"{a}{w}>{ESC(s)}</text>')

    def lines(self, x, y, items, cls="t-small", gap=13, anchor="start"):
        for i, s in enumerate(items):
            self.text(x, y + i * gap, s, cls, anchor)

    def badge(self, x, y, s, color="", w=None):
        w = w or (len(s) * 5.8 + 12)
        self.front.append(f'<g><rect class="badge {color}" x="{x}" y="{y}" width="{w}" height="15" rx="7.5"/>'
                          f'<text class="badge-t" x="{x + w / 2}" y="{y + 11}" text-anchor="middle">{ESC(s)}</text></g>')
        return w

    def pin(self, x, y, n):
        self.front.append(f'<g class="keep"><circle class="pin" cx="{x}" cy="{y}" r="9"/>'
                          f'<text class="pin-t" x="{x}" y="{y + 3.50}" text-anchor="middle">{n}</text></g>')

    def callout(self, id_, x, y, w, n, lines, kind="dns"):
        """Numbered note for one hop of a walk-through step. Hidden unless the step that lists id_ in its
        focus is on (class spin), so it can sit on top of content the step fades out."""
        h = 10 + 13 * len(lines)
        self.box[id_] = (x, y, w, h)
        g = [f'<g data-id="{ESC(id_)}" class="spin">',
             f'<rect class="callout-box {kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="5"/>',
             f'<circle class="pin {kind}" cx="{x + 13}" cy="{y + h / 2}" r="9"/>',
             f'<text class="pin-t" x="{x + 13}" y="{y + h / 2 + 3.50}" text-anchor="middle">{n}</text>']
        for i, s in enumerate(lines):
            g.append(f'<text class="{"t-label" if i == 0 else "t-small"}" x="{x + 28}" y="{y + 16 + i * 13}">{ESC(s)}</text>')
        g.append("</g>")
        self.front.append("".join(g))

    def raw(self, s, layer="front"):
        (self.front if layer == "front" else self.back).append(s)

    def svg(self, label):
        return (f'<svg class="dg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" '
                f'aria-label="{ESC(label)}" xmlns="http://www.w3.org/2000/svg">'
                + "".join(self.back) + '<g class="flows">' + "".join(self.mid) + "</g>" + "".join(self.front) + "</svg>")


def kind_label(k):
    return {"tenant": "Entra tenant", "region": "Azure region", "mg": "Management group", "sub": "Subscription",
            "rg": "Resource group", "vnet": "Virtual network", "snet": "Subnet", "zone": "Boundary",
            "plain": "Group", "note": "Note", "warn": "Note", "data": "Data / request", "dns": "DNS resolution",
            "log": "Logs / telemetry", "mgmt": "Control / deployment", "egress": "Internet egress (via firewall)",
            "peer": "VNet peering", "id": "Identity / token", "blocked": "Refused request (401 / 403 / 429)"}.get(k, k)


LEGEND_BOX = {
    "mg": "Management group", "sub": "Subscription", "rg": "Resource group", "vnet": "Virtual network",
    "snet": "Subnet", "zone": "Security / trust boundary", "region": "Azure region",
}
LEGEND_FLOW = {
    "data": "Request / data", "egress": "Egress via firewall", "dns": "DNS resolution", "log": "Logs, traces",
    "mgmt": "Deployment / control", "peer": "VNet peering", "id": "Identity token (OIDC/OBO)",
    "blocked": "Refused request (401 / 403 / 429)",
}
COLORS = {"data": "#0078d4", "dns": "#8661c5", "log": "#c27a00", "mgmt": "#6b7a8f", "egress": "#d13438",
          "peer": "#2f8f4e", "id": "#038387", "blocked": "#d13438"}
DASH = {"dns": "5 4", "log": "2 3", "mgmt": "6 3", "id": "4 3", "blocked": "4 4"}


def legend_html(boxes, flows):
    out = []
    for k in boxes:
        out.append(f'<div class="row"><svg width="30" height="16"><rect class="c-{k}" x="1" y="1" width="28" height="14" rx="3" '
                   f'style="fill:var(--{ {"mg": "mg", "sub": "sub", "rg": "rg", "vnet": "vnet", "snet": "snet", "zone": "zone", "region": "azure"}[k] }-soft, transparent)"/></svg>'
                   f'{ESC(LEGEND_BOX[k])}</div>')
    for k in flows:
        dash = f' stroke-dasharray="{DASH[k]}"' if k in DASH else ""
        sw = "3" if k == "peer" else "2"
        out.append(f'<div class="row"><svg width="30" height="16"><path d="M2 8 H28" stroke="{COLORS[k]}" stroke-width="{sw}"{dash}/>'
                   f'<circle cx="15" cy="8" r="4" fill="{COLORS[k]}"/></svg>{ESC(LEGEND_FLOW[k])}</div>')
    return '<div class="legend">' + "".join(out) + "</div>"



# --------------------------------------------------------------------------------------------- site map
# Every page of the lab guide, in reading order. (file, short name, kind) — kind "dia" = a page that opens with an
# interactive diagram and its walkthrough (01–15), "guide" = a reference page of searchable tables (16).
NAV = [
    ("01-why-and-scope.html", "Why & scope", "dia"),
    ("02-personas-and-repos.html", "Personas & repos", "dia"),
    ("03-architecture.html", "Architecture", "dia"),
    ("04-network-and-dns.html", "Network & DNS", "dia"),
    ("05-ai-gateway.html", "AI gateway", "dia"),
    ("06-identity-and-access.html", "Identity & access", "dia"),
    ("07-agent-landing-zone.html", "Agent landing zone", "dia"),
    ("08-onboarding-an-app.html", "Onboarding an app", "dia"),
    ("09-delivery-pipelines.html", "Delivery pipelines", "dia"),
    ("10-observability-finops.html", "Observability & FinOps", "dia"),
    ("11-security-guardrails.html", "Security, privacy & guardrails", "dia"),
    ("12-setup-guide.html", "Setup guide", "dia"),
    ("13-prove-it-tests.html", "Prove it: tests", "dia"),
    ("14-operate-and-teardown.html", "Operate & teardown", "dia"),
    ("15-decisions.html", "Decisions (ADRs)", "dia"),
    ("16-reference.html", "Reference & glossary", "guide"),
]
NAMES = {f: n for f, n, _ in NAV}
BRAND = "AI gateway lab"
# The home page groups the pages into three shelves of slabs. (anchor, title, page numbers)
GROUPS = [
    ("understand", "Understand the design", ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11"]),
    ("build", "Build & run", ["12", "13", "14"]),
    ("reference", "Reference", ["15", "16"]),
]
GROUP_OF = {n: (a, t) for a, t, ns in GROUPS for n in ns}
# What every page footer names besides its own sources: the code it describes.
CODE_SOURCES = "Code: aiplz-platform, aiplz-gateway-config and agent-staff-assistant, release v1.0.0."
WALK_MIN, WALK_MAX = 5, 12   # walkthrough length on every diagram page (checked at build time)


def _neighbours(fname):
    files = [f for f, _, _ in NAV]
    i = files.index(fname)
    prev_ = (NAV[i - 1][0], NAV[i - 1][1]) if i > 0 else ("index.html", "Lab guide home")
    next_ = (NAV[i + 1][0], NAV[i + 1][1]) if i + 1 < len(NAV) else ("index.html", "Lab guide home")
    return i, prev_, next_


def navbar(home, trail=(), prev_=None, next_=None, jumps=(), home_current=False):
    """Sticky bar at the top of every page: ⌂ Home › trail [› current section] … ← prev  next →  ↑ Top.
    trail: (href, text, kind) where kind "cat" (a level hidden on phones) or "page" (this page, links to the top).
    The current-section crumb (#bar-sect) is filled in by diagram.js on pages with a contents list."""
    cur = ' aria-current="page"' if home_current else ""
    crumbs = "".join(f'<li class="{k}"><a href="{h}"{" aria-current=page" if k == "page" else ""}>{ESC(t)}</a></li>'
                     for h, t, k in trail)
    right = ('<span class="jumps">' + "".join(f'<a class="pn" href="{h}">{ESC(t)}</a>' for h, t in jumps) + "</span>") if jumps else ""
    if prev_:
        right += f'<a class="pn" href="{prev_[0]}" title="Previous: {ESC(prev_[1])}">←<span> {ESC(prev_[1])}</span></a>'
    if next_:
        right += f'<a class="pn" href="{next_[0]}" title="Next: {ESC(next_[1])}"><span>{ESC(next_[1])} </span>→</a>'
    return (f'<nav class="bar" aria-label="Site navigation"><a class="home" href="{home}"{cur} title="Lab guide home: every part of the design as a slab">⌂ Home</a>'
            f'<ol class="trail">{crumbs}<li id="bar-sect" hidden></li></ol><span class="grow"></span>{right}'
            f'<a class="up" href="#top" title="Back to the top of this page">↑ Top</a></nav>')


def pager(prev_=None, next_=None, home="index.html"):
    """Links at the end of a page: previous · home · next."""
    return ('<nav class="pager" aria-label="Pages">'
            + (f'<a href="{prev_[0]}">← {ESC(prev_[1])}</a>' if prev_ else "<span></span>")
            + f'<a class="home" href="{home}">⌂ Lab guide home</a>'
            + (f'<a href="{next_[0]}">{ESC(next_[1])} →</a>' if next_ else "<span></span>")
            + "</nav>")


def _trail(fname):
    num = fname[:2]
    anchor, group = GROUP_OF[num]
    return [(f"index.html#{anchor}", group, "cat"), ("#top", f"{num} · {NAMES[fname]}", "page")]


def _footer(sources):
    return f'<footer class="src">{sources} {CODE_SOURCES}</footer>'


def _head(title):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{ESC(title)} — {BRAND}</title>
<style>{ASSETS["css"]}</style>
<script>{ASSETS["js"]}</script>
</head>"""


def _learn_html(learn):
    if not learn:
        return ""
    return '<div class="learn"><b>On this page you will learn</b><ul>' + "".join(f"<li>{x}</li>" for x in learn) + "</ul></div>"


def _sections_html(sections, labels):
    labels = labels or [str(k + 1) for k in range(len(sections))]
    toc = "".join(f'<a href="#{a}">{ESC(labels[k]) + ". " if labels[k] else ""}{ESC(t_)}</a>' for k, (a, t_, _) in enumerate(sections))
    body = "".join(f'<section id="{a}"><h2>{f"<span class=n>{ESC(labels[k])}</span>" if labels[k] else ""}{ESC(t_)}</h2>{h}</section>'
                   for k, (a, t_, h) in enumerate(sections))
    return toc, body


def check_steps(fname, svg, steps):
    """Build-time assertion: every walkthrough step highlights something that exists in the diagram, and the
    walkthrough has WALK_MIN–WALK_MAX steps. A step may also carry "link" (an anchor below the diagram)."""
    ids = set(re.findall(r'data-id="([^"]+)"', svg))
    if not WALK_MIN <= len(steps) <= WALK_MAX:
        raise ValueError(f"{fname}: the walkthrough has {len(steps)} steps (expected {WALK_MIN}–{WALK_MAX})")
    for i, s in enumerate(steps):
        if not s.get("title") or not s.get("text"):
            raise ValueError(f"{fname}: walkthrough step {i + 1} needs a title and a text")
        missing = [x for x in [*s.get("focus", []), *s.get("flows", [])] if x not in ids]
        if missing or not (s.get("focus") or s.get("flows")):
            raise ValueError(f"{fname}: walkthrough step {i + 1} ({s['title']}) highlights unknown ids {missing or '(none)'}")


def page(fname, title, subtitle, d, steps=None, boxes=(), flows=(), notes="", sources="", learn=None,
         below="", sections=None, labels=None, toc_title="On this page", script=""):
    """Diagram page: one large interactive SVG with its walkthrough in a side panel (Previous / Next, step counter,
    keyboard ← → Esc, #step-N in the URL), then the long-form content below it.
    learn: list of HTML strings ("On this page you will learn"). below: HTML under the diagram. sections: list of
    (anchor, title, html) rendered under `below` with a contents list beside them (labels: what each is numbered with)."""
    i, prev_, next_ = _neighbours(fname)
    num = fname[:2]
    bar = navbar("index.html", _trail(fname), prev_, next_)
    svg = d.svg(title)
    scen = walk = ""
    if steps:
        check_steps(fname, svg, steps)
        scen = f'<script type="application/json" id="scenario">{json.dumps(steps)}</script>'
        walk = f"""<section class="wt" id="wt" aria-label="Walkthrough">
      <div class="wt-head"><h2>Walkthrough</h2><span class="wt-count" id="wt-count" aria-live="polite">{len(steps)} steps</span></div>
      <div class="wt-nav"><button id="wt-prev" type="button" title="Previous step (←)">◀ Previous</button><button id="wt-next" type="button" title="Next step (→)">Next ▶</button></div>
      <div class="wt-now" id="wt-now"><b>Overview</b>Every part is shown. Press <b class="k">Next ▶</b> or the <b class="k">→</b> key to walk through the {len(steps)} steps: only the parts of each step light up.</div>
      <div class="wt-tools"><button id="btn-tour" type="button" title="Advance on its own every few seconds">▶ Play</button><button id="btn-all" type="button" title="Show every part again (Esc)">Show all</button></div>
      <ol class="steps" id="steps"></ol>
    </section>"""
    if sections:
        toc, body = _sections_html(sections, labels)
        rest = f"""<div class="guide below">
  <nav class="toc"><b>{ESC(toc_title)}</b>{toc}<b class="sp">More</b><a href="#top">↑ The diagram</a><a href="index.html">⌂ Lab guide home</a><a href="16-reference.html#glossary">Glossary</a></nav>
  <article>{below}{body}{pager(prev_, next_)}{_footer(sources)}</article>
</div>"""
    elif below:
        rest = f'<div class="guide solo"><article>{below}{pager(prev_, next_)}{_footer(sources)}</article></div>'
    else:
        rest = f'<div class="guide solo"><article>{pager(prev_, next_)}{_footer(sources)}</article></div>'
    return f"""{_head(title)}
<body>
{bar}
<header class="top" id="top">
  <div>
    <div class="crumb">{BRAND} · page {int(num)} of {len(NAV)}</div>
    <h1><span class="h-n">{num}</span>{ESC(title)}</h1>
    <p class="sub">{subtitle}</p>
  </div>
  <div class="spacer"></div>
  <div class="toolbar">
    <button id="btn-play" type="button">❚❚ Pause flows</button>
    <label>Speed <input id="rng-speed" type="range" min="0.25" max="3" step="0.25" value="1"></label>
    <button id="btn-vals" type="button" class="on">Values</button>
    <button id="btn-fit" type="button">Actual size</button>
    <button id="btn-theme" type="button" title="Light or dark">◐</button>
  </div>
</header>
<main class="layout">
  <section class="stage">{svg}</section>
  <aside class="panel">
    {walk}
    <h2>Details</h2>
    <div class="details" id="details"><div class="hint">Hover any element for its values; click to pin them here.</div></div>
    {_learn_html(learn)}
    <h2>Legend</h2>
    {legend_html(boxes, flows)}
    <h2>Notes</h2>
    <div class="notes">{notes}</div>
  </aside>
</main>
{rest}
{scen}
<script>{PAGE_JS}</script>
<script>{script}</script>
</body>
</html>
"""


def guide_page(fname, title, subtitle, sections, script="", sources="", flows_toolbar=True,
               toc_title="On this page", labels=None, learn=None):
    """Long-form page without a hero diagram (16 · Reference): contents list + sections of searchable tables.
    sections: list of (anchor, title, html). labels: what each section is numbered with (default 1, 2, 3 …; "" = none)."""
    i, prev_, next_ = _neighbours(fname)
    num = fname[:2]
    bar = navbar("index.html", _trail(fname), prev_, next_)
    toc, body = _sections_html(sections, labels)
    flow_buttons = ('<button id="btn-play" type="button">❚❚ Pause flows</button>'
                    '<label>Speed <input id="rng-speed" type="range" min="0.25" max="3" step="0.25" value="1"></label>'
                    '<button id="btn-vals" type="button" class="on">Values</button>') if flows_toolbar else ""
    return f"""{_head(title)}
<body>
{bar}
<header class="top" id="top">
  <div>
    <div class="crumb">{BRAND} · page {int(num)} of {len(NAV)}</div>
    <h1><span class="h-n">{num}</span>{ESC(title)}</h1>
    <p class="sub">{subtitle}</p>
  </div>
  <div class="spacer"></div>
  <div class="toolbar">
    {flow_buttons}
    <button id="btn-theme" type="button" title="Light or dark">◐</button>
  </div>
</header>
<div class="guide">
  <nav class="toc"><b>{ESC(toc_title)}</b>{toc}<b class="sp">More</b><a href="index.html">⌂ Lab guide home</a><a href="16-reference.html#glossary">Glossary</a></nav>
  <article>{_learn_html(learn)}{body}{pager(prev_, next_)}{_footer(sources)}</article>
</div>
<script>{PAGE_JS}</script>
<script>{script}</script>
</body>
</html>
"""


# Copy buttons on command blocks. Shell comments are shown for reading but never copied (zsh would pass a pasted
# "# …" to the command as arguments).
PAGE_JS = r"""
(function () {
  "use strict";
  document.querySelectorAll(".cmd .copy").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var code = btn.closest(".cmd").querySelector("code"), copy = code.cloneNode(true);
      // Comments are for reading only: zsh would pass a pasted "# ..." to the command as arguments.
      copy.querySelectorAll(".cmt-line").forEach(function (n) { n.remove(); });
      copy.querySelectorAll(".cmt").forEach(function (n) { n.remove(); });
      var text = copy.textContent.split("\n").map(function (s) { return s.replace(/\s+$/, ""); })
        .filter(function (s, i, a) { return s !== "" || (i > 0 && a[i - 1] !== ""); }).join("\n").replace(/^\n+|\n+$/g, "");
      function done(ok) {
        if (!ok) { var r = document.createRange(); r.selectNodeContents(code); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }
        btn.textContent = ok ? "Copied" : "Selected: press ⌘C";
        setTimeout(function () { btn.textContent = "Copy"; }, 2500);
      }
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
      } else {
        var ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select();
        var ok = false; try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
        document.body.removeChild(ta); done(ok);
      }
    });
  });
})();
"""
