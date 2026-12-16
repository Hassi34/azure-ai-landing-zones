"""The gallery page (diagrams/index.html)."""
import html

import docs_pages
import guide_network
import guide_setup
from lib import ASSETS, navbar

CARDS = [
    ("01", "01-platform-overview.html", "Platform overview", "The whole estate CAF-style: tenant, management groups, every subscription with its resources, hub-and-spoke peering, egress, deployment and log flows.", ["CAF", "ALZ lite", "budgets"]),
    ("02", "02-management-groups-policy.html", "Management groups, policy and RBAC", "Archetypes per management group, Zava's policy additions, custom roles, enforcement rollout and exemptions.", ["policy", "RBAC", "canary"]),
    ("03", "03-hub-spoke-network.html", "Hub and spoke network", "Every VNet and subnet with CIDRs and usable IPs: hub, DevOps, gateway, agent and portal spokes. Animated egress, DNS and spoke-to-spoke paths.", ["VNets", "subnets", "firewall", "DNS"]),
    ("04", "04-ip-address-plan.html", "IP address plan", "From the 10.100.0.0/14 supernet to every /22 and subnet, the AVNM IPAM pools, and the schema used to present network values.", ["IPAM", "CIDR schema"]),
    ("05", "05-naming-and-tagging.html", "Naming and tagging", "The CAF naming schema decoded, with real names for every resource type, and the mandatory healthcare tag set.", ["naming", "tags"]),
    ("06", "06-ai-gateway.html", "AI gateway", "APIM in front of Azure OpenAI: JWT + key, token limits, PII anonymisation, content safety, usage pipeline, traces — animated request.", ["APIM", "Foundry", "PII"]),
    ("07", "07-agent-landing-zone.html", "Agent landing zone", "Foundry Agent Service standard setup in a vended spoke: AI Search, Cosmos DB, Storage, ACR, App Config, private endpoints, gateway connection.", ["Foundry", "AI Search"]),
    ("08", "08-end-to-end-request.html", "End-to-end request", "Staff member → portal → gateway → agent → knowledge → model → answer, step by step with tokens, roles and limits.", ["walk-through", "OBO"]),
    ("09", "09-identity-and-access.html", "Identity and access", "Persona groups, app registrations, pipeline identities with OIDC federation, RBAC scopes and Graph permissions.", ["Entra", "OIDC", "RBAC"]),
    ("10", "10-delivery-pipelines.html", "Delivery pipelines", "Five repos, the pipelines, Managed DevOps Pool, state accounts and approvals — from git push to Azure.", ["Azure DevOps", "Terraform"]),
    ("11", "11-observability-security.html", "Observability and security", "Central workspace vs AI trace workspace, AMPLS, diagnostics by policy, alerts, Defender, budgets.", ["logs", "AMPLS", "HIPAA"]),
    ("12", "12-lab-lifecycle-cost.html", "Lab lifecycle and cost", "Build order, what is torn down and what stays, and what each part costs per day.", ["cost", "runbook"]),
    ("13", "13-network-guide.html", "Network guide — end to end", "A readable guide from what an IP address and a /22 are, to VNets, peering, routing, firewall rules, DNS and private endpoints — with animated figures and an address calculator.", ["start here for networking", "CIDR", "routing", "DNS"]),
    ("14", "14-setup-guide.html", "Setup guide — first build, step by step", "Where to start and what to run: portal and Azure DevOps prerequisites, bootstrap from your terminal, then every layer through its pipeline — commands with copy buttons, checks, values to fill in, teardown. Tick boxes save your progress.", ["start here to build", "commands", "checklist", "teardown"]),
]



def contents():
    """Every page in the folder, linked: diagrams, each network-guide section, and the project documents."""
    li = lambda href, text: f'<li><a href="{href}">{html.escape(text)}</a></li>'
    diag = "".join(li(f, f"{n} · {t}") for n, f, t, *_ in CARDS if n not in ("13", "14"))
    guide = "".join(li(f"13-network-guide.html#{a}", f"{i + 1}. {t}") for i, (a, t, _) in enumerate(guide_network.sections()))
    docs = "".join(li(h, t) for h, t in docs_pages.listing())
    setup = "".join(li(f"14-setup-guide.html#{a}", f"{lbl + '. ' if lbl else ''}{t}")
                    for lbl, (a, t, _) in zip(guide_setup.labels(), guide_setup.sections()))
    return (f'<section class="contents" aria-label="Contents">'
            f'<div id="c-diagrams"><h2>Diagrams</h2><ol>{diag}</ol></div>'
            f'<div id="c-guide"><h2><a href="13-network-guide.html">13 · Network guide</a></h2><ol>{guide}</ol></div>'
            f'<div id="c-setup"><h2><a href="14-setup-guide.html">14 · Setup guide</a></h2><ol>{setup}</ol></div>'
            f'<div id="c-docs"><h2>Project documents</h2><ol>{docs}</ol></div></section>')


def render():
    cards = "".join(
        f'<a class="card{" feature" if n in ("13", "14") else ""}" href="{f}"><div class="n">{n}</div><h3>{html.escape(t)}</h3><p>{html.escape(p)}</p>'
        f'<div class="tags">{"".join(f"<span>{html.escape(x)}</span>" for x in tags)}</div></a>'
        for n, f, t, p, tags in CARDS)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zava diagrams and documents</title><style>{ASSETS["css"]}</style><script>{ASSETS["js"]}</script></head>
<body>
{navbar("index.html", jumps=[("#c-diagrams", "Diagrams"), ("#c-guide", "Network guide"), ("#c-setup", "Setup guide"), ("#c-docs", "Documents"), ("#cards", "Cards")], home_current=True)}
<header class="top"><div><div class="crumb">Zava · project context</div><h1>Zava — diagrams and documents</h1>
<p class="sub">Azure architecture-style diagrams of the lab with the real names, address ranges, SKUs and costs from the code (2026-11-16). Flows are animated; hover any element for its values, click to pin them.</p></div>
<div class="spacer"></div><div class="toolbar"><button id="btn-theme" type="button">◐ Theme</button></div></header>
<div class="intro">Status: every layer — platform, AI gateway, agent landing zone, agent portal and the staff knowledge assistant — is written and tested offline (mocked providers, unit tests); nothing is deployed. Spoke address ranges are illustrative first-fit allocations from the AVNM pools. Icons are simplified stand-ins for the Azure icon set.<br><b>New to the network?</b> Start with the <a href="13-network-guide.html">network guide</a>, then open 03 and 04.<br><b>Ready to build?</b> Follow the <a href="14-setup-guide.html">setup guide</a>, step by step.</div>
{contents()}
<h2 class="sect" id="cards">All pages as cards</h2>
<div class="grid">{cards}</div>
<footer class="src">Source: project-context/diagrams/src (python3 build.py regenerates every page from data.py, and the document pages from the Markdown files in project-context/).</footer>
</body></html>
"""
