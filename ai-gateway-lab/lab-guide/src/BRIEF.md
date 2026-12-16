# Brief for every page writer — AI gateway lab guide

## What this is
A standard guide anyone can follow, whatever state the lab is in. It describes a small Azure estate that rehearses the
**AI platform engineer** role of a hospital: a **private AI gateway** (Azure API Management) in front of Azure OpenAI models
in a Foundry account, plus **one agent landing zone** (the "staff assistant", a Python container on Azure Container Apps)
that reaches the gateway **privately** — app → gateway → model never crosses the internet. Everything is deployed by
**Azure DevOps** pipelines with Terraform. Two environments, **dev** and **prod**, built the same way: APIM Standard v2 with
an inbound private endpoint + outbound VNet integration, both on demand (lab-up / lab-down), nightly teardown. One
subscription (a free trial, $200 credit). Microsoft-hosted Azure DevOps agents (1 parallel job, 60 min per job,
1,800 min/month). The code lives in three repository folders next to this guide (release v1.0.0).

The guide is a set of self-contained HTML pages opened from `index.html`. The home page shows one **slab** per page, on
three shelves: Understand the design (01–11), Build & run (12–14), Reference (15–16). Pages 01–15 each open with a large
interactive diagram and a **walkthrough** of 5–12 steps (Previous / Next, "Step 3 of 9", keyboard ← → and Esc, ▶ Play,
Show all, `#step-N` in the URL): only the parts of the current step light up, and its explanation shows in the panel.
Tables, commands and details follow below the diagram. Page 16 is searchable reference tables.

The guide holds no progress or process: no phases, statuses, dates of completion, tick boxes or "done / to do". The setup
guide (12) is in chapters: 1 Before you start (steps 1.1–1.9), 2 Build (2.1–2.11), 3 Prove it, 4 Operate, 5 Extend.

## Where things are
- Generator (Python 3 standard library only): `ai-gateway-lab/lab-guide/src/` (call it GEN)
  - `lib.py` — drawing primitives class `D` (container, snet, node, row, flow, wire, text, lines, badge, pin, callout, raw),
    `page()` (hero diagram + walkthrough + content below, optionally `sections=` with a contents list) and `guide_page()`
    (tables only, page 16), `NAV`, `GROUPS`, `usable(cidr)`, `span(cidr)`. `page()` checks at build time that every
    walkthrough has 5–12 steps and that each step's focus / flow ids exist in the diagram.
  - `kit.py` — building blocks: `pg()`, `adr()`, `term()`, `test_link()`, `chips`, `cmd`, `todo/todos` (plain numbered
    instructions), `table`, `call`, `check` (the "Check" lines of a step), `path`, `talk`, `labprod`, `pill`, `figure`, `kv`,
    `steps_ol`, `slug`.
  - `data.py` — **every value**: names, CIDRs, DNS, NSG rules, policies, pipelines, costs, tests, ADRs, glossary, and the
    expected answers of the prerequisite checks (`EXPECTED`). Use these values; do not invent different names. If you need
    a value that is not there, define it in your module with a comment `# not in data.py yet:`.
  - `assets/diagram.js` — icons usable as `icon=`, animated flows, hover details and the shared walkthrough controls.
    `assets/diagram.css` — the visual language, the walkthrough box and the home page slabs.
  - `index_page.py` — the home page (slabs, filter). `pages_a.py` … `pages_f.py` — one function `pNN()` per page.
  - `build.py` — `python3 -I -B build.py` builds every page and the home page into `lab-guide/`;
    `python3 -I -B build.py p05 p07` builds only those pages.
  - `checks/links.py` (every link and anchor, `#step-N` included) and `checks/guide.py` (walkthroughs, focus ids,
    duplicate ids, phase-free wording, no caches): `python3 -I -B checks/guide.py .. .`

## Rules
1. Each page is a function `pNN()` returning the HTML from `lib.page(...)` (01–15) or `lib.guide_page(...)` (16). The file
   name passed must be the exact one from `lib.NAV`.
2. **Link everything.** Use `pg("05")`, `adr(7)` (numbers from `data.ADRS`), `term("private endpoint")` (only terms that
   exist in `data.GLOSSARY`), `test_link("T5")` (ids from `data.TESTS`) wherever a page, decision, term or test is
   mentioned. A link may open a step of another page's walkthrough: `05-ai-gateway.html#step-4`.
3. **Diagram pages** (`page()`): a large SVG (typically 1500–1800 wide) built with `D`; meaningful `props` on every element
   (shown on hover); 5–12 walkthrough `steps` (`{"title", "text", "focus": [ids], "flows": [flow ids]}`, optionally
   `"link": "#anchor"` and `"linkText"` to open the matching section below) — use numbered `callout()`s for hops where it
   helps; `learn=` (3–5 bullet strings); `notes=` HTML (short explanation + a `talk()` box with 2–4 "In the hospital"
   points + links); `below=` / `sections=` with the long-form content, so every value on the diagram is also readable as
   text. Legend: pass the `boxes` and `flows` kinds you used. No id may be used twice on a page.
4. **Commands** come from the code in the three repositories, in `cmd()` blocks: shell comments are greyed and never copied
   (zsh would pass a pasted `#` to the command). Steps are numbered instructions (`todo()`) with "Check" lines (`check()`).
5. **Layout quality matters.** No text may overlap other text or overflow its box. Estimate text width at ≈ 6.6 px per
   character for `t-label`/`t-title`/`t-val` (12 px) and ≈ 5.8 px for `t-small`; size boxes with margin. Keep ≥ 10 px
   padding inside containers. Prefer fewer, well-spaced elements over crowding.
6. **Accuracy.** Only state what is consistent with data.py and the code. Where only a deployment can tell, say so ("not
   yet confirmed on a deployment" or "confirm on your first build"). No invented resource IDs, prices or features. Plain,
   short sentences; British spelling (organisation, authorisation); no emojis (the symbols ✓ → ← ⌂ ▶ are fine).
7. **Phase-free and process-free.** No phases, statuses, completion dates, tick boxes, "done", "to do", reviews or
   approvals of the guide itself, and no named author or assistant. `checks/guide.py` enforces the word list.
8. **Self-check:** build your pages, then run both checks and the zsh check of every shell block. Do not open a browser.
