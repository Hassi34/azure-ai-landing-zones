"""Every href in every built page must point at an existing page and, if it has a #fragment, an existing id
(or #step-N, a step of that page's walkthrough)."""
import html, json, os, re, sys
OUT = sys.argv[1]
pages = {f: open(os.path.join(OUT, f), encoding="utf-8").read() for f in os.listdir(OUT) if f.endswith(".html")}
ids = {f: set(re.findall(r'\sid="([^"]+)"', s)) for f, s in pages.items()}
# #step-N opens step N of a page's walkthrough (diagram.js): valid when the page's walkthrough has at least N steps.
for f, s in pages.items():
    m = re.search(r'<script type="application/json" id="scenario">(.*?)</script>', s, re.S)
    if m:
        ids[f] |= {f"step-{k + 1}" for k in range(len(json.loads(m.group(1))))}
bad, n = [], 0
for f, s in sorted(pages.items()):
    s = re.sub(r"<script\b.*?</script>", " ", s, flags=re.S)   # inlined JS builds its own links at run time
    for href in re.findall(r'href="([^"]+)"', s):
        href = html.unescape(href)
        if href.startswith(("http://", "https://", "mailto:")) or href.startswith("#i-"):
            continue
        n += 1
        target, _, frag = href.partition("#")
        target = target or f
        if target not in pages:
            bad.append(f"{f}: missing page {href}")
        elif frag and frag != "top" and frag not in ids[target]:
            bad.append(f"{f}: missing anchor {href}")
print(f"{len(pages)} pages, {n} internal links checked, {len(bad)} broken")
print("\n".join(bad[:60]))
