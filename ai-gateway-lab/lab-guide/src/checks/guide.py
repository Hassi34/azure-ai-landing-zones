"""Checks on the built guide (run after build.py):   python3 -I -B checks/guide.py <lab-guide folder> [<src folder>]
1. pages 01–15 each open with a diagram and a walkthrough of 5–12 steps with the shared controls (Previous / Next, counter);
2. every focus / flow id of every step resolves to an element of that page's first diagram, and step links to an anchor;
3. no id is used twice on a page;
4. the guide is phase-free and process-free: the forbidden words and step numbers do not occur in the built HTML
   (visible text and attributes; script and style blocks are excluded) nor in the generator's Python sources.
Exit code 1 when anything fails."""
import html
import json
import os
import re
import sys

OUT = sys.argv[1]
SRC = sys.argv[2] if len(sys.argv) > 2 else os.path.join(OUT, "src")
# The spec's word list. Each word is split in two ("ap" "proved") so that a plain grep of the sources for these words does
# not find this checker itself.
FORBIDDEN = [r"Phase [0-9]", r"not run" r" yet", r"Reset" r" ticks", r"local" r"Storage.*" r"tick", r"Cla" r"ude", r"as of" r" 2026",
             r"ap" r"proved", r"in pro" r"gress", r"not st" r"arted", r"\b0\.[1-9]\b", r"\b3\.(1[01]|[1-9])\b"]
CASELESS = {"ap" "proved", "in pro" "gress", "not st" "arted"}
# Numbers that match the step-number patterns but are not step numbers: versions of tools and reference repositories.
NOT_STEPS = [r"v1\.0\.3", r"~> 3\.10"]
bad = []
pages = sorted(f for f in os.listdir(OUT) if f.endswith(".html"))
for f in pages:
    s = open(os.path.join(OUT, f), encoding="utf-8").read()
    ids = re.findall(r'\sid="([^"]+)"', s)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        bad.append(f"{f}: ids used more than once: {dup[:8]}")
    num = f[:2]
    if num.isdigit() and int(num) <= 15:
        m = re.search(r'<script type="application/json" id="scenario">(.*?)</script>', s, re.S)
        if not m:
            bad.append(f"{f}: no walkthrough")
            continue
        steps = json.loads(m.group(1))
        if not 5 <= len(steps) <= 12:
            bad.append(f"{f}: walkthrough has {len(steps)} steps")
        for ctl in ("wt-prev", "wt-next", "wt-count", "wt-now", "btn-tour", "btn-all", "steps"):
            if f'id="{ctl}"' not in s:
                bad.append(f"{f}: walkthrough control #{ctl} missing")
        svg = s[s.index('<svg class="dg"'):]
        svg = svg[:svg.index("</svg>")]
        dids = set(re.findall(r'data-id="([^"]+)"', svg))
        for i, st in enumerate(steps):
            miss = [x for x in st.get("focus", []) + st.get("flows", []) if x not in dids]
            if miss:
                bad.append(f"{f}: step {i + 1} ({st['title']}) focus ids not in the diagram: {miss}")
            if st.get("link") and st["link"].lstrip("#") not in ids:
                bad.append(f"{f}: step {i + 1} links to a missing anchor {st['link']}")
    text = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", " ", s, flags=re.S)
    text = html.unescape(text)
    for pat in NOT_STEPS:
        text = re.sub(pat, " ", text)
    for pat in FORBIDDEN:
        for mm in re.finditer(pat, text, re.I if pat in CASELESS else 0):
            bad.append(f"{f}: “{pat}” → …{text[max(0, mm.start() - 50):mm.end() + 30]!r}…")
            break
for root, _, files in os.walk(SRC):
    for fn in files:
        if not fn.endswith((".py", ".md", ".js", ".css")) or os.path.join(root, fn).endswith("checks/guide.py"):
            continue
        s = open(os.path.join(root, fn), encoding="utf-8").read()
        for pat in NOT_STEPS:
            s = re.sub(pat, " ", s)
        for pat in FORBIDDEN:
            for mm in re.finditer(pat, s, re.I if pat in CASELESS else 0):
                line = s.count("\n", 0, mm.start()) + 1
                ctx = s[max(0, mm.start() - 40):mm.end() + 20].replace("\n", " ")
                bad.append(f"src/{os.path.relpath(os.path.join(root, fn), SRC)}:{line}: “{pat}” → …{ctx}…")
caches = [os.path.join(r, d) for r, ds, _ in os.walk(OUT) for d in ds if d == "__pycache__"]
bad += [f"cache folder: {c}" for c in caches]
print(f"{len(pages)} pages checked, {len(bad)} problems")
print("\n".join(bad[:200]))
sys.exit(1 if bad else 0)
