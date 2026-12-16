# Diagram sources

The HTML pages in `../` are generated. Edit here, then run:

```bash
cd project-context/diagrams/src && python3 build.py          # all pages
python3 build.py d03 d04                                      # only some
```

| File | Holds |
|---|---|
| `data.py` | every value shown: tenant, subscriptions, address plan, hub/spoke subnets, costs |
| `lib.py` | drawing primitives (containers, subnets, nodes, rows, flows, pins), the page templates, and `navbar()` / `pager()` — the sticky ⌂ Home bar every page carries (Home › level › page › current section, ← → , ↑ Top) and the end-of-page links |
| `diagrams_a.py` … `diagrams_d.py` | one function per diagram (`d01` … `d12`) with layout, flows and walk-through steps |
| `guide_network.py` | page 13, the network guide (`d13`): sections, figures and the address calculator |
| `guide_setup.py` | page 14, the setup guide (`d14`): every first-build step with commands, copy buttons and tick boxes saved in the browser; keep it in step with the repositories' READMEs and the lab runbook |
| `docs_pages.py` | the `project-context/*.md` documents rendered as `../docs/*.html` |
| `index_page.py` | the home page (`../index.html`): contents of every page, then the cards |
| `../assets/diagram.css`, `../assets/diagram.js` | styles, icon set, packet animation, tooltips, walk-through — inlined into every page at build time, so each page is a single self-contained file |

Conventions: every element can carry `props` (shown on hover and in the details panel); flows are SVG paths
with a kind (`data`, `dns`, `log`, `mgmt`, `egress`, `peer`, `id`) and get animated packets; walk-through steps
list the element ids to highlight (`focus`) and the flows to animate (`flows`). Python 3 standard library only.

Layout check used after each change (paste into the browser console of a page): every visible text's bounding
box must not overlap another text or overflow the smallest box it starts in.
