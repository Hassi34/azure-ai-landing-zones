"""The home page (lab-guide/index.html): one large clickable slab per page, on three shelves (understand the design,
build & run, reference). Each slab shows the page number, title, one sentence, a small drawing in the diagrams' visual
language and the length of its walkthrough, read from the built page itself. A filter narrows the slabs as you type."""
import html
import json
import os
import re

import data
from lib import ASSETS, BRAND, GROUPS, NAV, navbar
from kit import pg

E = html.escape

SHELF = {
    "understand": "How the lab is put together, one part at a time. Open a slab: its system is drawn on one interactive "
                  "diagram with a walkthrough that lights up one part per step.",
    "build": "Build it from an empty subscription, prove every promise with a test, then run it day to day.",
    "reference": "Every decision with its reasons, and every name, value and term in searchable tables.",
}
DESC = {
    "01": "The lab in one picture: what is in scope, what is left out, and the one rule that the AI request stays private, with its one named exception.",
    "02": "Five personas, three repositories in two Azure DevOps projects, and who changes what.",
    "03": "The whole lab on one canvas, dev and prod, with one request followed hop by hop.",
    "04": "Address plan, subnets, peering, NSGs and private DNS, including the azure-api.net DNS trap.",
    "05": "Inside API Management: two entrances, the gateway key and token every request needs, the policy pipeline it passes, personal data masked and restored, its refusals and the keyless path to the models.",
    "06": "Entra apps, managed identities and workload identity federation: how everything signs in without a secret, and who may write and read each agent's gateway key.",
    "07": "One landing zone per agent workload: the template, internal Container Apps, registry, an identity per agent, the Key Vault for their gateway keys, tracing by default, the staff assistant and optional Foundry agents.",
    "08": "How a workload team asks for gateway access by pull request: a landing-zone file once, then one file per agent (container or Foundry), the gateway key each one gets, and what each merge changes.",
    "09": "Pipelines, approvals, saved plans and promotion, and the daily lab-up / lab-down across two projects.",
    "10": "Where token metrics, traces, logs and costs land, prompts kept only masked, showback per app and model, the optional per-call ledger, the budget and the credit calculator.",
    "11": "One request through six layers: network, who calls (gateway key and token of the same caller), limits, personal data masked and restored, content safety, the keyless model call; then policy guardrails.",
    "12": "The build order as a map, then every step with its commands: bootstrap, push, platform, gateway, agent, prod.",
    "13": "The tests T1–T14 drawn on the architecture: the path each one exercises and the answer it expects.",
    "14": "The daily up and down cycle, the teardown order, rebuilding, the credit watch and troubleshooting.",
    "15": "A decision map: each architecture area with its ADRs, then every decision with context and consequences.",
    "16": "Every name, address and value per environment, quota, glossary, reference repositories and Microsoft docs.",
}
# Words a search should find even when the slab text does not show them.
TAGS = {
    "01": "start here scope rule private", "02": "personas RACI repos projects", "03": "overview request hop",
    "04": "CIDR DNS NSG ASG peering privatelink", "05": "APIM policies 401 403 429 content safety Foundry entrance private_access_only subscription key api-key product binding subscription_mismatch",
    "06": "Entra OIDC RBAC federation managed identity token custom role Key Vault Secrets User", "07": "Container Apps template registry ACR Foundry project prompt agents workload agents map Key Vault gateway key",
    "08": "onboarding PR pull request allow-list peering landing-zone attachment PHI boundary data_protection data classification product subscription key_generation rotation", "09": "Azure DevOps Terraform CI CD approval",
    "10": "metrics cost budget showback workbook KQL traces telemetry ledger chargeback Event Hub usage", "11": "policy threats guardrails NSG keyless PII PHI privacy mask anonymisation gateway key binding",
    "12": "build commands bootstrap PAT step rotate gateway key", "13": "tests T1 T2 T3 T4 T5 T6 T7 T8 T9 T10 T11 T12 T13 T14", "14": "runbook lab-up lab-down teardown",
    "15": "ADR decisions ADR-050 Foundry ADR-051 usage ledger ADR-053 subscription keys ADR-054 release branch", "16": "glossary values names quota docs",
}
# Slab drawings: (boundary kind, icons left to right, flow kind between neighbours). Drawn with the diagrams' own
# vocabulary (icons from the sprite, boundaries and flow colours from diagram.css); packets run along the flows.
ART = {
    "01": ("zone", ["containerapps", "apim", "foundry"], ["data", "data"]),
    "02": ("plain", ["user", "repo", "devops"], ["mgmt", "mgmt"]),
    "03": ("vnet", ["containerapps", "apim", "foundry", "appinsights"], ["peer", "data", "log"]),
    "04": ("vnet", ["snet", "dnszone", "pep", "nsg"], ["dns", "dns", "data"]),
    "05": ("zone", ["user", "policy", "safety", "model"], ["data", "data", "data"]),
    "06": ("plain", ["pipeline", "entra", "uami", "lock"], ["id", "id", "id"]),
    "07": ("vnet", ["acr", "containerapps", "uami"], ["mgmt", "id"]),
    "08": ("plain", ["yaml", "approval", "apim"], ["mgmt", "mgmt"]),
    "09": ("plain", ["repo", "pipeline", "approval", "state"], ["mgmt", "mgmt", "mgmt"]),
    "10": ("plain", ["apim", "appinsights", "loganalytics", "budget"], ["log", "log", "log"]),
    "11": ("zone", ["nsg", "entra", "language", "safety", "policy"], ["data", "data", "data", "data"]),
    "12": ("plain", ["state", "repo", "apim", "containerapps", "test"], ["mgmt", "mgmt", "mgmt", "mgmt"]),
    "13": ("vnet", ["test", "apim", "foundry"], ["data", "data"]),
    "14": ("plain", ["clock", "pipeline", "apim", "cost"], ["mgmt", "mgmt", "log"]),
    "15": ("plain", ["doc", "branch", "doc"], ["mgmt", "mgmt"]),
    "16": ("plain", ["search", "doc", "tag"], ["mgmt", "mgmt"]),
}

SCEN_RE = re.compile(r'<script type="application/json" id="scenario">(.*?)</script>', re.S)
SEC_RE = re.compile(r'<section id="[^"]+"><h2>(?:<span class=n>[^<]*</span>)?(.*?)</h2>', re.S)


def _built(out_dir, fname):
    p = os.path.join(out_dir, fname)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def _art(num):
    kind, icons, flows = ART[num]
    w, h, s = 240, 76, 30
    gap = (w - 32 - s * len(icons)) / (len(icons) - 1)
    xs = [16 + i * (s + gap) for i in range(len(icons))]
    y = (h - s) / 2 + 3
    out = [f'<svg class="dg slab-art" viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true" focusable="false" '
           f'xmlns="http://www.w3.org/2000/svg"><rect class="c-{kind}" x="5" y="6" width="{w - 10}" height="{h - 12}" rx="6"/>'
           '<g class="flows">']
    for i, f in enumerate(flows):
        x1, x2 = xs[i] + s + 3, xs[i + 1] - 3
        out.append(f'<path class="flow {f}" d="M{x1:.1f},{y + s / 2:.1f} L{x2:.1f},{y + s / 2:.1f}" data-speed="22"/>')
    out.append("</g>")
    for x, icon in zip(xs, icons):
        out.append(f'<rect class="tile" x="{x - 3:.1f}" y="{y - 3:.1f}" width="{s + 6}" height="{s + 6}" rx="5" '
                   f'style="fill:var(--canvas);stroke:var(--line)"/><use href="#i-{icon}" x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}"/>')
    out.append("</svg>")
    return "".join(out)


def _slab(out_dir, fname, name, kind):
    num = fname[:2]
    src = _built(out_dir, fname)
    m = SCEN_RE.search(src)
    steps = json.loads(m.group(1)) if m else []
    words = [s.get("title", "") for s in steps] + [re.sub("<[^>]+>", "", html.unescape(t)) for t in SEC_RE.findall(src)]
    text = " ".join([num, name, DESC[num], TAGS.get(num, "")] + words).lower()
    badge = (f'<span class="slab-badge">{len(steps)}-step walkthrough</span>' if steps
             else '<span class="slab-badge ref">searchable tables</span>')
    go = "Open the interactive system →" if steps else "Open the tables →"
    return (f'<a class="slab" href="{fname}" data-text="{E(text)}">'
            f'<div class="slab-top"><span class="slab-n">{num}</span>{badge}</div>{_art(num)}'
            f'<h3>{E(name)}</h3><p>{E(DESC[num])}</p><span class="go">{go}</span></a>')


def render(out_dir):
    names = {f[:2]: (f, n, k) for f, n, k in NAV}
    shelves = []
    for anchor, title, nums in GROUPS:
        slabs = "".join(_slab(out_dir, *names[n]) for n in nums)
        shelves.append(f'<section class="shelf" id="{anchor}"><h2>{E(title)} · {nums[0]}–{nums[-1]}</h2>'
                       f'<p>{E(SHELF[anchor])}</p><div class="slabs">{slabs}</div></section>')
    script = r"""
(function () {
  var q = document.getElementById("q"), count = document.getElementById("q-count");
  var slabs = Array.prototype.slice.call(document.querySelectorAll("a.slab"));
  var shelves = Array.prototype.slice.call(document.querySelectorAll(".shelf"));
  function filter() {
    var t = (q.value || "").trim().toLowerCase(), shown = 0;
    slabs.forEach(function (a) { var hit = !t || a.dataset.text.indexOf(t) >= 0; a.classList.toggle("hidden", !hit); if (hit) shown++; });
    shelves.forEach(function (s) { s.classList.toggle("hidden", !s.querySelector("a.slab:not(.hidden)")); });
    count.textContent = t ? (shown ? shown + " of " + slabs.length + " pages match" : "No page matches “" + q.value.trim() + "”") : "";
  }
  q.addEventListener("input", filter);
  q.addEventListener("keydown", function (e) { if (e.key === "Escape") { q.value = ""; filter(); } });
  document.addEventListener("keydown", function (e) { if (e.key === "/" && document.activeElement !== q) { e.preventDefault(); q.focus(); } });
})();
"""
    jumps = [(f"#{a}", t) for a, t, _ in GROUPS]
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{BRAND} — guide home</title><style>{ASSETS["css"]}</style><script>{ASSETS["js"]}</script></head>
<body>
{navbar("index.html", jumps=jumps, home_current=True)}
<header class="top" id="top"><div><div class="crumb">{BRAND} · guide home</div>
<h1>{BRAND}</h1>
<p class="sub">A private AI gateway (Azure API Management) in front of Azure OpenAI models, with an agent landing zone attached
privately, delivered only through Azure DevOps: the AI platform engineer's estate of a hospital, built small enough for one
trial subscription.</p></div>
<div class="spacer"></div><div class="toolbar"><button id="btn-theme" type="button" title="Light or dark">◐ Theme</button></div></header>
<div class="hero">
  <div class="rule"><b>The one rule:</b> {E(data.LAB["rule"])} {E(data.LAB["data"])}</div>
  <p class="how"><b>How to use this guide.</b> Every part of the design is a slab below. Open one and its system appears as a
  diagram you can explore: hover anything for its values, press <b>Next ▶</b> (or <b>→</b>) to walk through it, and only the
  parts of that step light up; <b>Esc</b> shows everything again. New here? Start with {pg("01", "01 · Why &amp; scope")}.
  Ready to build? Open {pg("12", "12 · Setup guide")}.</p>
</div>
<div class="search"><input id="q" type="search" placeholder="Filter the slabs — try “DNS”, “approval”, “429” (press /)" aria-label="Filter the pages">
<span class="hint" id="q-count" aria-live="polite"></span></div>
{"".join(shelves)}
<footer class="src" style="padding-top:22px">Sources: data.py and the three repositories aiplz-platform, aiplz-gateway-config and
agent-staff-assistant, release {E(data.RELEASE)}. Every page is a single self-contained HTML file and works offline.</footer>
<script>{script}</script>
</body></html>
"""
