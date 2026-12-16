"""Pages 01, 10 and 11 of the AI gateway lab guide: why & scope, observability & FinOps, security & guardrails.
(Pages 13 and 14 are in pages_f.py.)

Each page opens with an interactive diagram and its walkthrough (lib.page); the long-form sections follow below it.
Every value comes from data.py and matches the code of the three repositories (release v1.0.0). Smaller figures inside
the sections are lib.D diagrams embedded with kit.figure (hover for values; flows animate).
"""
import html
import json
import re

from kit import pg, adr, term, test_link, cmd, table, call, check, talk, labprod, pill, figure, kv, steps_ol
from lib import D, page, NAV
from data import (LAB, TENANT, SUB, ADO, APP, NET, NSG, ASGS, RES, SHARED, QUOTA, PIPELINE_IDS, RUNTIME_IDS, POLICY,
                  ONBOARDING_YAML, PIPELINES, ADO_ENVS, COST, CREDIT_PLAN, TESTS, COMPROMISES, SFX, REPOS,
                  PERSONAS, ADRS, RELEASE, ERRORS, PII, PII_EXAMPLE)

E = html.escape
DEV, PROD = RES["dev"], RES["prod"]
TEST = {t[0]: t for t in TESTS}


def c(s):
    """Inline code, escaped (data values contain <env> placeholders)."""
    return f"<code>{E(str(s))}</code>"


def _env(s):
    """A dev name with <env> in place of dev: ca-agent-sta-asst-dev → ca-agent-sta-asst-<env>."""
    return re.sub(r"-dev(?=-|$)", "-<env>", s)


def _nums(s):
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", s)]


# ------------------------------------------------------------------------------------------------ derived values
_COST = {r[0]: r for r in COST}
PIPE = {p[0]: p for p in PIPELINES}
# The tests every build must pass; T13 needs the optional usage pipeline (ADR-051), off in the lab. T14 (no key, no
# entry, ADR-053) runs in every smoke job, so it is a core test.
CORE_TESTS = [t for t in TESTS if t[0] != "T13"]

RATES = {
    "apimDevHour": _nums(_COST["APIM Standard v2 (dev)"][1])[0],
    "apimProdHour": _nums(_COST["APIM Standard v2 (prod)"][1])[0],
    "peDay": _nums(_COST["Private endpoints"][1])[0],
    "acrDay": _nums(_COST["Container Registry Basic"][1])[0],
    # per environment: the gateway's private endpoint goes with the gateway; the Foundry one stays (data.COST notes)
    "gwPeDev": sum(1 for p in DEV["pe"] if p.startswith("pe-apim")),
    "gwPeProd": sum(1 for p in PROD["pe"] if p.startswith("pe-apim")),
    "foundryPe": sum(1 for e in (DEV, PROD) for p in e["pe"] if p.startswith("pe-aif")),
    # the landing zone's Key Vault private endpoint, one per environment, always on like the Foundry one (ADR-053)
    "kvPe": sum(1 for e in (DEV, PROD) if e.get("key_vault_pe")),
    "credit": float(re.search(r"\$(\d+) credit", SUB["offer"]).group(1)),
    "windowDays": int(re.search(r"(\d+) days", SUB["offer"]).group(1)),
    "budget": float(re.search(r"\$(\d+)", SHARED["budget"]).group(1)),
    "alerts": [int(x) for x in re.search(r"alerts at ([\d /]+)%", SHARED["budget"]).group(1).split("/")],
}
# Both gateways are billed per hour while up: APIM Standard v2 + its private endpoint (per day / 24).
RATES["devHour"] = round(RATES["apimDevHour"] + RATES["gwPeDev"] * RATES["peDay"] / 24, 4)
RATES["prodHour"] = round(RATES["apimProdHour"] + RATES["gwPeProd"] * RATES["peDay"] / 24, 4)
# Always on, whether the gateways are up or not: the Foundry and Key Vault private endpoints (one each per env) and the
# registry (data.COST "Private endpoints"; the Key Vault itself costs cents for its operations).
RATES["alwaysDay"] = round((RATES["foundryPe"] + RATES["kvPe"]) * RATES["peDay"] + RATES["acrDay"], 4)
PLAN_TOTAL = _nums(CREDIT_PLAN[-1][1])[0]


def _plan(prefix):
    """The credit-plan row whose label starts with prefix."""
    return next(r for r in CREDIT_PLAN if r[0].startswith(prefix))


# Calculator defaults, read from the credit plan: sessions × hours per env, the always-on days, the extras.
CALC_DEFAULTS = {
    "dev": int(_nums(_plan("Dev gateway")[0])[0] * _nums(_plan("Dev gateway")[0])[1]),
    "prod": int(_nums(_plan("Prod gateway")[0])[0] * _nums(_plan("Prod gateway")[0])[1]),
    "days": int(_nums(_plan("Always-on")[0])[0]),
    "extra": _nums(_plan("Tokens")[1])[0],
}
CALC_DEFAULT_TOTAL = (CALC_DEFAULTS["dev"] * RATES["devHour"] + CALC_DEFAULTS["prod"] * RATES["prodHour"]
                      + CALC_DEFAULTS["days"] * RATES["alwaysDay"] + CALC_DEFAULTS["extra"])
TPM_LIMIT = int(re.search(r"tokens_per_minute:\s*(\d+)", ONBOARDING_YAML).group(1))
MONTH_LIMIT = int(re.search(r"tokens_per_month:\s*(\d+)", ONBOARDING_YAML).group(1))
APP_RG = {e: NET[e]["app"]["rg"] for e in ("dev", "prod")}


# not in data.py yet: the governance stack's policy assignments (aiplz-platform/modules/governance, ADR-036).
# (assignment, display name, built-in definition ID, definition display name, effect, test)
GOV_POLICIES = [
    ("aiplz-deny-ai-public-access", "AI Services must not allow public network access (ADR-036)",
     "037eea7a-bd0a-46c5-9a66-03aea78705d3", "Azure AI Services resources should restrict network access", "Deny", "T10"),
    ("aiplz-deny-ai-key-access", "AI Services must disable key access (ADR-036)",
     "71ef260a-8f18-47b7-abcb-62d0673d94dc", "Azure AI Services resources should have key access disabled", "Deny", ""),
    ("aiplz-allowed-locations", "Allowed locations: eastus2 (ADR-036)",
     "e56962a6-4747-49cd-b67b-bf8b01975c4c", "Allowed locations (listOfAllowedLocations = eastus2)", "Deny", ""),
    ("aiplz-audit-apim-private-link", "Audit: API Management should use private link (ADR-036)",
     "37ccbf90-57ed-4a86-b246-cece8ed746fe", "[Preview] API Management services should use private link", "Audit", "T9"),
    # Models only through the gateway (ADR-036, ADR-050): notScopes = the platform's AI services resource groups.
    ("aiplz-deny-model-deployments", "Model deployments only in the platform's AI services resource groups (ADR-036)",
     "6c112d4e-5bc7-47ae-a041-ea2d9dccd749", "Not allowed resource types: Microsoft.CognitiveServices/accounts/deployments; "
     "not in rg-aiplz-ai-dev-eus2 and rg-aiplz-ai-prod-eus2", "Deny", "T10"),
    ("aiplz-deny-ai-accounts-outside-platform", "Outside the platform only Foundry resources (kind AIServices) may exist (ADR-036)",
     "custom: aiplz-deny-ai-accounts-other-than-foundry", "Cognitive Services accounts whose kind is not AIServices; the same "
     "exceptions (no built-in restricts account kinds)", "Deny", ""),
    ("aiplz-deny-ml-workspaces", "No Azure Machine Learning workspaces: new Microsoft Foundry only (ADR-036)",
     "6c112d4e-5bc7-47ae-a041-ea2d9dccd749", "Not allowed resource types: Microsoft.MachineLearningServices/workspaces "
     "(classic Foundry hubs and hub-based projects)", "Deny", ""),
]
GOV_POLICIES_NAMES = [g[0] for g in GOV_POLICIES]
# not in data.py yet: the custom plan role (aiplz-platform/bootstrap/rbac-plan-role.tf, ADR-030).
PLAN_READER = ("aiplz Terraform Plan Reader", [
    "*/read", "Microsoft.ApiManagement/service/*/listSecrets/action", "Microsoft.ApiManagement/service/namedValues/listValue/action",
    "Microsoft.OperationalInsights/workspaces/sharedKeys/action", "Microsoft.App/containerApps/listSecrets/action",
    "Microsoft.App/jobs/listSecrets/action", "Microsoft.CognitiveServices/accounts/listKeys/action"])
# not in data.py yet: what each apply identity's conditioned RBAC Administrator may assign (bootstrap/rbac.tf, ADR-026, ADR-030).
# (identity, scope, roles)
DELEGATION = [
    ("id-aiplz-platform-apply-<env>", "the four platform resource groups (net, mon, ai, gw)",
     ["API Management Service Contributor", "Cognitive Services OpenAI User", "Cognitive Services User",
      "Monitoring Metrics Publisher", "Network Contributor", "Private DNS Zone Contributor"]),
    ("id-agent-sta-apply-<env>", "rg-agent-sta-<env>-eus2 and the shared registry",
     ["AcrPull", "Network Contributor", "Cosmos DB Operator", "Storage Blob Data Contributor", "Search Index Data Contributor",
      "Search Service Contributor (the last four for the Foundry standard setup, ADR-050; no Cognitive Services role)"]),
    ("id-agent-sta-apply-<env>", "rg-aiplz-mon-<env>-eus2", ["Monitoring Metrics Publisher"]),
]


def _money(v):
    return f"${v:,.2f}"


# ================================================================================================ page 01
# Out of scope: (id, icon, label, what the lab does instead, props). The larger Zava estate designs these.
OUT_OF_SCOPE = [
    ("o-mg", "mg", "Management groups, policy tree", "assumed: the enterprise platform",
     [("In production", "management groups and a policy hierarchy around every landing zone"), ("In the lab", "one subscription (ADR-003)")]),
    ("o-vend", "sub", "Subscription vending", "one trial subscription instead",
     [("In production", "one subscription per landing zone, created on request"), ("In the lab", "resource groups stand in for landing zones (ADR-003)")]),
    ("o-fw", "firewall", "Enterprise hub with a firewall", "NSG deny-Internet instead",
     [("In production", "Azure Firewall (or an NVA) with FQDN rules in an enterprise hub"), ("In the lab", "NSGs end in a deny; no firewall (lab compromise, ADR-013)")]),
    ("o-dns", "dns", "DNS private resolver", "private zones linked to VNets",
     [("In production", "a resolver in the enterprise hub answers for on-premises and Azure"), ("In the lab", "private DNS zones linked to the hub and landing zone VNets (ADR-014)")]),
    ("o-usage", "eventhub", "Usage pipeline (Event Hub)", "token metrics in App Insights",
     [("In production", "the larger estate's usage pipeline"), ("In the lab", "llm-emit-token-metric and a showback workbook (ADR-017)")]),
    ("o-portal", "app", "Agent portal", "one agent, inside its own VNet",
     [("In production", "a portal where staff pick an agent"), ("In the lab", "the staff assistant, called from inside its VNet by the smoke-test job")]),
    ("o-fas", "agent", "Foundry hosted agents", "prompt agents only (optional)",
     [("Out of scope", "Foundry hosted agents (containers run by Agent Service) and the standard setup with private networking"),
      ("In the lab", "our own Python container on Container Apps calls the gateway privately (ADR-007); a landing zone may add "
                     "Foundry prompt agents through the gateway's Foundry entrance, with the project's token and its own "
                     "gateway key (ADR-050, ADR-053)")]),
    ("o-search", "search", "AI Search over documents", "12 snippets ranked in code",
     [("In production", "retrieval over the hospital's documents (the larger estate's knowledge assistant)"), ("In the lab", "12 synthetic policy snippets, embedded at start-up and ranked in code (ADR-046)")]),
    ("o-pool", "pool", "Build agents inside the network", "Microsoft-hosted agents",
     [("In production", "a Managed DevOps Pool in the VNet; state and registry behind private endpoints"), ("In the lab", "Microsoft-hosted agents deploy through the public management plane (ADR-010)")]),
    ("o-phi", "lock", "Real patient data", "never: synthetic data only",
     [("Rule", LAB["data"]), ("Why", "the lab practises HIPAA-style controls without holding any PHI (page 11)")]),
]


def _hero01():
    """The lab in context: in scope in the middle (delivery, the subscription with the AI hub and the agent landing
    zone), out of scope on the left, the one rule on top, Microsoft public endpoints at the bottom, the tests on the right."""
    d = D(1800, 890)
    d.text(20, 28, "The lab in context · out of scope on the left · what you build in the middle · Microsoft public endpoints below", "t-cap")
    d.container("h-rule", 710, 40, 760, 56, "note", "The one rule: app → gateway → model is private, end to end", icon="lock",
                val="exception: Foundry prompt agents, token + gateway key · synthetic data only",
                props=[("Rule", LAB["rule"]), ("Data", LAB["data"]), ("Covers", "the prompt, the answer and the call that carries them"),
                       ("Exception", "Foundry prompt agents call the gateway's Foundry entrance from Microsoft's managed agent "
                                     "inference plane: guarded by the project's token and its own gateway key instead of the "
                                     "network, the same policies, the gateway → model hop stays private (ADR-050, ADR-053)"),
                       ("Proven by", "T1 (private path works), T2 and T9 (no public way into /openai), T8 (no short cut to the "
                                     "models), T12 (the Foundry entrance), T14 (no key, no entry)")])

    # ---------------------------------------------------------------- out of scope
    d.container("h-oos", 20, 110, 330, 760, "plain", "Out of scope", icon="internet", val="designed by the larger estate, or production",
                props=[("Scope", "the AI platform part only: the enterprise platform landing zone around it is assumed (ADR-001)"),
                       ("Reference", "the larger Zava estate (LandingZones/zava-lz) designs these"),
                       ("Where each one goes", "the lab vs production tables on pages 10 and 11")])
    for i, (oid, icon, label, val, props) in enumerate(OUT_OF_SCOPE):
        d.row(oid, 32, 160 + i * 54, icon, label, val=val, w=306, off=True, kind="Out of scope", props=props)
    d.lines(32, 726, ["Each one has a place in the production profile.",
                      "The lab keeps only what an AI platform engineer",
                      "owns and can build and tear down on a trial",
                      "credit: one gateway, one workload, dev + prod."], "t-small", gap=15)

    # ---------------------------------------------------------------- delivery
    projects = {p["name"]: p for p in ADO["projects"]}
    d.container("h-ado", 370, 110, 320, 540, "plain", "Azure DevOps", icon="devops", val=f"{ADO['org']} · {len(projects)} projects",
                props=[("Organisation", ADO["org"])]
                + [(f"Project {p['name']}", f"{p['team']}: {', '.join(p['repos'])} ({p['how']})") for p in ADO["projects"]]
                + [("Agents", ADO["agents"]), ("Free grant", ADO["grant"]), ("Decision", "ADR-047, ADR-052: one project per agent workload")])
    for pid, (y, h) in ((ADO["project"], (160, 170)), (ADO["agent_project"], (345, 128))):
        p = projects[pid]
        d.container(f"h-prj-{pid}", 382, y, 296, h, "zone", f"Project {pid}",
                    props=[("Team", p["team"]), ("Repositories", ", ".join(p["repos"])), ("Pipelines", str(p["pipelines"])),
                           ("Service connections", str(p["connections"])), ("Environments", str(p["environments"])),
                           ("Created by", p["how"]), ("People", p["people"])])
    rows_y = {"platform": 196, "gwcfg": 238, "agent": 381}
    for r in REPOS:
        d.row(f"h-repo-{r['key']}", 394, rows_y[r["key"]], "repo", r["name"], val=r["persona"], w=272, kind="Repository",
              props=[("Repository", r["name"]), ("Project", r["project"]), ("Persona", r["persona"]), ("Holds", " · ".join(r["holds"])),
                     ("Pipelines", ", ".join(r["pipelines"])), ("State", r["state"]), ("Changes", r["cadence"]), ("Blast radius", r["blast"])])
    d.row("h-updown", 394, 280, "pipeline", "lab-up · lab-down", val="on demand · nightly 02:00 UTC", w=272, kind="Pipelines",
          props=[("lab-up", PIPE["lab-up"][3]), ("lab-down", PIPE["lab-down"][3])])
    d.row("h-agentpipes", 394, 423, "pipeline", "-ci · -cd · -up · -down", val="the agent's 4 pipelines", w=272, kind="Pipelines",
          props=[(p[0], p[2]) for p in PIPELINES if p[1] == APP["repo"]])
    d.row("h-state", 394, 490, "state", "Terraform state", val=f"{SHARED['state_sa']} · Entra-only", w=272, kind="Storage account",
          props=[("Storage account", SHARED["state_sa"]), ("Resource group", SHARED["rg_state"]),
                 ("Containers", ", ".join(SHARED["state_containers"])), ("Key", SHARED["state_key"]), ("Decision", "ADR-011")])
    d.row("h-appr", 394, 532, "approval", "Prod approvals", val="the three -prod environments", w=272, kind="Environment checks",
          props=[(e, a) for e, a in ADO_ENVS if a != "none"])
    d.row("h-agents", 394, 574, "pool", "Microsoft-hosted agents", val="1 parallel job · 60 min/job", w=272, kind="Build agents",
          props=[("Agents", ADO["agents"]), ("Grant", ADO["grant"]), ("Fallback", ADO["self_hosted"]), ("Decision", "ADR-010")])

    # ---------------------------------------------------------------- the trial's limits
    a = RATES["alerts"]
    d.container("h-limits", 370, 670, 320, 200, "warn", "The limits that shape it", icon="budget",
                props=[("Credit", SUB["offer"]), ("Region", f"{SUB['region']} ({SUB['region_code']}); Azure Policy allows only it"),
                       ("Identity", f"{TENANT['licence']}: no PIM, no Conditional Access, no access packages"),
                       ("Azure DevOps", ADO["grant"]), ("Model quota", "; ".join(f"{m} {t} {q}" for m, t, q, _ in QUOTA[:3])),
                       ("Budget", SHARED["budget"])])
    d.lines(382, 716, [f"${RATES['credit']:.0f} credit for {RATES['windowDays']} days; spending limit on",
                       f"{SUB['region']} only (Azure Policy allows only it)",
                       "Entra ID Free: no PIM, no Conditional Access",
                       "Azure DevOps: 1 hosted job, 60 min, 1,800 min/month",
                       "gpt-5-mini 500K TPM; no Data Zone chat quota",
                       f"budget ${RATES['budget']:.0f}, alerts at {a[0]} / {a[1]} / {a[2]} %"], "t-small", gap=17)

    # ---------------------------------------------------------------- the subscription: what you build
    d.container("h-sub", 710, 110, 760, 540, "sub", f"Subscription {SUB['name']} (free trial)", icon="sub",
                val=f"{SUB['region']} · dev shown · prod is built the same way",
                props=[("Offer", SUB["offer"]), ("Region", SUB["region"]),
                       ("Environments", "dev and prod, the same code with different values; both on demand (ADR-004, ADR-025)"),
                       ("dev block", NET["dev"]["block"]), ("prod block", NET["prod"]["block"])])
    d.badge(1292, 122, "dev and prod: both on demand", "green")
    d.container("h-alz", 730, 170, 300, 300, "zone", "Agent landing zone", icon="containerapps", val="the staff assistant workload · RG + VNet",
                props=[("Built from", f"modules/agent-landing-zone of aiplz-platform, pinned to {RELEASE}"),
                       ("dev", f"{NET['dev']['app']['vnet']} · {NET['dev']['app']['cidr']} · {NET['dev']['app']['rg']}"),
                       ("prod", f"{NET['prod']['app']['vnet']} · {NET['prod']['app']['cidr']}"),
                       ("Workload", "one owner, one data scope; one landing zone for all its agents (ADR-052)"),
                       ("Repository", f"{APP['repo']} (project {ADO['agent_project']})"), ("Page", "07 · Agent landing zone")])
    d.node("h-app", 750, 215, "containerapps", "Staff assistant", val=DEV["app"], sub="internal Container Apps", w=260,
           props=[("Agent", f"staff-assistant (code asst): {DEV['app']}"), ("Does", APP["does"]), ("Runtime", APP["runtime"]), ("Calls", APP["calls"])])
    d.node("h-uami", 750, 305, "uami", "Managed identity", val="keyless", w=125,
           props=[("Name", DEV["app_identity"]), ("Rights", RUNTIME_IDS[1][1]),
                  ("Credentials", "none of its own: no client secret, no certificate (keyless towards Azure)"),
                  ("Reads", "its agent's gateway key from the landing zone's Key Vault, the one secret it may read (ADR-053)")])
    d.node("h-job", 885, 305, "test", "Smoke-test job", val="in the VNet", w=125,
           props=[("Job", DEV["test_job"]), ("Started by", "the pipeline, through Azure Resource Manager"),
                  ("Runs", "python -m smoke: the private tests T1, T3–T6, T8, T11 and T14 (page 13)")])
    d.row("h-alzlaw", 750, 378, "loganalytics", "Its own Log Analytics", val=DEV["app_law"], w=260, kind="Log Analytics workspace",
          props=[("Name", DEV["app_law"]), ("Holds", "console and system logs of every agent and its smoke-test job"), ("Decision", "ADR-031")])
    d.row("h-kv", 750, 420, "keyvault", "Key Vault, private", val=f"{DEV['key_vault']} · gateway key", w=260, kind="Key Vault",
          props=[("Name", f"{DEV['key_vault']} (prod: {PROD['key_vault']}), one per landing zone"),
                 ("Holds", "one secret per container agent, its gateway key: aiplz-gateway-key-staff-assistant"),
                 ("Network", f"public network access off; private endpoint {DEV['key_vault_pe']} in the landing zone's snet-pe"),
                 ("Readers", "each agent's own identity, on its own secret only (Key Vault Secrets User)"),
                 ("Written by", "the agent's onboarding state in aiplz-gateway-config, over the management plane; never in "
                                "Terraform state or a pipeline log"),
                 ("Decision", "ADR-053")])

    d.container("h-hub", 1110, 170, 340, 300, "zone", "AI hub · AI platform landing zone", icon="apim", val="gateway · models · network · monitoring",
                props=[("dev hub", f"{NET['dev']['hub']['vnet']} · {NET['dev']['hub']['cidr']}"),
                       ("prod hub", f"{NET['prod']['hub']['vnet']} · {NET['prod']['hub']['cidr']}"),
                       ("Repository", f"aiplz-platform (project {ADO['project']})"), ("Pages", "04 · Network & DNS, 05 · AI gateway")])
    d.node("h-apim", 1130, 215, "apim", "AI gateway (APIM Standard v2)", val=DEV["apim"], sub="private endpoint in · VNet integration out", w=300,
           props=[("dev", f"{DEV['apim_sku']} · {DEV['apim_mode']}"), ("prod", f"{PROD['apim_sku']} · {PROD['apim_mode']}"),
                  ("Callers", "each brings its Entra token and its own gateway key; the gateway checks both belong to the same "
                              "onboarded agent (ADR-053)"),
                  ("Policies", "key check, token check, caller allow-list and key binding, token limit, PII/PHI masking and "
                               "restore, content safety, token metrics"),
                  ("Cost", DEV["apim_cost"])])
    d.node("h-aif", 1170, 315, "foundry", "Foundry account", val=DEV["foundry"], sub="gpt-5-mini · text-embedding-3-small", w=260,
           props=[(m, f"{t} · {cap}K TPM in dev") for m, t, cap, _ in DEV["models"]]
           + [("Access", "private endpoint only; public network access off; key access off"), ("Decision", "ADR-009")])
    d.row("h-mon", 1130, 410, "appinsights", "App Insights + Log Analytics", val="metrics, logs, masked traces", w=300, kind="Monitoring",
          props=[("App Insights", DEV["appi"]), ("Log Analytics", DEV["law"]),
                 ("Prompts and completions", "only the gateway's masked copy (ADR-048, ADR-049)"),
                 ("Never logged", "raw prompt and completion bodies"), ("Page", "10")])

    # ---------------------------------------------------------------- the internet, and the tests
    d.node("h-inet", 1500, 110, "internet", "Internet", val="e.g. a hosted agent", sub="no way into /openai", w=270,
           props=[("Gateway", "public access only for the Foundry entrance (foundry_agents_enabled, T9, ADR-050)"),
                  ("Without a gateway key", "401 subscription_key_missing on both entrances, before any policy (T2, ADR-053)"),
                  ("/openai, even with a key", "403 private_access_only (T2)"),
                  ("/foundry/openai", "only an onboarded Foundry project's token with its own gateway key (T12)"),
                  ("Models", "Foundry public network access off (T8)")])
    d.container("h-tests", 1490, 210, 290, 450, "plain", "Success: the tests pass", icon="test", val="in dev and in prod",
                props=[("Where", "page 13 · Prove it"), ("Decision", "ADR-023: privacy is proven by tests, not by diagrams"),
                       ("Optional", "T12 once a landing zone's Foundry project is on (ADR-050); T13 where the usage pipeline is on (ADR-051)")])
    for i, (tid, name, how, exp, proves) in enumerate(CORE_TESTS):
        short = {"T2": "No public path to /openai", "T9": "Public access as switched", "T11": "PII masked and restored",
                 "T12": "Foundry agent via the gateway"}.get(tid, name)  # the row is 266 wide
        d.row(f"h-{tid.lower()}", 1502, 252 + i * 31, "test", f"{tid} · {short}", w=266, kind="Test",
              props=[("Test", f"{tid} — {name}"), ("How", how), ("Expected", exp), ("Proves", proves)])

    # ---------------------------------------------------------------- Microsoft public endpoints
    d.container("h-pub", 710, 670, 1070, 200, "plain", "Microsoft public endpoints, reached through service tags", icon="internet",
                val="lab compromises: none carries a raw prompt or answer",
                props=[("Why", "no firewall and no in-VNet build agents in the lab"), ("Decision", "ADR-013"),
                       ("Production", "each one has its alternative on page 11 (lab compromises)")])
    pubs = [
        ("h-entra", "entra", "Entra ID", "tokens", "AzureActiveDirectory tag",
         [("Used for", "the app's managed identity tokens for the gateway and for its Key Vault; APIM's token for Foundry"),
          ("Service tag", "AzureActiveDirectory")]),
        ("h-acr", "acr", "Container Registry", SHARED["acr"], "image pulls · Entra-only",
         [("Registry", SHARED["acr"]), ("SKU", SHARED["acr_sku"]), ("Production", "ACR Premium with a private endpoint")]),
        ("h-azmon", "monitor", "Azure Monitor", "telemetry ingestion", "AzureMonitor tag",
         [("Used for", "App Insights ingestion from the app and the gateway, the gateway's masked prompt and completion traces included"),
          ("Production", "Azure Monitor Private Link Scope (AMPLS)")]),
        ("h-arm", "rg", "Resource Manager", "deployments", "from hosted agents",
         [("Used for", "Terraform plan and apply; starting the smoke-test job; writing each agent's gateway key into its "
                       "landing zone's Key Vault over the management plane (ADR-053)"),
          ("Production", "Managed DevOps Pool inside the VNet, writing over the private data plane")]),
        ("h-tfstate", "storage", "Terraform state", SHARED["state_sa"], "public endpoint · Entra-only",
         [("Account", SHARED["state_sa"]), ("Shared keys", "off"), ("Decision", "ADR-011"), ("Production", "private endpoint, in-VNet agents")]),
    ]
    for i, (pid, icon, label, val, sub, props) in enumerate(pubs):
        d.node(pid, 730 + i * 210, 715, icon, label, val=val, sub=sub, w=190, kind="Microsoft public endpoint", props=props)
    d.text(730, 852, "Deployments, tokens, image pulls, telemetry and state use Microsoft's public endpoints; the AI request path does not.", "t-small")

    # ---------------------------------------------------------------- flows
    d.flow("h-f-call", [(1010, 252), (1130, 252)], "data", label="private", lx=1070, ly=245, speed=60,
           props=[("Path", "landing zone VNet → peering → the gateway's private endpoint in the hub"),
                  ("DNS", "the gateway name resolves to its private endpoint (privatelink.azure-api.net)")])
    d.flow("h-f-model", [(1300, 289), (1300, 315)], "data", speed=40,
           props=[("Path", "gateway → VNet integration → Foundry private endpoint"), ("Auth", "APIM's own managed identity")])
    d.flow("h-f-gwlog", [(1145, 289), (1145, 410)], "log", speed=40, props=[("Sends", "token metrics, request telemetry, gateway logs")])
    d.flow("h-f-tok", [(800, 470), (800, 715)], "id", label="token", lx=800, ly=560, speed=60,
           props=[("From", DEV["app_identity"]), ("To", "Entra ID (AzureActiveDirectory service tag)")])
    d.flow("h-f-pull", [(985, 715), (985, 470)], "mgmt", label="image pull", lx=985, ly=530, speed=60,
           props=[("From", SHARED["acr"]), ("To", "the Container Apps environment"), ("Auth", "the agent identity's AcrPull")])
    d.flow("h-f-tel", [(1015, 470), (1015, 600), (1200, 600), (1200, 715)], "log", label="app telemetry", lx=1105, ly=594, speed=60,
           props=[("From", "the staff assistant (OpenTelemetry)"), ("To", "App Insights ingestion (AzureMonitor tag)")])
    d.flow("h-f-gwtel", [(1280, 444), (1280, 715)], "log", label="gateway telemetry", lx=1280, ly=560, speed=60,
           props=[("From", "the gateway's App Insights logger (system identity)"), ("To", "App Insights ingestion (AzureMonitor tag)")])
    d.flow("h-f-deploy", [(666, 591), (700, 591), (700, 660), (1455, 660), (1455, 715)], "mgmt", label="deploy · control plane",
           lx=1370, ly=656, speed=70, props=[("Path", "Microsoft-hosted agent → Azure Resource Manager"), ("Identities", "plan and apply identities by federation (page 06)")])
    d.flow("h-f-state", [(1455, 660), (1665, 660), (1665, 715)], "mgmt", speed=60,
           props=[("Path", "pipelines read and write Terraform state"), ("Auth", "Entra only, shared keys off")])
    d.flow("h-f-inet", [(1500, 147), (1485, 147), (1485, 240), (1430, 240)], "blocked", static=True, label="refused · T2", lx=1460, ly=200,
           props=[("Test", "T2 — no public path to the gateway"), ("Expected", TEST["T2"][3])])

    # ---------------------------------------------------------------- callouts
    d.callout("h-c-rule", 730, 492, 330, 1, ["App → gateway: across the peering, to the", "gateway's private endpoint (private DNS)"], kind="data")
    d.callout("h-c-rule2", 1110, 492, 340, 2, ["Gateway → model: VNet integration to the", "Foundry private endpoint; public access off"], kind="data")
    d.callout("h-c-inet", 1490, 196, 290, "✕", ["No way into /openai from the internet:", "no key → 401; with a key → 403 (T2, T9)"], kind="warn")

    steps = [
        {"title": "Why this lab",
         "text": "A hospital's AI platform engineer runs one AI gateway that every app must use to reach a model: one place for "
                 "identity, limits, content safety and usage reporting. This lab builds that job small enough for one trial "
                 "subscription: one gateway, one agent workload, two environments, every promise proven by a test.",
         "focus": ["h-rule", "h-hub", "h-apim", "h-app"]},
        {"title": "In scope: the AI hub",
         "text": "The AI platform landing zone, per environment: a hub VNet, the APIM Standard v2 gateway, a Foundry account with "
                 "gpt-5-mini and text-embedding-3-small, and App Insights + Log Analytics. aiplz-platform builds it; "
                 "aiplz-gateway-config publishes its API and onboards agents (pages 04, 05).",
         "focus": ["h-hub", "h-apim", "h-aif", "h-mon"], "flows": ["h-f-model", "h-f-gwlog"]},
        {"title": "In scope: one agent landing zone",
         "text": "The staff assistant answers staff questions about synthetic admin policies and refuses clinical ones. It runs in an "
                 "internal Container Apps environment with its own managed identity, a smoke-test job inside its VNet and "
                 "its own Log Analytics workspace (ADR-031). The identity has no key of its own; the agent's one secret is its "
                 "gateway key, kept in the landing zone's private Key Vault and read at run time (ADR-053). Built from the "
                 "platform's template, one landing zone for the whole agent workload: a second agent of the same owner and data "
                 "scope joins it (ADR-052, page 07).",
         "focus": ["h-alz", "h-app", "h-uami", "h-job", "h-alzlaw", "h-kv"]},
        {"title": "In scope: delivery in two Azure DevOps projects",
         "text": "Three repositories by persona in two projects: the platform team's ai-platform (aiplz-platform, "
                 "aiplz-gateway-config, lab-up / lab-down) and the staff assistant workload's own agent-sta, vended by the bootstrap (ADR-047, ADR-052). "
                 "Microsoft-hosted agents deploy through Resource Manager; prod waits for approvals (page 09).",
         "focus": ["h-ado", f"h-prj-{ADO['project']}", f"h-prj-{ADO['agent_project']}", "h-repo-platform", "h-repo-gwcfg",
                   "h-repo-agent", "h-updown", "h-agentpipes", "h-state", "h-appr", "h-agents"], "flows": ["h-f-deploy"]},
        {"title": "The one rule: private end to end",
         "text": "① The app reaches the gateway across the VNet peering; the gateway's name resolves to its private endpoint in the "
                 "hub. ② The gateway reaches the models through VNet integration and the Foundry private endpoint. The prompt, the "
                 "answer and the call that carries them never touch the internet (T1). The one named exception: Foundry prompt "
                 "agents, which reach a separate gateway entrance from Microsoft's managed agent inference plane, guarded by "
                 "the project's token and its own gateway key instead of by the network (ADR-050, ADR-053); their gateway → "
                 "model hop is private too.",
         "focus": ["h-rule", "h-app", "h-apim", "h-aif", "h-c-rule", "h-c-rule2", "h-t1"], "flows": ["h-f-call", "h-f-model"]},
        {"title": "No way in from the internet",
         "text": "Both gateways keep public access only for the Foundry entrance (ADR-035, ADR-050). A call from the internet, "
                 "such as a Microsoft-hosted agent, first meets APIM's key check: without a gateway key both entrances answer "
                 "401 subscription_key_missing (T2). Even with an agent's key, the apps' API, /openai, answers 403 "
                 "private_access_only, and T9 checks that public access matches the switch in dev and prod. The models are not "
                 "reachable either: Foundry public access is off (T8), and Azure Policy allows model deployments only in the "
                 "platform (T10).",
         "focus": ["h-inet", "h-apim", "h-c-inet", "h-t2", "h-t9", "h-t8"], "flows": ["h-f-inet"]},
        {"title": "What still uses Microsoft public endpoints",
         "text": "Tokens from Entra ID, image pulls from the registry, telemetry to Azure Monitor, deployments through Resource "
                 "Manager and the Terraform state use Microsoft's public endpoints, reached through service tags. None carries a "
                 "raw prompt or answer (telemetry carries only the gateway's masked copy); each is a recorded lab compromise "
                 "with its production alternative (ADR-013, page 11).",
         "focus": ["h-pub", "h-entra", "h-acr", "h-azmon", "h-arm", "h-tfstate"],
         "flows": ["h-f-tok", "h-f-pull", "h-f-tel", "h-f-gwtel", "h-f-deploy", "h-f-state"]},
        {"title": "Out of scope",
         "text": "The enterprise platform landing zone around the AI hub is assumed (ADR-001): management groups, subscription "
                 "vending, a firewall hub, a DNS resolver, the usage pipeline, an agent portal, Foundry hosted agents, AI "
                 "Search, in-network build agents. Real patient data is never in scope. Hover a row for what the lab does instead.",
         "focus": ["h-oos"] + [o[0] for o in OUT_OF_SCOPE]},
        {"title": "The limits that shape it",
         "text": f"A free trial ({SUB['offer']}), one region, Entra ID Free (callers are authorised by an allow-list, not app roles), "
                 "one Microsoft-hosted job at a time and the trial's model quota. So both gateways run only during study sessions "
                 "(lab-up / lab-down) and come down every night.",
         "focus": ["h-limits", "h-sub", "h-updown"]},
        {"title": "Success: the tests pass",
         "text": "Success means T1–T11 and T14 pass in dev and in prod, T12 once a landing zone's Foundry project is switched on "
                 "(off by default, ADR-050) and T13 where the optional usage ledger is on (ADR-051), and every "
                 "decision behind them can be explained (page 15). Privacy is proven by tests, not by diagrams (ADR-023): the "
                 "in-VNet job runs T1, T3–T6, T8, T11 and T14; T2, T7, T9, T10 and T11's log check run from outside (page 13).",
         "focus": ["h-tests"] + [f"h-{t[0].lower()}" for t in CORE_TESTS]},
    ]
    return d, steps


def _walk_rows():
    what = {
        "01": "the lab in context, scope, constraints, success criteria (this page)",
        "02": "who does what, and the three repositories",
        "03": "the whole lab on one diagram",
        "04": "address plan, subnets, NSGs, private DNS",
        "05": "APIM per environment and the policy pipeline",
        "06": "Entra apps, managed identities, federation",
        "07": "the staff assistant and its landing zone template",
        "08": "the onboarding file, peering, the allow-list",
        "09": "CI/CD, approvals, hosted minutes",
        "10": "telemetry, token showback, costs, credit calculator",
        "11": "threats, the layers a request crosses, personal data masked and restored, Azure Policy, lab compromises",
        "12": "the build order as a map, then every step with its commands",
        "13": f"the test catalogue {TESTS[0][0]}–{TESTS[-1][0]}",
        "14": "lab-up and lab-down, teardown, rebuild, troubleshooting",
        "15": f"every decision, ADR-001 to ADR-{len(ADRS):03d}",
        "16": "values, glossary, documentation, reference repositories",
    }
    return [(f[:2], pg(f, n), "diagram + walkthrough" if kind == "dia" else "searchable tables", what[f[:2]]) for f, n, kind in NAV]


def p01():
    s = []
    s.append(("goal", "The goal", f"""
<p class="lead">{E(LAB['goal'])}</p>
<p>You are about to join a US hospital as an <b>AI platform engineer</b>. This lab rehearses that job in a tenant you
control: build the {term('AI gateway')} that every app must use to reach a model, attach one {term('agent landing zone')}
to it privately, deliver everything through Azure DevOps, and prove each promise with a test.</p>
{kv([
    ("Tenant", f"{E(TENANT['name'])} ({E(TENANT['domain'])}) · {E(TENANT['licence'])}"),
    ("Subscription", f"{c(SUB['name'])} · {E(SUB['offer'])}"),
    ("Region", f"{E(SUB['region'])} ({c(SUB['region_code'])})"),
    ("Azure DevOps", f"{c(ADO['org'])}: projects " + " and ".join(f"{c(p['name'])} ({E(p['team'])})" for p in ADO['projects'])
     + f" · {E(ADO['agents'])}"),
    ("Data", E(LAB['data'])),
    ("Folder", c(LAB['folder'])),
])}
<p>The finished lab is small on purpose: one gateway, one agent workload, two environments. What matters is that every part is
shaped like the hospital version, so each choice can be explained and defended ({pg('15', 'the decisions')}).</p>"""))

    env_rows = [
        ("Gateway", E(f"{DEV['apim_sku']} · {DEV['apim_mode']}"), E(f"{PROD['apim_sku']} · {PROD['apim_mode']}")),
        ("Models", "<br>".join(E(f"{m} ({t}) {cap}K TPM") for m, t, cap, _ in DEV["models"]),
         "<br>".join(E(f"{m} ({t}) {cap}K TPM") for m, t, cap, _ in PROD["models"])),
        ("Address block", c(NET["dev"]["block"]), c(NET["prod"]["block"])),
        ("Uptime", E(DEV["uptime"]), E(PROD["uptime"])),
        ("Cost", E(DEV["cost_day"]), E(PROD["cost_day"])),
    ]
    s.append(("build", "What you build", f"""
<p class="lead">Three things, each owned by a different persona ({pg('02')}). The diagram above draws them in the
middle; hover any part for its values.</p>
<ol>
<li><b>The AI hub</b> — the {term('AI platform landing zone')}: per environment a hub VNet, the APIM gateway, a
{term('Foundry account')} with two model deployments, and App Insights + Log Analytics. Pages {pg('04', '04')}, {pg('05', '05')}.</li>
<li><b>One agent landing zone</b> — the {E(APP['name'])}: {E(APP['does'])} It runs as a {E(APP['runtime'])} and
{E(APP['calls'])} ({pg('07')}).</li>
<li><b>Delivery</b> — three repositories, {len(PIPELINES)} pipelines, Terraform state and approvals in Azure DevOps, in two
projects: the platform team's {c(ADO['project'])} and the staff assistant workload's own {c(ADO['agent_project'])}, vended by the bootstrap
({adr(47)}, {pg('09')}). Onboarding the workload and its agents to the gateway is a pull request ({pg('08')}); it also
gives each agent its own {term('gateway key')} ({adr(53)}).</li>
</ol>
{table(["", "dev", "prod"], env_rows)}
<p>Same code, different values: dev and prod are built the same way — APIM Standard v2 with an inbound
{term('Private endpoint', 'private endpoint')} and outbound {term('VNet integration', 'VNet integration')}, both on demand
({adr(4)}, {adr(5)}, {adr(6)}). Their settings files differ only in address ranges, model capacity, approvals (prod stages
wait for approvers) and the Entra resource app ({c(DEV['entra_app'])}, {c(PROD['entra_app'])}).</p>"""))

    scope_rows = [
        ("Organisation", f"one trial subscription; resource groups, VNets and state files stand in for landing zones ({adr(3)})",
         "management groups, policy hierarchy, subscription vending"),
        ("Network", f"one AI hub VNet per environment and one landing zone VNet per agent workload, peered once by its landing-zone attachment ({adr(15)}, {adr(52)})",
         "an enterprise hub with Azure Firewall and a DNS resolver"),
        ("Gateway", f"APIM: each agent's Entra token and its own {term('gateway key')}, bound together ({adr(53)}); caller "
                    "allow-list, token limits, content safety, token metrics", "—"),
        ("Models", "gpt-5-mini and text-embedding-3-small in one Foundry account per environment",
         "AI Search and retrieval over documents (the larger estate's knowledge assistant)"),
        ("Apps", f"one agent landing zone: the staff assistant on Container Apps ({adr(7)})",
         "the agent portal; agents hosted in Foundry Agent Service"),
        ("Usage", f"token metrics per app in App Insights and a showback workbook ({adr(17)})", "the usage pipeline"),
        ("Delivery", f"Azure DevOps with Microsoft-hosted agents ({adr(10)})", "build agents inside the network (Managed DevOps Pool)"),
        ("Data", E(LAB["data"]), "any real patient data — never"),
    ]
    s.append(("scope", "In scope, out of scope", f"""
<p class="lead">This lab is the AI platform part only. The enterprise platform landing zone around it is assumed
({adr(1)}).</p>
<p>The larger Zava estate (folder {c('LandingZones/zava-lz')}) designs the whole thing: management
groups, a hub firewall, vending, a usage pipeline, an agent portal, AI Search. It stays as a reference. This lab keeps
only what an AI platform engineer owns and can build and tear down on a trial credit.</p>
{table(["Area", "In this lab", "Out (covered by the larger estate or production)"], scope_rows)}
{call("Everything left out has a place in the production profile: see the lab vs production tables on " + pg('10') + " and " + pg('11') + ".")}"""))

    paths = [
        ("Agent → gateway", "landing zone VNet peered to the hub; the gateway name resolves to its private endpoint in the hub (dev and prod alike)", pill("done", "private")),
        ("Gateway → model", "Foundry private endpoint in the hub; Foundry public network access off", pill("done", "private")),
        ("Agent → its Key Vault (gateway key)", f"the landing zone's own private endpoint {c(_env(DEV['key_vault_pe']))} in its "
         f"{c('snet-pe')}; the vault's public network access off ({adr(53)})", pill("done", "private")),
        ("App → Entra ID (tokens)", "AzureActiveDirectory service tag", pill("lab", "Microsoft public endpoint")),
        ("Image pulls", f"{c(SHARED['acr'])}: public endpoint, Entra-only, admin user off", pill("lab", "Microsoft public endpoint")),
        ("Telemetry", "App Insights ingestion over the AzureMonitor service tag", pill("lab", "Microsoft public endpoint")),
        ("Deployments", "Microsoft-hosted agents → Azure Resource Manager (control plane), the gateway keys written into "
         "each landing zone's Key Vault included (management plane, never the vault's data plane)", pill("lab", "Microsoft public endpoint")),
        ("Terraform state", f"{c(SHARED['state_sa'])}: public endpoint, Entra-only, shared keys off ({adr(11)})", pill("lab", "Microsoft public endpoint")),
    ]
    s.append(("private", "The one rule, and what “private” means here", f"""
<div class="callout"><b>The rule:</b> {E(LAB['rule'])}</div>
<p><b>The exception, named:</b> {term('Prompt agent', 'Foundry prompt agents')} make their model calls from Microsoft's
{term('Managed agent inference plane', 'managed agent inference plane')}, which no private endpoint reaches. They get a second gateway
API, the {term('Foundry entrance')} at <code>/foundry/openai</code>, guarded by identity (Entra token, caller registry, onboarding
kind) and the project's own {term('gateway key')} instead of by the network, with the same policies; <code>/openai</code> keeps
refusing every source outside the platform's network, even one that holds a key ({adr(50)}, {adr(53)}, {test_link('T2')},
{test_link('T12')}).</p>
<p>“Private” applies to the <b>AI request path</b>: the prompt, the answer and the call that carries them. That path
uses private addresses from the app to the gateway and from the gateway to the model, and nothing on it accepts
traffic from the internet. The {term('Private endpoint', 'private endpoints')} and {term('Private DNS zone', 'private DNS zones')}
that make this work are on {pg('04')}.</p>
<p>The <b>control plane</b> (deployments), <b>tokens</b>, <b>image pulls</b> and <b>telemetry</b> still use Microsoft's
public endpoints, reached through {term('Service tag', 'service tags')}. Each is a deliberate {term('Lab compromise', 'lab compromise')}
({adr(13)}) with its production alternative on {pg('11', anchor='compromises')}. The diagram above draws the private
path in the middle and the public endpoints below it (walkthrough steps 5 to 7).</p>
{table(["Traffic", "How it travels", "Kind"], paths)}"""))

    quota_rows = [(c(m), E(t), E(q), E(split)) for m, t, q, split in QUOTA]
    s.append(("constraints", "Constraints", f"""
<p class="lead">The lab fits inside a free trial and a free Azure DevOps grant. These limits shape most decisions.</p>
{table(["Constraint", "Value", "What it means for the lab"], [
    ("Credit and time", E(SUB['offer']), f"plan ≈ {_money(PLAN_TOTAL)} of the credit ({pg('10', 'credit plan and calculator', 'calc')}); both gateways run only during study sessions (lab-up / lab-down)"),
    ("Region", f"{E(SUB['region'])} ({c(SUB['region_code'])})", "everything in one region; Azure Policy allows only this one"),
    ("Identity", E(TENANT['licence']), "no Conditional Access, PIM or access packages: callers are authorised by an allow-list in the gateway"),
    ("Azure DevOps", E(ADO['grant']), f"one job at a time: lab-up runs its stages one after another, each well inside the 60-minute job limit, and the agent's own -up queues after it ({pg('09')})"),
    ("Fallback agent", E(ADO['self_hosted']), "only if the hosted limits get in the way"),
    ("APIM creation", f"Standard v2 in both environments: {E(DEV['apim_create'])}", f"so both gateways can come and go; each is created open and closed by a {term('Two-pass apply', 'two-pass apply')} ({adr(6)}, {adr(35)})"),
])}
<h3>Model quota on the trial (East US 2)</h3>
{table(["Model", "Deployment type", "Quota", "How the lab uses it"], quota_rows)}
<p>Chat uses {term('Global Standard')} because the trial has no {term('Data Zone Standard')} chat quota ({adr(9)}).</p>"""))

    trows = [(test_link(t), E(name), E(proves)) for t, name, how, exp, proves in CORE_TESTS]
    s.append(("success", "Success criteria", f"""
<p class="lead">Success means {test_link("T1")}–{test_link("T11")} and {test_link("T14")} pass in dev and in prod, and you can
explain each decision behind them. {test_link("T12")} joins them once a landing zone's Foundry project is switched on (off by
default, {adr(50)}), {test_link("T13")} where the optional usage ledger is switched on ({adr(51)}).</p>
{table(["Test", "Name", "Proves"], trows)}
<p>How each test runs, the path it exercises and the answer it expects: {pg('13')}. Privacy is proven by tests,
not by diagrams ({adr(23)}).</p>"""))

    s.append(("how", "How to use this guide", f"""
{steps_ol(
    f"<b>Start on the home page.</b> Every part of the design is a slab there; the pages are numbered 01 to {len(NAV)} and "
    "read in order. The bar at the top has ← previous and next → links, the end of every page links the same way, and "
    "⌂ Home returns to the slabs.",
    "<b>Every page from 01 to 15 opens with an interactive diagram.</b> Hover any box or line for its values; click it to pin "
    "them in the Details panel.",
    "<b>Walk through it.</b> In the Walkthrough panel, <b>Next ▶</b> and <b>◀ Previous</b> (or the <b>→</b> and <b>←</b> keys) "
    "move one step at a time and the counter shows “Step 3 of 9”; only the parts of that step stay lit, everything else dims, "
    "and the step's explanation appears in the panel. Click a step in the list to jump to it; <b>▶ Play</b> advances on its "
    "own; <b>Show all</b> (or <b>Esc</b>) shows every part again.",
    "<b>Share a step.</b> The address bar follows the walkthrough (<code>#step-3</code>): a link with it opens the page at "
    "that step.",
    "<b>Below each diagram</b> come the details: tables, commands and explanations, with a contents list beside them. "
    "<b>Pause flows</b>, <b>Speed</b> and <b>Values</b> in the header control the animation and the value labels; <b>◐</b> "
    "switches light and dark.",
    f"<b>Links:</b> {pg('03', 'a page')}, {adr(8)} (a decision on page 15), {term('Audience', 'a dashed term')} (the glossary on "
    f"page 16), {test_link('T1')} (a test on page 13).",
    "<b>Commands</b> come from the code in the three repositories and need the part of the lab they act on to be built "
    f"({pg('12')}). The grey <code># …</code> notes in a command block are for reading and are not copied.",
)}
<h3>The pages</h3>
{table(["#", "Page", "Kind", "What you get"], _walk_rows())}
{talk(
    "Why every app goes through one AI gateway: one place for identity, limits, content safety and usage reporting.",
    "How an app reaches a model without crossing the internet — and which Microsoft endpoints are still public, and what replaces them in production.",
    "How a new agent workload is onboarded by pull request, and how its token use is shown back to FinOps.",
    "How each control is proven by a repeatable test (T1–T11 and T14; T12 with a Foundry project; T13 with the optional usage ledger), not by a diagram.",
)}
<p><b>Next:</b> {pg('02')} — who does what, and the three repositories.</p>"""))

    d, steps = _hero01()
    steps[7]["link"], steps[7]["linkText"] = "#scope", "In scope, out of scope: the table ↓"
    steps[8]["link"], steps[8]["linkText"] = "#constraints", "The constraints in detail ↓"
    steps[9]["link"], steps[9]["linkText"] = "#success", "The success criteria ↓"
    notes = f"""<p>The lab in one picture: what you build in the middle, what is deliberately left out on the left, and the
Microsoft public endpoints the lab still uses at the bottom. Hover anything for its values.</p>
<ul><li>Blue lines carry the AI request: private end to end.</li>
<li>Amber lines are telemetry; grey dashed lines are deployments and image pulls; teal is a token.</li>
<li>The red dashed line is a request the gateway refuses.</li></ul>
{talk("In a hospital the AI gateway is the one control point for AI use: who called, which model, how many tokens, and what was asked with every personal value masked, so no log holds PHI.",
      "The enterprise platform around it (management groups, the firewall hub, vending) is someone else's landing zone; the AI platform team plugs into it.")}
<p><b>Next:</b> {pg("02")} — who does what, and the three repositories.</p>"""
    return page(
        "01-why-and-scope.html", "Why & scope",
        "Why this lab exists, what you build, what is deliberately left out, the one rule (the AI request path stays "
        "private), the limits of the trial, and how you will know you are done. Walkthrough: the lab in context, part by part.",
        d, steps, boxes=("sub", "zone"), flows=("data", "id", "mgmt", "log", "blocked"), notes=notes, sections=s, learn=[
            "The goal: rehearse the hospital AI platform engineer role on a private AI gateway",
            "What you build: the AI hub, one agent landing zone and the delivery around them",
            "What “private” covers here, and which Microsoft public endpoints remain (lab compromises)",
            "The trial's limits, the tests that define success, and how to use this guide",
        ],
        sources="Sources: data.py (LAB, SUB, ADO, REPOS, RES, NET, SHARED, QUOTA, TESTS, COMPROMISES); ADR-001, 003, 004, "
                "005, 006, 007, 010, 011, 013, 023, 035, 047, 050, 053.")


# ================================================================================================ page 10
def _hero10():
    """Where usage and cost become visible: the call (top), where its telemetry lands (middle), what it costs (bottom)."""
    d = D(1800, 830)
    a = RATES["alerts"]
    d.text(20, 28, "Observability & FinOps · dev shown · prod is built the same way, with its own resources", "t-cap")

    # ---------------------------------------------------------------- the agent landing zone
    d.container("h-alz", 20, 60, 360, 460, "zone", "Agent landing zone (dev)", icon="containerapps", val=APP_RG["dev"],
                props=[("Resource group", APP_RG["dev"]), ("Telemetry", "app traces to the platform's App Insights; container logs to its own workspace"),
                       ("Decision", "ADR-031"), ("Page", "07 · Agent landing zone")])
    d.node("h-app", 40, 105, "containerapps", "Staff assistant", val=DEV["app"], sub="spans and log records · no message text", w=320,
           props=[("Sends", "request spans, Agent Framework spans (agent run, chat call), gateway dependency spans with a W3C "
                            "traceparent, its own log records (azure-monitor-opentelemetry)"),
                  ("Records", "outcome, refusal reason, citation count, gateway error code"),
                  ("Settings", "telemetry_env from the landing zone template: every agent traced by default (ADR-049)"),
                  ("To", f"{DEV['appi']}, with its identity's Entra token (Monitoring Metrics Publisher, granted by the template)"),
                  ("Never", "the question, the answer, prompts, completions or tokens: ENABLE_SENSITIVE_DATA=false, forced off in code")])
    d.row("h-cae", 40, 215, "containerapps", "Container Apps environment", val=f"{DEV['aca_env']} · app + job", w=320, kind="Container Apps environment",
          props=[("Name", DEV["aca_env"]), ("Runs", f"{DEV['app']} and {DEV['test_job']}"), ("Log destination", DEV["app_law"])])
    d.node("h-alzlaw", 40, 330, "loganalytics", "Log Analytics (landing zone)", val=DEV["app_law"], sub="console + system logs · ADR-031", w=320,
           kind="Log Analytics workspace",
           props=[("dev", DEV["app_law"]), ("prod", PROD["app_law"]), ("Holds", "ContainerAppConsoleLogs_CL and system logs of the app and the smoke-test job"),
                  ("Where", f"the landing zone's own resource group, {APP_RG['dev']}"), ("Shared key", "kept: Container Apps' log destination uses it"),
                  ("Retention", "30 days by default (log_analytics_retention_days)"),
                  ("Why", "the workload team needs no rights on the platform workspace (ADR-031)"),
                  ("Kept by", "agent-staff-assistant-down (the runtime goes, the workspace stays)")])

    # ---------------------------------------------------------------- the gateway
    d.container("h-gw", 450, 60, 600, 220, "zone", DEV["apim"], icon="apim", val="telemetry with its system identity · four outputs",
                props=[("Logger", "App Insights, Entra ID ingestion with the gateway's system identity"),
                       ("Diagnostic setting", "GatewayLogs + AllMetrics to Log Analytics (resource-specific tables); GatewayLlmLogs off"),
                       ("Code", "aiplz-platform modules/apim-gateway/telemetry.tf; aiplz-gateway-config modules/apim-api")])
    d.row("h-r-metric", 470, 104, "appinsights", "7 · llm-emit-token-metric", val="Prompt / Completion / Total Tokens · app, model, env, entrance", w=560,
          kind="Policy", props=[("Policy", "llm-emit-token-metric, namespace aiplz (policies/fragments/aiplz-token-metrics.xml)"),
                                ("Metrics", "Prompt Tokens, Completion Tokens, Total Tokens"),
                                ("Dimensions", "app (caller-app, set by the app's fragment), model (deployment-id), env (named value aiplz-env)"),
                                ("Needs", "metrics_enabled on the App Insights diagnostics; CustomMetricsOptedInType = WithDimensions"),
                                ("Decision", "ADR-017"), ("Proven by", "T7")])
    d.row("h-r-diag", 470, 142, "monitor", "App Insights diagnostic", val="requests · verbosity information · W3C · body_bytes 0", w=560,
          kind="Diagnostic", props=[("Diagnostic", "applicationinsights, service-wide and on the API"), ("Sampling", "100 %, errors always logged"),
                                    ("Logged", "status, latency, operation, client IP, a few named headers (Retry-After, x-ratelimit-remaining-tokens …)"),
                                    ("Hidden", "the gateway key: data masking masks the api-key header and hides the api-key query parameter (ADR-053)"),
                                    ("Verbosity", "information: lets the masked content traces of the PII step through"),
                                    ("Correlation", "W3C: the app's traceparent joins the gateway's request and traces to the app's operation"),
                                    ("Bodies", "body_bytes = 0, frontend and backend, request and response")])
    d.row("h-r-trace", 470, 180, "appinsights", "trace policy · source aiplz-content", val="masked prompt and completion → traces", w=560,
          kind="Policy", props=[("Written by", "the PII step (prompt, after masking) and aiplz-pii-restore (completion, before the restore)"),
                                ("Holds", "the masked text, at most 30,000 characters, or sizes only (log_content false, mode off)"),
                                ("Metadata", PII["trace_metadata"]),
                                ("Never", "an original personal value or the map"), ("Decisions", "ADR-048, ADR-049"), ("Proven by", "T11")])
    d.row("h-r-logs", 470, 218, "loganalytics", "Diagnostic setting (GatewayLogs)", val="gateway logs + AllMetrics · GatewayLlmLogs off", w=560,
          kind="Diagnostic setting", props=[("Name", f"diag-{DEV['apim']}"), ("Logs", "category GatewayLogs only"), ("Metrics", "AllMetrics"),
                                            ("Destination", f"{DEV['law']} (Dedicated tables)"),
                                            ("Not sent", "GatewayLlmLogs (LLM message logging): Microsoft does not document whether it records "
                                                         "the body before or after the policies run, so it could hold the original values (ADR-040)")])
    d.node("h-aif", 1120, 105, "foundry", "Foundry account", val=DEV["foundry"], sub="model calls arrive from APIM only", w=280,
           props=[("Reached through", "its private endpoint"), ("Models", ", ".join(m for m, _, _, _ in DEV["models"])),
                  ("Answers with", "usage: prompt, completion and total tokens, which the gateway counts")])
    finops = next(p for p in PERSONAS if p[0] == "FinOps")
    d.node("h-finops", 1480, 105, "group", "FinOps", val=finops[1], sub="reads usage and the budget", w=300,
           props=[("Group", finops[1]), ("Does", finops[3]), ("Rights", finops[4]),
                  ("Not granted yet", f"read access to {_env(DEV['rg_mon'])} for the workbook (not in the code)")])

    # ---------------------------------------------------------------- where it lands: platform monitoring
    d.container("h-mon", 450, 370, 930, 200, "rg", DEV["rg_mon"], icon="rg", val="local (key) authentication off",
                props=[("Resource group", DEV["rg_mon"]), ("Stack", "aiplz-platform stacks/monitoring (modules/monitoring)"),
                       ("Kept by lab-down", "yes: only the gateway stack is destroyed")])
    d.node("h-appi", 470, 420, "appinsights", "Application Insights", val=DEV["appi"], sub="customMetrics · requests · traces", w=300,
           props=[("dev", DEV["appi"]), ("prod", PROD["appi"]),
                  ("Tables", "customMetrics (tokens), requests, dependencies, traces (the masked content traces), exceptions"),
                  ("Custom metrics", "CustomMetricsOptedInType = WithDimensions (azapi update in modules/monitoring)"),
                  ("Ingestion", "Entra only (local authentication off)"), ("Storage", "workspace-based: its data sits in " + DEV["law"])])
    d.node("h-law", 800, 420, "loganalytics", "Log Analytics workspace", val=DEV["law"], sub="gateway logs · PerGB2018 · 30 days", w=280,
           props=[("dev", DEV["law"]), ("prod", PROD["law"]), ("Holds", "APIM gateway logs (resource-specific tables) and App Insights data"),
                  ("SKU", "PerGB2018"), ("Retention", "30 days (included in the price; log_analytics_retention_days)"), ("Shared keys", "off")])
    d.row("h-wb", 1110, 420, "doc", "Showback workbook", val="AI gateway showback (dev)", w=250, kind="Workbook",
          props=[("Tiles", "tokens per app per day · tokens by app, model and env · throttled calls (429) per day"),
                 ("Code", "aiplz-platform modules/monitoring/workbook.tf (showback_workbook_enabled = true)"),
                 ("Prices", "not stored: estimate cost from the Azure pricing page"), ("For", "FinOps")])
    d.row("h-kql", 1110, 470, "search", "KQL, T7 and T11", val="tiles · t7 · t11_pii_logs.py", w=250, kind="Queries",
          props=[("Workbook", "customMetrics Total Tokens per app per day; requests with resultCode 429"),
                 ("T7", "scripts/t7_showback.py: Total Tokens by app, model, env (waits up to 10 minutes)"),
                 ("T11", "scripts/t11_pii_logs.py: the traces of one operation hold placeholders, no original value"),
                 ("Where", "sections 3 and 9 of this page")])
    d.row("h-u-ledger", 470, 506, "loganalytics", "AiplzUsage_CL · per-call ledger", val="optional · 365 days · off in the lab", w=300,
          kind="Table", props=[("Table", f"AiplzUsage_CL in {DEV['law']}: one row per gateway call (ADR-051)"),
                               ("Columns", "app, model, deployment, tokens, outcome, error code, timings, personal data counts per "
                                           "label, the gateway key's subscription and product (ApimSubscriptionId, ApimProduct, ADR-053)"),
                               ("Never", "message text, a personal data value or the gateway key itself"),
                               ("Switch", "usage_pipeline_enabled (false in the lab): page 12, chapter 5"), ("Proven by", "T13")])
    d.row("h-u-evh", 800, 506, "eventhub", "Event Hubs → ledger function", val="optional · private · keyless", w=280, kind="Pipeline",
          props=[("Event Hubs", "evhns-aiplz-dev-eus2-<sfx>, event hub aiplz-usage: Standard, 1 TU, private endpoint only"),
                 ("From", "the gateway's usage-eventhub-logger (its system identity)"),
                 ("Function", "func-aiplz-usage-dev-eus2-<sfx>, Flex Consumption in snet-func: Logs Ingestion API to AiplzUsage_CL"),
                 ("Cost", "about $30 a month while on (Event Hubs $21.90 + its private endpoint $7.30 + ingestion)")])
    d.row("h-readers", 1110, 520, "group", "Who reads content traces", val="Security, platform engineers", w=250, kind="Access",
          props=[("Security", "Reader on the subscription, Log Analytics Reader on the monitoring resource groups"),
                 ("Platform engineers", "Reader on the subscription"),
                 ("No read here", "FinOps (Cost Management Reader only), gateway operators (the gateway resource group), workload teams"),
                 ("Gap", "pipeline identities with Reader on this resource group or the subscription can query too (ADR-049)"),
                 ("Retention", "30 days")])

    # ---------------------------------------------------------------- never logged
    d.container("h-never", 20, 560, 360, 250, "warn", "Never logged, anywhere", icon="lock",
                props=[("Gateway", "body_bytes = 0 in all four directions; GatewayLlmLogs off; only the masked copy, as traces"),
                       ("Gateway key", "kept out of the gateway's diagnostics (api-key header masked, query parameter hidden); usage events "
                                       "carry its subscription and product names only; never printed by the agents or the smoke "
                                       "job (ADR-053)"),
                       ("PII step", "no original value and no map in any trace"),
                       ("App", "no question, answer, prompt, completion or token in its telemetry"),
                       ("Why", "minimum necessary: a prompt may hold PHI in a hospital; logs are copied and kept for months"),
                       ("Checked by", "T11 (no original value in the traces); the smoke test's SMOKE- marker may appear only in "
                                      "the masked prompt trace (section 8)")])
    d.lines(34, 606, ["raw prompt and completion bodies (body_bytes = 0,",
                      "frontend and backend, request and response)",
                      "GatewayLlmLogs (LLM message logging): off",
                      "the original personal values and the map",
                      "the Authorization header, tokens, gateway keys",
                      "message text in the app's spans: it logs only",
                      "outcome, refusal reason, citation count and",
                      "the gateway error code",
                      "Kept: only the gateway's masked copy (step 4)."], "t-small", gap=16)

    # ---------------------------------------------------------------- what it costs
    d.container("h-cost", 450, 610, 1330, 200, "plain", f"Cost Management · subscription {SUB['name']}", icon="cost",
                val="daily cost per resource; the budget watches it",
                props=[("Reads", "Cost Management Reader (FinOps)"), ("Activity Log", "every control-plane change, 90 days")])
    d.node("h-budget", 470, 655, "budget", "Budget", val=f"budget-aiplz-subscription · ${RATES['budget']:.0f}/month",
           sub=f"alerts {a[0]} / {a[1]} / {a[2]} % actual · 100 % forecast", w=300,
           props=[("Budget", SHARED["budget"]), ("Name", "budget-aiplz-subscription, on " + SUB["name"]), ("Period", "monthly"),
                  ("Code", "aiplz-platform stacks/governance (shared state; lab-down never touches it)"), ("Decision", "ADR-021")])
    d.node("h-alert", 800, 655, "alert", "Alert e-mail", val="to the Owner role", sub="notifies; stops nothing", w=230,
           props=[("Contact", "the subscription's Owner role (no e-mail address in code)"), ("Effect", "an e-mail; nothing is stopped"),
                  ("Thresholds", f"{a[0]}, {a[1]}, {a[2]} % of actual spend; 100 % of forecast")])
    d.container("h-meter", 1060, 645, 705, 150, "note", "What costs money", icon="cost",
                props=[("Gateway while up", f"APIM Standard v2 {_money(RATES['apimDevHour'])}/hour + its private endpoint {_money(RATES['peDay'])}/day = {_money(RATES['devHour'])}/hour per environment"),
                       ("Always on", f"{RATES['foundryPe']} Foundry + {RATES['kvPe']} Key Vault private endpoints × "
                                     f"{_money(RATES['peDay'])} + registry {_money(RATES['acrDay'])} = {_money(RATES['alwaysDay'])}/day"),
                       ("Credit plan", f"≈ ${PLAN_TOTAL:.0f} of the ${RATES['credit']:.0f} credit (sections 6 and 7)")])
    d.row("h-c-up", 1075, 690, "apim", "Each gateway, while up", val=f"≈ {_money(RATES['devHour'])}/hour per environment", w=330, kind="Cost",
          props=[("APIM Standard v2", _COST["APIM Standard v2 (dev)"][1]), ("Its private endpoint", _COST["Private endpoints"][1]),
                 ("Billed", "only between lab-up and lab-down")])
    d.row("h-c-always", 1420, 690, "pep", "Always on, up or down", val=f"≈ {_money(RATES['alwaysDay'])}/day, both environments", w=330, kind="Cost",
          props=[("Foundry private endpoints", f"{RATES['foundryPe']} × {_COST['Private endpoints'][1]}"),
                 ("Key Vault private endpoints", f"{RATES['kvPe']} × {_COST['Private endpoints'][1]}: one per landing zone and "
                                                 "environment; they stay through lab-down, like the VNet (ADR-053)"),
                 ("Registry", f"{SHARED['acr']}: {_COST['Container Registry Basic'][1]}"),
                 ("Cents", "the landing zones' Key Vaults: per 10,000 operations"),
                 ("Idle at $0", "Foundry account and deployments, Container Apps (scale to zero), Azure DevOps")])
    d.row("h-c-night", 1075, 740, "clock", "Down every night", val="agent -down 01:30 · lab-down 02:00 UTC", w=330, kind="Schedule",
          props=[("01:30 UTC", "agent-staff-assistant-down: the app runtime off, both environments"),
                 ("02:00 UTC", "lab-down: gateway-config, then the platform gateway stack, both environments"),
                 ("Back", "lab-up (environment: dev or prod) next time (page 14)")])
    d.row("h-c-plan", 1420, 740, "budget", "Credit plan", val=f"≈ ${PLAN_TOTAL:.0f} of the ${RATES['credit']:.0f} credit", w=330, kind="Plan",
          props=[(x, y) for x, y in CREDIT_PLAN])

    # ---------------------------------------------------------------- flows
    d.flow("h-f-call", [(360, 142), (470, 142)], "data", speed=70,
           props=[("Call", "app → gateway, private (page 04)"),
                  ("Then", "APIM's key check, policies 1–6 and the PII step, the model, policy 7 and the restore on the way back"),
                  ("Header", "traceparent (W3C): the app's operation ID travels to the gateway"),
                  ("Gateway key", "the api-key header: masked in the diagnostics, removed before the backend call (ADR-053)")])
    d.flow("h-f-model", [(1050, 142), (1120, 142)], "data", speed=60, both=True,
           props=[("Call", "gateway → Foundry private endpoint"), ("Back", "the answer with its usage: prompt, completion and total tokens")])
    d.flow("h-f-metric", [(690, 280), (690, 420)], "log", label="token metrics", lx=690, ly=300, speed=50,
           props=[("From", "policy 7 llm-emit-token-metric"), ("To", f"{DEV['appi']} customMetrics"), ("Dimensions", "app, model, env, entrance")])
    d.flow("h-f-trace", [(725, 280), (725, 420)], "log", label="masked traces", lx=725, ly=330, speed=50,
           props=[("From", "the trace policy (aiplz-content)"), ("To", f"{DEV['appi']} traces → {DEV['law']}"),
                  ("Holds", "the masked prompt and completion, never the values")])
    d.flow("h-f-req", [(760, 280), (760, 420)], "log", label="requests", lx=760, ly=356, speed=50,
           props=[("From", "the App Insights diagnostic"), ("To", f"{DEV['appi']} requests"), ("Bodies", "never (body_bytes = 0)")])
    d.flow("h-f-logs", [(940, 280), (940, 420)], "log", label="gateway logs", lx=940, ly=320, speed=50,
           props=[("From", "diagnostic setting: GatewayLogs + AllMetrics"), ("To", DEV["law"]), ("Contains", "status, errors, timing; no bodies"),
                  ("Not sent", "GatewayLlmLogs")])
    d.flow("h-f-apptel", [(360, 165), (415, 165), (415, 470), (470, 470)], "log", label="app traces", lx=415, ly=330, speed=50,
           props=[("From", "the staff assistant (azure-monitor-opentelemetry)"), ("To", DEV["appi"]), ("Auth", "its managed identity's Entra token")])
    d.flow("h-f-cae", [(200, 249), (200, 330)], "log", speed=40,
           props=[("From", "the Container Apps environment"), ("To", DEV["app_law"]), ("Contains", "console and system logs")])
    d.flow("h-f-ws", [(770, 457), (800, 457)], "log", static=True, props=[("Why", "App Insights stores its data in the Log Analytics workspace")])
    d.flow("h-f-wb", [(1080, 437), (1110, 437)], "log", static=True, props=[("Workbook", "queries App Insights (customMetrics, requests)")])
    d.flow("h-f-read", [(1600, 179), (1600, 437), (1360, 437)], "mgmt", label="reads", lx=1600, ly=300, speed=50,
           props=[("Who", "FinOps"), ("Reads", "the showback workbook: tokens per app, model and env")])
    d.flow("h-f-cost", [(1720, 179), (1720, 645)], "mgmt", label="cost", lx=1720, ly=300, speed=50,
           props=[("Who", "FinOps"), ("Reads", "Cost Management and the budget (Cost Management Reader)")])
    d.flow("h-f-alert", [(770, 692), (800, 692)], "log", speed=30, props=[("When", "spend crosses a threshold"), ("Sends", "an e-mail to the Owner role")])
    d.flow("h-f-ledger", [(800, 523), (770, 523)], "log", speed=30,
           props=[("From", "the usage ledger function"), ("To", "AiplzUsage_CL through the Logs Ingestion API (DCE + DCR)"),
                  ("Only", "the schema's columns: anything else is dropped")])

    # ---------------------------------------------------------------- callouts
    d.callout("h-c1", 1120, 200, 340, 1, ["Every answer carries its token counts:", "policy 7 turns them into three metrics"], kind="data")
    d.callout("h-c2", 1120, 200, 340, 2, ["App, model and env ride along as dimensions:", "the basis of showback (ADR-017)"], kind="data")
    d.callout("h-c3", 1120, 200, 340, 3, ["Requests and gateway logs: status, latency,", "errors · body_bytes = 0 · GatewayLlmLogs off"], kind="data")
    d.callout("h-c4", 1120, 200, 340, 4, ["Two masked traces per chat call: the prompt,", "then the completion before the restore"], kind="data")
    d.callout("h-c5", 1120, 200, 340, 6, ["One operation ID from the app's request to", "the gateway's traces (W3C traceparent)"], kind="data")
    d.callout("h-c6", 1120, 200, 340, 9, ["Optional ledger: one usage event per call", "→ Event Hubs → AiplzUsage_CL, 365 days"], kind="data")

    steps = [
        {"title": "A call becomes a token count",
         "text": "The staff assistant calls the gateway privately; the gateway calls the model; the answer comes back with its usage "
                 "(prompt, completion and total tokens). Policy 7, llm-emit-token-metric, records those counts for every call on the "
                 "way back, so usage is measured where every app must pass.",
         "focus": ["h-app", "h-gw", "h-r-metric", "h-aif", "h-c1"], "flows": ["h-f-call", "h-f-model"]},
        {"title": "Token metrics with four dimensions",
         "text": "Prompt Tokens, Completion Tokens and Total Tokens land in App Insights customMetrics with the dimensions app (set by "
                 "the app's own fragment), model (the deployment in the URL), env and entrance (/openai or the Foundry entrance). Two settings "
                 "make that work: metrics_enabled on "
                 "the App Insights diagnostics and CustomMetricsOptedInType = WithDimensions; the code sets both.",
         "focus": ["h-r-metric", "h-appi", "h-c2"], "flows": ["h-f-metric"]},
        {"title": "Requests and gateway logs, no raw bodies",
         "text": "The App Insights diagnostic records each request (status, latency, operation; sampling 100 %, verbosity "
                 "information, W3C correlation); the diagnostic setting sends GatewayLogs and AllMetrics to Log Analytics in "
                 "resource-specific tables. body_bytes is 0 in all four directions, and data masking keeps the gateway key out "
                 "(the api-key header masked, its query parameter hidden, ADR-053). GatewayLlmLogs, APIM's LLM message logging, "
                 "stays off: Microsoft does not document whether it records the body before or after the policies run, so it "
                 "could hold the original personal values.",
         "focus": ["h-r-diag", "h-r-logs", "h-appi", "h-law", "h-c3"], "flows": ["h-f-req", "h-f-logs", "h-f-ws"]},
        {"title": "Prompts and completions, masked",
         "text": "The only message text the platform keeps comes from the gateway's PII step: the masked prompt and, before the "
                 "restore, the masked completion, written with the trace policy (source aiplz-content) to App Insights, which "
                 "keeps its data in the central workspace for 30 days. Security and platform engineers can read them; FinOps, "
                 "gateway operators and workload teams cannot. An agent with log_content: false logs sizes and counts only (page 11).",
         "focus": ["h-r-trace", "h-appi", "h-law", "h-readers", "h-c4"], "flows": ["h-f-trace", "h-f-ws"]},
        {"title": "Every agent traced by default",
         "text": "The landing zone template grants every container agent's identity Monitoring Metrics Publisher on App Insights and gives "
                 "every container telemetry_env (connection string, ENABLE_INSTRUMENTATION=true, ENABLE_SENSITIVE_DATA=false, "
                 "resource attributes). The app sends request, Agent Framework and dependency spans and its own log records "
                 "(outcome, refusal reason, citation count, gateway error code), never the question or the answer: inside the "
                 "app the text is the unmasked original.",
         "focus": ["h-app", "h-appi"], "flows": ["h-f-apptel"]},
        {"title": "One transaction per question",
         "text": "The app's HTTP client sends a W3C traceparent with every gateway call, and the gateway's diagnostic correlates "
                 "with W3C. So App Insights shows one operation ID for the app's request, its agent and tool spans, the gateway "
                 "call and the gateway's masked traces: one end-to-end transaction per question. T11 sends its own traceparent "
                 "and reads its traces back by that ID.",
         "focus": ["h-app", "h-gw", "h-r-diag", "h-r-trace", "h-appi", "h-c5"], "flows": ["h-f-call", "h-f-apptel", "h-f-trace", "h-f-req"]},
        {"title": "The landing zone keeps its own workspace",
         "text": f"Container Apps console and system logs of the app and the smoke-test job go to {DEV['app_law']}, in the landing "
                 "zone's own resource group (ADR-031): the workload team reads its logs without any right on the platform workspace. "
                 "agent-staff-assistant-down removes the runtime but keeps the workspace.",
         "focus": ["h-alz", "h-cae", "h-alzlaw"], "flows": ["h-f-cae"]},
        {"title": "Showback: the workbook, the queries, T7",
         "text": "The workbook AI gateway showback shows tokens per app per day, tokens by app, model and environment, and throttled "
                 "calls (429) per day. FinOps reads it; the same queries are in section 3, and T7 (scripts/t7_showback.py) checks "
                 "that the app's totals appear within about 5 minutes. Prices are not stored: usage is shown, not charged.",
         "focus": ["h-appi", "h-wb", "h-kql", "h-finops"], "flows": ["h-f-wb", "h-f-read"]},
        {"title": "Per-request ledger (optional)",
         "text": "Token metrics are a meter: per minute, 30 days, no single call. Where a hospital charges departments it needs the "
                 "till roll: one durable record per call. With usage_pipeline_enabled (off in the lab, ADR-051) the gateway also "
                 "writes one usage event per authenticated call to a private Event Hub; a Flex Consumption function writes it to "
                 "AiplzUsage_CL in the same workspace, 365 days, and the workbook gets a Per-request usage tab. Counts and metadata "
                 "only, the gateway key's subscription and product names included (ADR-053), never message text or the key; "
                 "T13 proves it.",
         "focus": ["h-gw", "h-u-evh", "h-u-ledger", "h-law", "h-wb", "h-c6"], "flows": ["h-f-ledger"]},
        {"title": "The budget and its alerts",
         "text": f"A subscription budget of ${RATES['budget']:.0f} a month (ADR-021) e-mails the Owner role at {a[0]}, {a[1]} and "
                 f"{a[2]} % of actual spend and at 100 % of forecast. Alerts only notify: they stop nothing. FinOps reads costs with "
                 "Cost Management Reader.",
         "focus": ["h-cost", "h-budget", "h-alert", "h-finops"], "flows": ["h-f-alert", "h-f-cost"]},
        {"title": "What costs money: up versus always on",
         "text": f"Each gateway costs about {_money(RATES['devHour'])} an hour while it is up (APIM Standard v2 plus its private "
                 f"endpoint), in dev and prod alike. The always-on items, the Foundry and Key Vault private endpoints and the "
                 f"registry, cost about {_money(RATES['alwaysDay'])} a day. What actually "
                 "limits spending: gateways only during study sessions, the nightly -down (01:30) and lab-down (02:00 UTC), and the "
                 "trial's spending limit.",
         "focus": ["h-meter", "h-c-up", "h-c-always", "h-c-night", "h-c-plan"]},
        {"title": "Never logged, anywhere",
         "text": "Who called, which model, how many tokens, how long, what status, and the masked prompt and completion: yes. "
                 "A raw body, an original personal value, the placeholder map, the Authorization header, the gateway key, "
                 "message text in the app's spans: never. In a hospital a prompt may hold PHI, and logs are copied and kept "
                 "longer than the app's own data (section 8).",
         "focus": ["h-never", "h-r-diag", "h-r-logs", "h-r-trace", "h-app"]},
    ]
    return d, steps


def _fig_usage():
    """The optional usage pipeline (ADR-051), left to right: one event per call from the gateway to the ledger table."""
    d = D(1500, 250)
    d.text(20, 26, "Usage pipeline · optional, off in the lab · dev shown · every hop private or keyless", "t-cap")
    d.node("u-apim", 20, 70, "apim", "Gateway (both entrances)", val="aiplz-usage-event", sub="one event per call · log-to-eventhub", w=250,
           props=[("Fragment", "aiplz-usage-event at the end of outbound and on-error, before caller_not_onboarded; inline "
                               "before the PII step's and the app fragment's refusals"),
                  ("Logger", "usage-eventhub-logger: the gateway's system identity, no connection string"),
                  ("Gateway key", "only its subscription and product names (apimSubscriptionId, apimProduct, ADR-053), never the key"),
                  ("Never", "message text or a personal data value; calls without a valid key or token leave no event")])
    d.node("u-evh", 340, 70, "eventhub", "Event Hubs", val="aiplz-usage · Standard, 1 TU", sub="private endpoint only · 7 days", w=250,
           props=[("Namespace", "evhns-aiplz-<env>-eus2-<sfx>"), ("Network", "public access off; pe-evhns-aiplz-<env> in snet-pe, "
                                                                             "zone privatelink.servicebus.windows.net"),
                  ("Auth", "local auth off: APIM has Data Sender, the function Data Receiver"), ("Buffer", "keeps unread events 7 days")])
    d.node("u-fn", 660, 70, "app", "Usage ledger function", val="Flex Consumption · Python", sub="snet-func · checks every field", w=250,
           props=[("App", "func-aiplz-usage-<env>-eus2-<sfx>"), ("Trigger", "Event Hubs, consumer group usage-ledger, identity-based"),
                  ("Guard", "only the schema's fields; text fields must be short tokens; PII counts labels only"),
                  ("Code", "aiplz-platform functions/usage-ledger, deployed by the platform CD")])
    d.node("u-dcr", 980, 70, "monitor", "Logs Ingestion API", val="DCE + DCR", sub="stream Custom-AiplzUsage", w=230,
           props=[("DCE", "dce-aiplz-usage-<env>-eus2"), ("DCR", "dcr-aiplz-usage-<env>-eus2: the schema's columns only"),
                  ("Role", "Monitoring Metrics Publisher for the function's identity")])
    d.node("u-table", 1270, 70, "loganalytics", "AiplzUsage_CL", val="log-aiplz-dev-eus2", sub="365 days · one row per call", w=210,
           props=[("Table", "custom table in the central workspace"), ("Retention", "365 days, interactive"),
                  ("Read by", "the workbook's Per-request usage tab, KQL, T13")])
    for i, (a, b) in enumerate([(270, 340), (590, 660), (910, 980), (1210, 1270)]):
        d.flow(f"u-f{i}", [(a, 107), (b, 107)], "log", speed=40,
               props=[("Hop", ["log-to-eventhub, Entra (gateway identity)", "Event Hubs trigger, Entra (function identity)",
                               "upload of the batch's rows", "the DCR writes the table"][i])])
    d.lines(20, 180, ["1 · the gateway writes one event at the end of each authenticated call: counts and metadata only",
                      "2 · Event Hubs keeps it until the function reads it (7 days), reachable only from snet-apim-out and snet-func",
                      "3 · the function keeps only the schema's fields and replaces anything that looks like text, then uploads the batch",
                      "4 · the row lands in AiplzUsage_CL, next to the token metrics, kept 365 days for charging"], "t-small", gap=16)
    return figure(d, "The optional usage pipeline: gateway → Event Hubs → usage ledger function → AiplzUsage_CL (ADR-051).")


def _fig_budget():
    d = D(1100, 175)
    x0, x1 = 60, 1040
    per = (x1 - x0) / RATES["credit"]

    def X(v):
        return round(x0 + v * per, 1)

    credit, budget = RATES["credit"], RATES["budget"]
    d.text(x0, 28, f"Trial credit ${credit:.0f} · {RATES['windowDays']} days · subscription budget ${budget:.0f}", "t-title")
    d.raw(f'<g {D._attrs("b-credit", "Trial credit", "Credit", [("Offer", SUB["offer"])], "hit")}>'
          f'<rect class="c-plain" x="{x0}" y="45" width="{x1 - x0}" height="32" rx="4"/></g>', "back")
    d.raw(f'<g {D._attrs("b-plan", "Credit plan", "Plan", [(a, b) for a, b in CREDIT_PLAN], "hit")}>'
          f'<rect class="c-note" x="{x0}" y="45" width="{X(PLAN_TOTAL) - x0}" height="32" rx="4"/>'
          f'<text class="t-label" x="{x0 + 10}" y="66">credit plan ≈ ${PLAN_TOTAL:.0f}</text></g>')
    for pct in RATES["alerts"]:
        v = budget * pct / 100
        d.raw(f'<g {D._attrs(f"b-a{pct}", f"Budget alert {pct} %", "Alert", [("Fires at", f"${v:.0f} actual spend"), ("Action", "e-mail; stops nothing")])}>'
              f'<line x1="{X(v)}" y1="38" x2="{X(v)}" y2="84" stroke="#c27a00" stroke-width="2"/></g>')
    a = RATES["alerts"]
    d.text(X(budget * a[0] / 100), 102, f"{a[0]} % · ${budget * a[0] / 100:.0f}", "t-label", "middle")
    d.text(X(budget * a[1] / 100) - 4, 102, f"{a[1]} % · ${budget * a[1] / 100:.0f}", "t-label", "end")
    d.text(X(budget * a[2] / 100) + 4, 102, f"{a[2]} % · ${budget * a[2] / 100:.0f} (+ forecast)", "t-label", "start")
    d.text(x0, 124, "$0", "t-small")
    d.text(x1, 124, f"${credit:.0f}: credit used up, services stop", "t-small", "end")
    d.lines(x0, 150, ["Budget alerts only notify; they stop nothing. What stops spending: lab-down of both environments every "
                      "night, and the trial's spending limit when the credit runs out."], "t-small")
    return figure(d, f"The credit plan (≈ ${PLAN_TOTAL:.0f}) against the ${credit:.0f} credit and the ${budget:.0f} budget's "
                     "alert lines (amber). Hover a line for its values.", "Budget and credit")


# The showback workbook's queries, as in aiplz-platform/modules/monitoring/workbook.tf (two of its three tiles).
KQL_TOKENS = """
// Tokens per app per day (last 30 days) — showback workbook tile 1
customMetrics
| where timestamp > ago(30d) and name == "Total Tokens"
| extend app = tostring(customDimensions.app)
| summarize tokens = sum(valueSum) by day = bin(timestamp, 1d), app
| order by day asc
"""
KQL_429 = """
// Throttled calls (429) per day — showback workbook tile 3: the gateway's token limit at work
requests
| where timestamp > ago(30d) and resultCode == "429"
| summarize throttled = count() by day = bin(timestamp, 1d), operation_Name
| order by day asc
"""
# The query of aiplz-platform/scripts/t7_showback.py (metric Total Tokens by default).
KQL_T7 = """
// T7: token totals per app, model and env (scripts/t7_showback.py, --offset 1h by default)
customMetrics | where name == 'Total Tokens'
| summarize tokens = sum(valueSum) by app = tostring(customDimensions.app),
    model = tostring(customDimensions.model), env = tostring(customDimensions.env)
"""
# Not in the code: two extra queries (their table and column names are not yet confirmed on a deployment).
KQL_P95 = """
// p95 latency per hour, as callers see it at the gateway — not in the code
requests
| where timestamp > ago(24h)
| summarize p95_ms = percentile(duration, 95), calls = count() by hour = bin(timestamp, 1h)
| order by hour asc
"""
KQL_FAIL = """
// Failed calls by status code: 401 no key or no token, 403 not onboarded or blocked, 429 limit, 5xx backend — not in the code
requests
| where timestamp > ago(24h) and success == false
| summarize calls = count() by resultCode
| order by calls desc
"""
# The query of aiplz-platform/scripts/t11_pii_logs.py, laid out on several lines (<operation id>: T11's operation_id).
KQL_TRACES_OP = """
// The gateway's masked traces of one operation (one question): T11's check, scripts/t11_pii_logs.py
traces
| where operation_Id == '<operation id>'
| where isnotempty(customDimensions.direction)
| project timestamp, direction = tostring(customDimensions.direction), app = tostring(customDimensions.app),
    content = tostring(customDimensions.content), message
"""
# Not in the code: the masked prompts of one app (the metadata names are those the trace policy writes).
KQL_TRACES_APP = """
// The masked prompts of one app, newest first — not in the code
traces
| where timestamp > ago(24h) and tostring(customDimensions.direction) == "prompt"
| where tostring(customDimensions.app) == "staff-assistant"
| project timestamp, operation_Id, model = tostring(customDimensions.model),
    entities = tostring(customDimensions.entity_counts), message
| order by timestamp desc
"""
# Not in the code: the PII Entities metric by data classification (the dimension names are those the policy writes).
KQL_PII_CLASSES = """
// Personal data found per data classification, app and label, last 7 days — not in the code
customMetrics
| where timestamp > ago(7d) and name == "PII Entities"
| extend classification = tostring(customDimensions.classification), app = tostring(customDimensions.app),
    mode = tostring(customDimensions.mode), label = tostring(customDimensions.label)
| summarize entities = sum(valueSum) by classification, app, mode, label
| order by classification asc, entities desc
"""
T11_CMD = """
# From aiplz-platform, logged in with az (Reader on rg-aiplz-mon-<env>-eus2 is enough); a few minutes after the smoke job
OPERATION_ID="$(pbpaste | tr -d '[:space:]')"     # T11's operation_id from the smoke report, copied first
python3 scripts/t11_pii_logs.py --environment dev --operation-id "$OPERATION_ID"   # waits up to --wait-minutes 10
"""
# aiplz-gateway-config/policies/fragments/aiplz-token-metrics.xml, comment left out.
POLICY_XML = """
<fragment>
    <llm-emit-token-metric namespace="aiplz">
        <dimension name="app" value="@(context.Variables.GetValueOrDefault<string>("caller-app", "unknown"))" />
        <dimension name="model" value="@(context.Request.MatchedParameters.GetValueOrDefault("deployment-id", "unknown"))" />
        <dimension name="env" value="{{aiplz-env}}" />
    </llm-emit-token-metric>
</fragment>
"""
# The usage ledger (ADR-051), as in aiplz-platform/modules/monitoring/workbook.tf (the "Per-request usage" tab).
KQL_USAGE_DAY = """
// Tokens per app and model per day (last 30 days) — workbook tab "Per-request usage", tile 1
AiplzUsage_CL
| where TimeGenerated > ago(30d) and Outcome == "response"
| summarize tokens = sum(TotalTokens) by day = bin(TimeGenerated, 1d), App, Model
| order by day asc
"""
KQL_USAGE_MONTH = """
// Tokens and calls per app per month, for charging — workbook tab "Per-request usage", tile 2
AiplzUsage_CL
| where TimeGenerated > ago(365d)
| summarize calls = count(), prompt_tokens = sum(PromptTokens), completion_tokens = sum(ResponseTokens),
    total_tokens = sum(TotalTokens) by month = startofmonth(TimeGenerated), App, Model, Environment
| order by month desc, App asc
"""
KQL_USAGE_REFUSALS = """
// Refusals and errors by code (last 30 days) — workbook tab "Per-request usage", tile 3
AiplzUsage_CL
| where TimeGenerated > ago(30d) and Outcome != "response"
| summarize calls = count() by Outcome, ErrorCode, StatusCode, App
| order by calls desc
"""
T13_CMD = """
# From aiplz-platform, logged in with az (Log Analytics Reader on rg-aiplz-mon-<env>-eus2); only with the usage pipeline on
OPERATION_ID="$(pbpaste | tr -d '[:space:]')"     # T1's chat.operation_id from the smoke report, copied first
python3 scripts/t13_usage_events.py --environment dev --operation-id "$OPERATION_ID" --total-tokens 20 --marker SMOKE-0123456789ab
"""
# One usage event, as aiplz-gateway-config policies/usage-event.xml.tftpl writes it (the values are a sample).
USAGE_EVENT_SAMPLE = """
{"id": "0f8fad5b-d9cb-469f-a165-70867728950e", "timestamp": "2026-12-08T10:15:30.1234567Z",
 "operationId": "4bf92f3577b34da6a3ce929d0e0e4736", "env": "dev", "entrance": "private", "app": "staff-assistant",
 "callerKind": "app", "dataClassification": "confidential", "apimSubscriptionId": "aiplz-staff-assistant",
 "apimProduct": "aiplz-staff-assistant", "operation": "chat", "deploymentName": "gpt-5-mini",
 "model": "gpt-5-mini-2025-08-07", "statusCode": 200, "outcome": "response", "errorCode": "", "promptTokens": 61,
 "responseTokens": 12, "totalTokens": 73, "tokensSource": "response", "stream": false, "durationMs": 1832,
 "backendLatencyMs": 1544, "piiEntityCount": 3, "piiEntities": {"PERSON": 1, "MRN": 1, "PHONE": 1},
 "piiMode": "anonymize", "piiDetector": "language", "schemaVersion": 1}
"""

T7_CMD = """
# From aiplz-platform, logged in with az (Reader on rg-aiplz-mon-<env>-eus2 is enough); about 5 minutes after T1
python3 scripts/t7_showback.py --environment dev                       # waits up to --wait-minutes 10
python3 scripts/t7_showback.py --environment prod --app staff-assistant
"""

CALC_HTML = """
<style>
.calc .cc-in label { display: flex; flex-direction: column; gap: 3px; font-size: 12px; color: var(--ink-3); }
.calc .cc-in input[type=text] { width: 130px; }
.calc .cc-in input[aria-invalid=true] { border-color: var(--red); }
.cc-bar { position: relative; height: 24px; border: 1px solid var(--line); border-radius: 4px; background: var(--mg-soft); overflow: hidden; margin: 10px 0 4px; }
.cc-bar .lo { position: absolute; left: 0; top: 0; bottom: 0; background: var(--azure); }
.cc-bar .bud { position: absolute; top: 0; bottom: 0; width: 2px; background: var(--amber); }
.cc-scale { display: flex; justify-content: space-between; font-size: 11.5px; color: var(--ink-3); }
.calc .cc-warn { color: var(--amber); font-size: 13px; margin: 6px 0 0; }
.calc .cc-warn li { color: var(--ink-2); }
</style>
<div class="calc" id="cc">
  <div class="row cc-in">
    <label>Dev gateway hours (up)<input id="cc-dev" type="text" inputmode="decimal" value="__DEV__" autocomplete="off"></label>
    <label>Prod gateway hours (up)<input id="cc-prod" type="text" inputmode="decimal" value="__PROD__" autocomplete="off"></label>
    <label>Days (always-on items)<input id="cc-days" type="text" inputmode="decimal" value="__DAYS__" autocomplete="off"></label>
    <label>Extra $ (tokens, logs, storage)<input id="cc-extra" type="text" inputmode="decimal" value="__EXTRA__" autocomplete="off"></label>
  </div>
  <div class="row"><span class="where">Try:</span>
    <button type="button" data-cc="__DEV__,__PROD__,__DAYS__,__EXTRA__">The credit plan</button>
    <button type="button" data-cc="__DEV__,0,__DAYS__,__EXTRA__">Dev only</button>
    <button type="button" data-cc="__DEV2__,__PROD2__,__DAYS__,__EXTRA2__">Twice the sessions</button>
  </div>
  <div id="cc-err" class="err" role="alert"></div>
  <div id="cc-out" aria-live="polite"></div>
</div>
"""


def _calc_html():
    """The calculator form, its defaults and presets taken from the credit plan (CALC_DEFAULTS)."""
    d = CALC_DEFAULTS
    f = lambda v: f"{v:g}"  # noqa: E731
    return (CALC_HTML.replace("__DEV2__", f(2 * d["dev"])).replace("__PROD2__", f(2 * d["prod"]))
            .replace("__EXTRA2__", f(2 * d["extra"])).replace("__DEV__", f(d["dev"])).replace("__PROD__", f(d["prod"]))
            .replace("__DAYS__", f(d["days"])).replace("__EXTRA__", f(d["extra"])))

CALC_JS = r"""
(function () {
  "use strict";
  var R = __RATES__;
  function $(id) { return document.getElementById(id); }
  function money(v) { return "$" + v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function pct(v) { return String(Math.round(100 * v / R.credit)); }
  function read(id, label, max) {
    var el = $(id), raw = String(el.value || "").replace(/\s+/g, "").replace(/^\$/, "");
    if (/^\d{1,3}(,\d{3})+(\.\d+)?$/.test(raw)) raw = raw.replace(/,/g, "");
    else raw = raw.replace(",", ".");
    var bad = null, v = 0;
    if (raw === "") v = 0;
    else if (raw.charAt(0) === "-") bad = label + ": use 0 or more";
    else if (!/^(\d+\.?\d*|\.\d+)$/.test(raw)) bad = label + ": enter a number, e.g. 14";
    else { v = parseFloat(raw); if (!isFinite(v)) bad = label + ": enter a number"; else if (v > max) bad = label + ": at most " + max; }
    el.setAttribute("aria-invalid", bad ? "true" : "false");
    return { v: v, err: bad };
  }
  function kv(k, v) { return '<div class="kv"><div class="k">' + k + '</div><div class="v">' + v + "</div></div>"; }
  function run() {
    var d = read("cc-dev", "Dev gateway hours", 8760), p = read("cc-prod", "Prod gateway hours", 8760),
        n = read("cc-days", "Days", 365), x = read("cc-extra", "Extra $", 100000);
    var errs = [d.err, p.err, n.err, x.err].filter(Boolean);
    $("cc-err").textContent = errs.join(" · ");
    if (errs.length) { $("cc-out").innerHTML = ""; return; }
    var dev = d.v * R.devHour, prod = p.v * R.prodHour, always = n.v * R.alwaysDay;
    var total = dev + prod + always + x.v, left = R.credit - total;
    var html = '<div class="out">';
    html += kv("Dev gateway", d.v + " hours × " + money(R.devHour) + " = " + money(dev));
    html += kv("Prod gateway", p.v + " hours × " + money(R.prodHour) + " = " + money(prod));
    html += kv("Always on", n.v + " days × " + money(R.alwaysDay) + " = " + money(always));
    html += kv("Extra", money(x.v));
    html += kv("Estimated spend", money(total));
    html += kv("Share of the credit", pct(total) + " % of " + money(R.credit));
    html += kv("Credit left", left >= 0 ? money(left) : "none: over by " + money(-left));
    var fired = R.alerts.filter(function (a) { return total >= R.budget * a / 100; });
    html += kv("Budget alerts reached", fired.length ? fired.map(function (a) { return a + " %"; }).join(", ") + " of " + money(R.budget) : "none");
    html += kv("More gateway hours the credit buys", String(Math.max(0, Math.floor(Math.max(0, left) / R.devHour))));
    html += "</div>";
    var scale = Math.max(R.credit, total) || 1;
    html += '<div class="cc-bar" title="Estimated spend against the credit"><div class="lo" style="width:' + (100 * Math.min(total, scale) / scale).toFixed(2) + '%"></div>' +
      '<div class="bud" style="left:' + (100 * R.budget / scale).toFixed(2) + '%"></div></div>';
    html += '<div class="cc-scale"><span>$0</span><span>amber line: budget ' + money(R.budget) + "</span><span>" + money(scale) + (scale > R.credit ? " (over the credit)" : " (the credit)") + "</span></div>";
    var w = [];
    if (n.v > R.windowDays) w.push("The trial lasts " + R.windowDays + " days from sign-up: days beyond that need pay-as-you-go.");
    if (d.v > n.v * 24) w.push("More dev hours than " + n.v + " days hold.");
    if (p.v > n.v * 24) w.push("More prod hours than " + n.v + " days hold.");
    if (total > R.credit) w.push("Over the credit: with the spending limit on, Azure stops the services when the credit is used up. Upgrade to pay-as-you-go first, or plan fewer gateway hours.");
    else if (total >= R.budget) w.push("Over the " + money(R.budget) + " budget: every alert has fired. Fewer or shorter sessions keep you under it.");
    html += '<ul class="cc-warn">' + w.map(function (s) { return "<li>" + s + "</li>"; }).join("") + "</ul>";
    $("cc-out").innerHTML = html;
  }
  ["cc-dev", "cc-prod", "cc-days", "cc-extra"].forEach(function (id) {
    var el = $(id);
    if (!el) return;
    el.addEventListener("input", run);
    el.addEventListener("keydown", function (e) { if (e.key === "Enter") run(); });
  });
  document.querySelectorAll("[data-cc]").forEach(function (b) {
    b.addEventListener("click", function () {
      var v = b.getAttribute("data-cc").split(",");
      $("cc-dev").value = v[0]; $("cc-prod").value = v[1]; $("cc-days").value = v[2]; $("cc-extra").value = v[3]; run();
    });
  });
  if ($("cc-out")) run();
})();
"""


def p10():
    s = []
    s.append(("where", "What is collected where", f"""
<p class="lead">Two platform stores per environment: <b>Application Insights</b> ({c(DEV['appi'])}, {c(PROD['appi'])}) for
token metrics, request telemetry, every agent's spans and the gateway's masked content traces, and a <b>Log Analytics
workspace</b> ({c(DEV['law'])}, {c(PROD['law'])}) for gateway logs; App Insights is workspace-based, so all of it sits in the
workspace, in {c(_env(DEV['rg_mon']))}. Each agent landing zone adds its own workspace for container logs
({c(_env(DEV['app_law']))}, {adr(31)}). The diagram above draws every path; the table lists them.</p>
{table(["Source", "Goes to", "What", "Never"], [
    ("Gateway: " + c("llm-emit-token-metric"), "App Insights · " + c("customMetrics"), "prompt, completion and total tokens by app, model, env, entrance (namespace " + c("aiplz") + ")", "message content"),
    ("Gateway: App Insights diagnostics (service-wide and on the API)", "App Insights · " + c("requests"), "status, latency, operation, client IP, a few headers; metrics enabled", "bodies (" + c("body_bytes = 0") + " in all four directions); the Authorization header; the " + term("gateway key") + " (data masking hides the " + c("api-key") + " header and query parameter, " + adr(53) + ")"),
    ("Gateway: trace policy, source " + c("aiplz-content"), "App Insights · " + c("traces"), "the masked prompt and the masked completion (or sizes only), with app, model, operation, mode and entity counts", "original personal values; the placeholder map"),
    ("Gateway: diagnostic setting " + c("GatewayLogs"), "Log Analytics (resource-specific tables)", "gateway logs: status, errors, timing; AllMetrics", "bodies; " + c("GatewayLlmLogs") + " (LLM message logging) is not sent"),
    ("Staff assistant (azure-monitor-opentelemetry)", "App Insights, with its identity's Entra token", "request spans, Agent Framework spans, gateway dependency spans with a W3C traceparent, log records (outcome, refusal reason, citation count, gateway error code)", "questions, answers, prompts, completions, tokens, its gateway key"),
    ("Container Apps environment (app and smoke-test job)", "the landing zone's workspace " + c(_env(DEV['app_law'])), "console and system logs (" + c("ContainerAppConsoleLogs_CL") + ")", "—"),
    ("Subscription", "Activity Log (Azure, 90 days)", "every control-plane change: who deployed what", "—"),
    ("Cost Management", "Budget", "daily cost; alerts at " + " / ".join(map(str, RATES['alerts'])) + " %", "—"),
])}
<p>App Insights and the platform workspace have local (key) authentication off: APIM and the app send with their managed
identities (Monitoring Metrics Publisher). The landing zone's workspace keeps its shared key, because Container Apps' log
destination uses it ({adr(31)}). Telemetry reaches Azure Monitor over its public ingestion endpoint (AzureMonitor
{term('Service tag', 'service tag')}): a {term('Lab compromise', 'lab compromise')}; production uses a private link scope
(section 10).</p>
<p><b>The gateway key in the logs.</b> Every call carries the agent's {term('gateway key')} next to its token ({adr(53)}). The
key never appears in a log: the gateway's diagnostics hide the {c('api-key')} header and query parameter, the agents and the
smoke job never print it, and the optional usage events record only the names of its subscription and product. A key
rotation shows in App Insights as one 401 {c('subscription_key_invalid')} dependency, one Key Vault call and then a 200: the
agent reads its new key and retries ({pg('12')}).</p>"""))

    dims = [(c("app"), "the variable " + c("caller-app") + ", set by the app's fragment " + c("app-<app>") + " when the token's "
             + term("Object ID (oid)", "oid") + " matches (" + c("unknown") + " otherwise)", "staff-assistant"),
            (c("model"), "the " + c("deployment-id") + " in the request URL", "gpt-5-mini, text-embedding-3-small"),
            (c("env"), "the named value " + c("aiplz-env") + ", written by the platform's gateway stack", "dev, prod"),
            (c("entrance"), "the variable " + c("aiplz-entrance") + ", set by the API policy (" + adr(50) + ")", "private (/openai), foundry (/foundry/openai)")]
    s.append(("tokens", "Token metrics", f"""
<p class="lead">Step 7 of the gateway's policy pipeline, <b>llm-emit-token-metric</b>, records the tokens of every call
with four dimensions — the basis of {term('Showback', 'showback')} ({adr(17)}).</p>
{table(["Dimension", "Where its value comes from", "Values in the lab"], dims)}
<p>The policy emits three metrics — <b>Prompt Tokens</b>, <b>Completion Tokens</b> and <b>Total Tokens</b> — into App
Insights {c('customMetrics')}, with the dimensions in {c('customDimensions')}. Two settings make that work, and the code
sets both:</p>
{table(["Setting", "Set by", "Without it"], [
    (c("metrics_enabled = true") + " on the App Insights diagnostics", "aiplz-platform " + c("modules/apim-gateway") + " (service-wide) and aiplz-gateway-config " + c("modules/apim-api") + " (the API)", "the policy runs, but APIM drops its samples"),
    (c("CustomMetricsOptedInType = WithDimensions") + " on App Insights", "aiplz-platform " + c("modules/monitoring") + " (an " + c("azapi_update_resource") + ": not in the azurerm schema)", "the metrics arrive without their dimensions"),
])}
<p>Not yet confirmed on a deployment; check on your first build: App Insights → Usage and estimated costs → Custom
metrics shows “With dimensions”, and {c('customMetrics')} shows Total Tokens with the four dimensions ({test_link('T7')}).</p>
{cmd(POLICY_XML, "aiplz-gateway-config/policies/fragments/aiplz-token-metrics.xml (policy 7, comment left out)")}
<p>The same key (the app) is the counter key of {c('llm-token-limit')} (step 3), so the numbers FinOps sees match the
limits each app hits. The whole pipeline: {pg('05')}.</p>"""))

    s.append(("queries", "Useful queries", f"""
<p class="lead">Open App Insights → <b>Logs</b> for the environment and paste one. The first two are tiles of the showback
workbook, the third is what {test_link('T7')} runs. The queries for the masked prompt and completion traces are in
<a class="xref" href="#traces">section 9</a>.</p>
{call("They return rows once App Insights is deployed and traffic has flowed. The last two are not in the code: their table and column names are not yet confirmed on a deployment.", warn=True)}
{cmd(KQL_TOKENS, "KQL · from modules/monitoring/workbook.tf · tokens per app per day")}
{cmd(KQL_429, "KQL · from modules/monitoring/workbook.tf · throttled calls (429)")}
{cmd(KQL_T7, "KQL · from scripts/t7_showback.py · T7")}
{cmd(KQL_P95, "KQL · extra · p95 latency")}
{cmd(KQL_FAIL, "KQL · extra · failed calls by status")}
<p>{test_link('T7')} runs its query for you and waits for the totals:</p>
{cmd(T7_CMD, "Terminal · aiplz-platform/scripts/t7_showback.py")}
<p>It passes when the app has a positive total for that environment, and prints the rows as JSON. The 429 query shows
{test_link('T5')} at work.</p>"""))

    finops = next(p for p in PERSONAS if p[0] == "FinOps")
    s.append(("showback", "Showback workbook", f"""
<p class="lead">An Azure Monitor workbook, <b>AI gateway showback (dev)</b> and <b>(prod)</b>, created by the monitoring
stack next to App Insights ({c('aiplz-platform/modules/monitoring/workbook.tf')}, switched on by
{c('showback_workbook_enabled = true')}). It is meant for the FinOps persona ({c(finops[1])}).</p>
{table(["Tile", "Shows", "From"], [
    ("Tokens per app per day (last 30 days)", "a bar chart per app", c("customMetrics") + " · Total Tokens"),
    ("Tokens by app, model and environment (last 30 days)", "a table of Prompt, Completion and Total Tokens", c("customMetrics") + " · all three metrics"),
    ("Throttled calls (429) per day", "a bar chart per operation", c("requests") + " · resultCode 429"),
])}
<ul>
<li>Prices are not stored in the workbook: estimate cost from the Azure pricing page at the time.</li>
<li>Bootstrap grants {c(finops[1])} only Cost Management Reader on the subscription; reading the workbook also needs read
access to {c(_env(DEV['rg_mon']))}, which the code does not grant: add a Reader assignment there if FinOps should open it.</li>
<li>Showback reports usage per team without charging it; chargeback (moving the cost into each department's budget) is
the production step (section 10).</li>
</ul>"""))

    s.append(("usage", "Per-request usage ledger (optional)", f"""
<p class="lead">The core fact: <b>token metrics are a meter on the wall, the ledger is the till roll.</b> The meter says how
much a department used this month; the till roll lists every call, so finance can charge it and a department can dispute a
line. The ledger is optional and off in the lab ({adr(51)}); the token metrics and the workbook stay as they are either way.</p>
{table(["", "Token metrics (always)", "Usage ledger (optional)"], [
    ("What", "Prompt, Completion and Total Tokens per minute, with app, model, env, entrance", "one " + term("Usage event", "usage event") + " per authenticated call"),
    ("Where", c("customMetrics") + " in " + c(DEV["appi"]), c("AiplzUsage_CL") + " in " + c(DEV["law"])),
    ("Kept", "30 days", "365 days"),
    ("Answers", "how much each app used (showback, " + adr(17) + ")", "which call, by whom, with what outcome (chargeback)"),
    ("Path", "the App Insights logger", "an " + term("Event Hub") + " and the usage ledger function"),
    ("Cost", "cents", "about $30 a month per environment while on, plus ingestion"),
    ("Proven by", test_link("T7"), test_link("T13")),
])}
{_fig_usage()}
<h3>How one call becomes one row</h3>
{steps_ol(
    "The gateway includes " + c("aiplz-usage-event") + " at the end of outbound (the backend answered: outcome " + c("response") + ", "
    "with the tokens of the answer's " + c("usage") + " block) and of on-error (outcome " + c("error") + ", with the uniform error "
    "code); before a refusal it answers itself, the same event goes out first (outcome " + c("refused") + "). A call without a "
    "valid gateway key or token leaves none: the internet cannot write to the ledger.",
    "The platform's logger " + c("usage-eventhub-logger") + " sends it with the gateway's own identity (Azure Event Hubs Data "
    "Sender) through " + c("snet-apim-out") + " to the namespace's private endpoint; public access is off.",
    "The usage ledger function (Flex Consumption, " + c("snet-func") + ") reads batches with its own identity and keeps only the "
    "schema's fields: a text field must be a short token and the personal data counts may hold labels and numbers only, "
    "otherwise the value is replaced and counted.",
    "It uploads the rows through the Logs Ingestion API; the data collection rule declares exactly the table's columns.",
    "The workbook's " + c("Per-request usage") + " tab and the queries below read " + c("AiplzUsage_CL") + "; " + test_link("T13")
    + " finds the row of the smoke test's chat call by its operation ID.",
)}
<h3>The event</h3>
<p>Counts and metadata, never message text or a personal data value; field names follow AI Citadel's where they mean the
same thing. One file, {c("aiplz-platform/functions/usage-ledger/usage_schema.json")}, defines the table's columns, and tests
in both repositories hold the gateway's fragment to it.</p>
<p>Two fields name the {term('gateway key')} that came with the call ({adr(53)}): {c("apimSubscriptionId")} and
{c("apimProduct")}, both {c("aiplz-<app>")} (columns {c("ApimSubscriptionId")} and {c("ApimProduct")}). They say which key was
used, never the key itself; on a {c("subscription_mismatch")} refusal they show whose key came with another caller's token.
{c("schemaVersion")} stays 1.</p>
{cmd(USAGE_EVENT_SAMPLE, "json · one usage event (sample values)")}
<h3>Queries over the ledger</h3>
{call("They return rows only where the usage pipeline is on, a few minutes after the calls.", warn=True)}
{cmd(KQL_USAGE_DAY, "KQL · from modules/monitoring/workbook.tf · tokens per app and model per day")}
{cmd(KQL_USAGE_MONTH, "KQL · from modules/monitoring/workbook.tf · tokens and calls per app per month")}
{cmd(KQL_USAGE_REFUSALS, "KQL · from modules/monitoring/workbook.tf · refusals and errors by code")}
{cmd(T13_CMD, "Terminal · T13, from aiplz-platform")}
<p>Switching it on, per environment and dev first: {pg("12", "12 · switch on the usage pipeline", "usage")}. Why a function and
not Azure Monitor's own Event Hubs ingestion (preview, a commitment tier of 100 GB a day, no documented path to a namespace
without public access): {adr(51)}.</p>"""))

    s.append(("budget", "Budget and alerts", f"""
<p class="lead">{E(SHARED['budget'])} ({adr(21)}).</p>
{_fig_budget()}
{kv([("Name", c("budget-aiplz-subscription") + ", on " + c(SUB['name'])),
     ("Amount and period", f"${RATES['budget']:.0f} per month, from the first day of the month it is created in"),
     ("Alerts", " / ".join(map(str, RATES['alerts'])) + " % of actual spend, 100 % of forecast; e-mail to the Owner role"),
     ("Code", c("aiplz-platform/stacks/governance") + " (shared state " + c("shared/governance.tfstate") + "; applied with the prod platform connection; lab-down never touches it)")])}
<ul>
<li>Alerts notify (e-mail); they never stop anything.</li>
<li>What actually limits spending: both gateways run only while you study ({c('lab-up')} / {c('lab-down')}), the nightly
{c('lab-down')} of both environments ({pg('14', anchor='down')}) catches a forgotten one, and the trial's spending limit —
when the credit is used up, Azure stops the services rather than billing you.</li>
<li>The plan lands just under the 80 % alert ({_money(RATES['budget'] * RATES['alerts'][1] / 100)}), which is expected;
the 100 % alerts are the signal to stop and look.</li>
</ul>"""))

    cost_rows = [(E(a), E(b), E(cc)) for a, b, cc in COST]
    plan_rows = [(E(a), f"<b>{E(b)}</b>" if i == len(CREDIT_PLAN) - 1 else E(b)) for i, (a, b) in enumerate(CREDIT_PLAN)]
    s.append(("cost", "Cost model and credit plan", f"""
<p class="lead">Two hourly costs — the dev and prod gateways, each billed only while it is up — and a few small
always-on items (≈ {_money(RATES['alwaysDay'])} a day). Everything else is cents.</p>
{table(["Item", "Rate", "Notes"], cost_rows)}
{kv([("dev, all in", E(DEV['cost_day']) + " — " + E(DEV['uptime'])), ("prod, all in", E(PROD['cost_day']) + " — " + E(PROD['uptime'])),
     ("either gateway if left on", E(PROD['apim_cost'])),
     ("always on, both environments", f"≈ {_money(RATES['alwaysDay'])}/day: {RATES['foundryPe']} Foundry and {RATES['kvPe']} "
      f"landing zone Key Vault private endpoints × {_money(RATES['peDay'])} + registry {_money(RATES['acrDay'])} "
      f"({term('Key Vault')}: {adr(53)})")])}
<h3>Credit plan</h3>
{table(["Use", "Estimate"], plan_rows)}
<p>Rates are planning estimates; the real figures come from Cost Management after the first days of a build.</p>"""))

    s.append(("calc", "Credit calculator", f"""
<p>Try your own plan. Each gateway costs {_money(RATES['devHour'])} an hour while it is up (APIM Standard v2
{_money(RATES['apimDevHour'])} + its private endpoint at {_money(RATES['peDay'])} a day), in dev and in prod alike. The
always-on items cost {_money(RATES['alwaysDay'])} a day whether the gateways are up or not ({RATES['foundryPe']} Foundry and
{RATES['kvPe']} Key Vault private endpoints at {_money(RATES['peDay'])} + the registry {_money(RATES['acrDay'])}). Extra covers
tokens, logs and storage (the plan allows {E(_plan('Tokens')[1])}). Rates come from the cost table above.</p>
<p>The defaults are the credit plan: dev {E(_plan('Dev gateway')[0].split(', ')[1])} = {CALC_DEFAULTS['dev']} hours, prod
{E(_plan('Prod gateway')[0].split(', ')[1])} = {CALC_DEFAULTS['prod']} hours, {CALC_DEFAULTS['days']} days of always-on items and
{_money(CALC_DEFAULTS['extra'])} extra. They add up to {_money(CALC_DEFAULT_TOTAL)}, the plan's ≈ ${PLAN_TOTAL:.0f}.</p>
{_calc_html()}
<p>Works offline; nothing you type leaves this page.</p>"""))

    s.append(("phi", "PHI-safe logging", f"""
<p class="lead">The gateway logs <b>who, what model, how many tokens, how long and what status</b>, and the prompt and the
answer only <b>masked</b> (step 8 of the policy pipeline: {E(next(w for st, _, w in POLICY if st == "8"))}; {adr(48)}).</p>
{table(["Logged", "Not logged"], [
    ("time, app, model, environment", "raw prompt and completion bodies"),
    ("status code, error code, latency", "request and response bodies (" + c("body_bytes = 0") + ", frontend and backend, both ways)"),
    ("token counts (prompt, completion, total)", "Authorization headers, tokens and gateway keys (the " + c("api-key") + " header and query parameter are masked)"),
    ("client IP and a few named headers", c("GatewayLlmLogs") + ", APIM's LLM message logging (not sent)"),
    ("the masked prompt and completion, with entity counts (section 9)", "original personal values and the placeholder map"),
])}
<p><b>Why.</b> A prompt carries whatever a user typed; in a hospital that will sooner or later be protected health
information. Logs are copied, retained for months, exported and read by more people than the app's own data, so the
<b>minimum necessary</b> rule says they should not hold it. The lab uses synthetic data only, but practises the habit.</p>
{check("The smoke test's marker (" + c("SMOKE-") + " and 12 hex characters, sent in its " + test_link("T1") + " prompt and printed in its report) appears only in the gateway's masked prompt trace (" + c("aiplz-content") + "), in no request, dependency, gateway or container log (" + pg("13") + ")",
       test_link("T11") + "'s synthetic name, record number and phone appear in no trace at all: " + c("t11_pii_logs.py") + " finds placeholders only")}"""))

    s.append(("traces", "Prompts and completions (masked traces)", f"""
<p class="lead">The core fact: <b>every prompt and completion is in the central workspace, and none of them holds a personal
value.</b> The gateway writes them after its PII step has replaced each value with a {term('placeholder')}, like a
transcript where every name is already blacked out before it is filed ({adr(48)}, {adr(49)}).</p>
{kv([("Where", f"App Insights {c(_env(DEV['appi']))} → table {c('traces')}; App Insights is workspace-based, so the data sits in "
               f"{c(_env(DEV['law']))}, {c(_env(DEV['rg_mon']))}, 30 days"),
     ("Written by", f"the trace policy (source {c('aiplz-content')}, severity information): the PII step writes the prompt after "
                    f"masking, {c('aiplz-pii-restore')} the completion before restoring; the diagnostic's verbosity "
                    f"{c('information')} lets them through"),
     ("Each trace holds", f"the masked text (at most {PII['log_max']}) and the metadata direction, app, model, deployment, "
                          f"operation, data_classification, pii_mode, entity_counts and content ({c('masked')} or {c('metadata-only')})"),
     ("Per app", f"{c('log_content: false')} in the onboarding file keeps sizes and counts only ({pg('08')}); detect mode logs "
                 f"the completion as sizes only; off mode logs sizes only"),
     ("Never", "an original value, the placeholder map, a raw body"),
     ("Cost", "two traces of up to 30,000 characters per chat call: Log Analytics is billed per GB, so a busy agent sets "
              + c("log_content: false"))])}
<h3>One transaction per question</h3>
<p>Every agent is traced by default: the landing zone template grants each container agent's identity Monitoring Metrics Publisher and gives
each container {c('telemetry_env')} ({pg('07')}, {term('Telemetry contract', 'the telemetry contract')}). The app's HTTP client
sends a W3C {term('Trace context', 'traceparent')} with every gateway call, and the gateway's diagnostic correlates with W3C, so
App Insights → <b>Transaction search</b> shows one operation: the app's request, its agent and tool spans, the gateway call and
the gateway's two masked traces. The app's own spans carry no message text ({c('ENABLE_SENSITIVE_DATA=false')}, forced off in
its code): inside the app the text is the unmasked original.</p>
<h3>Who can read them</h3>
{table(["Who", "Access to the monitoring resource group", "Reads the traces"], [
    ("Security (" + c("grp-aiplz-security") + ")", "Reader on the subscription, Log Analytics Reader on the monitoring resource groups", "yes"),
    ("Platform engineers", "Reader on the subscription", "yes"),
    ("FinOps", "none (Cost Management Reader only)", "no"),
    ("Gateway operators", "none (Reader on the gateway resource group only)", "no"),
    ("Workload teams", "none (Reader on their own resource groups only)", "no"),
    ("Pipeline identities with Reader (agent plan and apply, platform plan, gateway-config)", "Reader on the resource group or the subscription, to look App Insights up", "technically yes: a gap"),
])}
{call("<b>The gap, said plainly.</b> Pipeline identities that hold Reader there can query the traces too. They run reviewed "
      "pipeline code only. The production fix: content traces in a dedicated table or workspace with table-level RBAC "
      "(Security only), and custom roles for the pipelines that read App Insights' properties but cannot query data (" + adr(49) + ").", warn=True)}
<h3>Why APIM's LLM message logging stays off</h3>
<p>APIM can log LLM messages itself ({c('GatewayLlmLogs')}). Microsoft does not document whether that log records the body
before or after the policies run, so it could hold the very values the PII step removes. The diagnostic setting sends
{c('GatewayLogs')} only; the masked text arrives through the trace policy instead ({adr(40)}).</p>
<h3>Queries for the masked traces</h3>
{call("Not yet confirmed on a deployment: the names APIM gives the trace policy's metadata in " + c("customDimensions") + ".", warn=True)}
{cmd(KQL_TRACES_OP, "KQL · from scripts/t11_pii_logs.py · the masked prompt and completion of one operation")}
{cmd(KQL_TRACES_APP, "KQL · extra · the masked prompts of one app")}
<p>The metric <code>PII Entities</code> counts what the PII step found, with five dimensions (the most
<code>emit-metric</code> allows): {E(PII["metric_dimensions"].split(" (")[0])}. So Security can audit by
{term("Data classification", "data classification")}: personal data in a <code>public</code> app is worth a look even though
<code>block</code> refused it ({adr(48)}).</p>
{cmd(KQL_PII_CLASSES, "KQL · extra · personal data found per data classification")}
{cmd(T11_CMD, "Terminal · T11's log check, from aiplz-platform")}
<p>It passes when the prompt and the completion trace exist, the prompt trace holds a placeholder for each value and no
trace of the operation holds an original value. It prints the verdict as JSON and never a trace's text.</p>"""))

    s.append(("labprod", "Lab vs production", f"""
{labprod([
    ("Telemetry path", "public ingestion over the AzureMonitor service tag", "Azure Monitor Private Link Scope (AMPLS); ingestion private only"),
    ("Security monitoring", "logs and budget alerts only", "Microsoft Sentinel on the workspace: gateway, Entra and Activity logs; rules for unusual token use"),
    ("Cost allocation", "showback: token metrics per app in a workbook; the per-call usage ledger is in the code, off (ADR-051)", "chargeback: each department's share of tokens from the usage ledger and of tagged resources, fed to finance monthly"),
    ("Alerting", "budget e-mails", "action groups to the on-call rota: 5xx rate, 429 rate, latency, quota"),
    ("Retention", "workspace defaults", "set by the hospital's records policy, with long-term archive"),
    ("Prompt logging", "masked prompt and completion traces in the shared workspace (Security, platform engineers)",
     "the same masking; content traces in a dedicated table or workspace with table-level RBAC; de-identification by Azure Health Data Services"),
])}
{talk(
    "Token metrics per app are what make a shared AI platform fundable: each department sees its own usage before anyone talks about charging.",
    "Logging only the masked copy is a design choice to defend in a privacy review: it answers every operational question, and shows what was asked, without storing PHI.",
    "AMPLS and Sentinel are the first two things to add on the hospital's estate; the queries stay the same.",
)}
<p><b>Next:</b> {pg('11')} — the threats, the controls against them, personal data masked layer by layer, and the tests that prove them.</p>"""))

    script = CALC_JS.replace("__RATES__", json.dumps(RATES))
    d, steps = _hero10()
    for i, (a, t) in {3: ("#traces", "The masked traces, who reads them, the queries ↓"), 7: ("#showback", "The showback workbook ↓"),
                      8: ("#usage", "The per-request ledger, its event and its queries ↓"),
                      9: ("#budget", "The budget and its alerts ↓"), 10: ("#calc", "Try the credit calculator ↓"),
                      11: ("#phi", "PHI-safe logging ↓")}.items():
        steps[i]["link"], steps[i]["linkText"] = a, t
    notes = f"""<p>Three tiers: the call at the top, where its telemetry lands in the middle, what it costs at the bottom. Dev is
drawn; prod has its own App Insights, workspace and landing-zone workspace. Hover anything for its values.</p>
<ul><li>Amber dotted lines are telemetry; blue is the model call; grey dashed lines are FinOps reading.</li>
<li>Usage is measured at the gateway, where every app must pass; costs come from Cost Management, not from logs.</li></ul>
{talk("Token metrics per app are what make a shared AI platform fundable: each department sees its own usage before anyone talks about charging.",
      "Logging only the masked copy is a design choice to defend in a privacy review: it shows what was asked without storing PHI.")}
<p><b>Next:</b> {pg("11")} — the threats, the controls against them, personal data masked layer by layer, and the tests that prove them.</p>"""
    return page(
        "10-observability-finops.html", "Observability & FinOps",
        "What the lab records and where, every agent traced by default, prompts and completions kept only masked, token "
        "metrics per app (showback), the optional per-call usage ledger (chargeback), the queries you will use, the budget, "
        "the cost model and a credit calculator. Walkthrough: from one call to the bill.",
        d, steps, boxes=("rg", "zone"), flows=("data", "log", "mgmt"), notes=notes, sections=s, script=script, learn=[
            "Where each signal goes: token metrics, requests, every agent's spans and the masked content traces to App Insights, logs to Log Analytics",
            "How llm-emit-token-metric turns every call into tokens per app, model and environment, and how the optional usage ledger keeps one row per call",
            "The queries you will use: the showback workbook's, T7's, and two extras",
            "What the lab costs, how the $200 credit is planned, and a calculator to test your own plan",
            "Why raw bodies are never logged, who can read the masked prompts and completions, and how one question becomes one transaction",
        ],
        sources="Sources: data.py (RES, SHARED, COST, CREDIT_PLAN, POLICY, PII); code: aiplz-platform modules/monitoring, "
                "modules/apim-gateway/telemetry.tf, modules/agent-landing-zone/telemetry.tf, modules/governance, "
                "scripts/t7_showback.py, t11_pii_logs.py and t13_usage_events.py, modules/usage-pipeline, functions/usage-ledger; "
                "aiplz-gateway-config policies/fragments/aiplz-token-metrics.xml, policies/usage-event.xml.tftpl, "
                "aiplz-pii-anonymize.xml.tftpl, aiplz-pii-restore.xml.tftpl, modules/apim-api (data masking of the gateway "
                "key); agent-staff-assistant agents/staff-assistant/staff_assistant/telemetry.py; ADR-017, ADR-021, ADR-031, "
                "ADR-040, ADR-048, ADR-049, ADR-051, ADR-053; Microsoft Learn: "
                "llm-emit-token-metric policy, log-to-eventhub policy, Logs Ingestion API.")


# ================================================================================================ page 11
# One request crosses six layers, left to right; the fourth masks personal data (ADR-048). Each layer: (id, title, icon, val,
# x, w, rows, props); rows: (id, icon, label, val, props). The rows are short on purpose: their full text is in the props.
L_Y, L_H, ROW0, ROW_STEP = 76, 264, 120, 38
REQ_Y, ANS_Y = 292, 314
LAYERS = [
    ("h-net", "1 · Network isolation", "nsg", "page 04 · T2, T8, T9", 190, 210, [
        ("h-net-a", "containerapps", "Internal Container Apps", "no public ingress",
         [("Environment", "Container Apps internal environment in snet-aca"), ("Ingress", "a private IP in the landing zone VNet only")]),
        ("h-net-b", "nsg", "NSGs end in deny 4000", "out: gateway + tags",
         [("NSGs", ", ".join(dict.fromkeys(n for n, *_ in NSG))),
          ("App subnet out", "the hub's snet-pe on 443, the service tags Container Apps needs, Azure DNS"),
          ("Hub", "rules target the ASGs of the private endpoints")]),
        ("h-net-c", "pep", "Private gateway", "/openai: private only",
         [("Gateway", "inbound private endpoint pe-apim-aiplz-<env> in the hub's snet-pe"),
          ("Public access", "kept by the second apply only for the Foundry entrance /foundry/openai, dev and prod (ADR-035, ADR-050)"),
          ("/openai", "403 private_access_only to any source outside the private endpoint and the environment's block"),
          ("Tests", "T2 (/openai 403 from the internet), T9 (public access matches foundry_agents_enabled)")]),
        ("h-net-d", "dnszone", "Foundry DNS: hub only", "apps can't skip it",
         [("Zones", "privatelink.cognitiveservices / openai / services.ai linked to hub VNets only (ADR-014)"),
          ("Effect", "an app that tries to skip the gateway finds no private record; public access is off → 403 (T8)")]),
    ], [("Controls", "internal environment, four NSGs per environment, private endpoints, private DNS"), ("Page", "04 · Network & DNS")]),
    ("h-who", "2 · Who calls", "entra", "page 06 · T3, T4, T14", 424, 206, [
        ("h-who-k", "keyvault", "Gateway key", "APIM checks it first",
         [("Check", "APIM's own, before any policy (even before /openai's source rule): a subscription key of a product "
                    "linked to this API, in the api-key header or query parameter"),
          ("Product", "one per onboarded agent, aiplz-<app>, linked to the API of its kind only: a key opens one entrance"),
          ("Refusals", "401 subscription_key_missing (T14) · 401 subscription_key_invalid: a wrong, rotated or other "
                       "entrance's key"),
          ("All-access key", "APIM's built-in all-access subscription is suspended by the apis stack"),
          ("Confirm on your first build", "the key refusals reach on-error and get the uniform error shape"),
          ("Decision", "ADR-053")]),
        ("h-who-a", "entra", "Entra token", "tenant + audience",
         [("Policy", "1 · validate-azure-ad-token (fragment aiplz-validate-token)"), ("Audience", "api://app-aigw-<env> (or its client ID)"),
          ("Refusal", "401 unauthorized (T3: the agent's key without a token)"),
          ("Then", "the Authorization header is deleted once the token's claims are read: the token never reaches the model")]),
        ("h-who-b", "group", "Caller allow-list", "oid in app-<app>",
         [("Policy", "2 · one fragment app-<app> per onboarded app, included in the API policy (ADR-037, ADR-038)"),
          ("Refusal", "403 caller_not_onboarded (T4: the probe identity's token with the agent's key)"),
          ("Source", "the app's onboarding file, a reviewed pull request (page 08)")]),
        ("h-who-d", "lock", "Key bound to caller", "its own key, else 403",
         [("Policy", "2 · in the app's fragment app-<app>, right after the caller match"),
          ("Check", "the accepted key's subscription must be the app's own, aiplz-<app>"),
          ("Refusal", "403 subscription_mismatch: This gateway key belongs to another app."),
          ("Test", "no live test (it needs two agents' keys): the golden-file tests of the app fragment cover it offline"),
          ("Decision", "ADR-053")]),
    ], [("Controls", "APIM's key check, validate-azure-ad-token, caller allow-list, key binding"),
        ("Two credentials", "the token says who calls, the key which door is theirs; the gateway opens only when both are "
                            "valid and belong to the same onboarded caller"),
        ("Decisions", "ADR-008, ADR-053"), ("Page", "06 · Identity & access")]),
    ("h-much", "3 · How much", "clock", "page 05 · T5", 640, 206, [
        ("h-much-a", "model", "Model allow-list", "else 403",
         [("Policy", "3 · inside the app's fragment"), ("List", "models: in the onboarding file"), ("Refusal", "403 model_not_allowed")]),
        ("h-much-b", "clock", "Tokens per minute", f"{TPM_LIMIT:,} in dev → 429",
         [("Policy", "llm-token-limit, counter key = the app"), ("Refusal", "429 token_limit with Retry-After (T5)")]),
        ("h-much-c", "budget", "Tokens per month", f"{MONTH_LIMIT:,} → 403",
         [("Policy", "llm-token-limit monthly quota"), ("Refusal", "403 token_quota (ADR-027)")]),
        ("h-much-d", "appinsights", "Counter key: the app", "same as showback",
         [("Why", "the numbers FinOps sees match the limits each app hits (page 10)"),
          ("Counts", "the model's reported usage, which is the masked request (ADR-048)")]),
    ], [("Controls", "llm-token-limit per app, inside the app's fragment, just before the PII step; the subscription budget behind it (ADR-021)"),
        ("Page", "05 · AI gateway")]),
    ("h-pii", "4 · Personal data (PII/PHI)", "language", "ADR-048 · T11", 856, 290, [
        ("h-pii-det", "language", "Detect: Language + MRN pattern", "names, phones, e-mail, address …",
         [("Service", "Azure AI Language PII detection on the Foundry account (" + PII["api"] + ")"),
          ("Categories", ", ".join(PII["default_categories"]) + "; Age and Date only when the app opts in"),
          ("Record numbers", "the pattern " + PII["mrn_pattern"] + " (Language has no MRN category)"),
          ("Confidence", "at least " + PII["confidence"]), ("Auth", "APIM's managed identity, the Foundry private endpoint"),
          ("Size", PII["documents"]), ("Fails closed", "503 pii_check_unavailable")]),
        ("h-pii-mask", "lock", "Mask: value → [[LABEL_n]]", "the map: this request only",
         [("Labels", ", ".join(f"{c_} → {l}" for c_, l in PII["labels"])),
          ("How", "each distinct value once, longest first, whole words only, inside the message text only (JSON-aware)"),
          ("Map", "the request's variable pii-mapping: never logged, never stored"),
          ("System message", PII["system_note"])]),
        ("h-pii-res", "doc", "Restore the answer", "outbound: values back in",
         [("Fragment", "aiplz-pii-restore, on a 200 chat answer"), ("Where", "choices[].message.content only"),
          ("Tolerates", "[[ PERSON_1 ]] with spaces; an unknown placeholder stays as it is"),
          ("Not restored", "tool-call arguments (neither masked nor restored); streamed answers (refused in anonymize mode)")]),
        ("h-pii-log", "appinsights", "Trace the masked text only", "prompt in · completion out",
         [("Policy", "trace, source aiplz-content, severity information"),
          ("Prompt", "after masking: what the model sees"), ("Completion", "before the restore: what the model wrote"),
          ("Metadata", PII["trace_metadata"]),
          ("At most", PII["log_max"] + " each; log_content false → sizes and counts only")]),
    ], [("Fragments", "aiplz-pii-anonymize (inbound) and aiplz-pii-restore (outbound)"),
        ("Per app", "data_protection.data_classification decides pii_mode: "
                    + " · ".join(f"{cls} → {dflt}" for cls, _, dflt, _ in PII["classes"]) + " by default (page 08)"),
        ("Decision", "ADR-048"), ("Proven by", "T11")]),
    ("h-ask", "5 · What is asked", "safety", "page 05 · T6", 1156, 206, [
        ("h-ask-a", "safety", "Prompt Shields", "injection: 403",
         [("Policy", "4 · llm-content-safety (shield-prompt)"), ("Refusal", "403 content_blocked (T6)"), ("Decision", "ADR-018")]),
        ("h-ask-b", "safety", "Harm categories", "severity 4 and up: 403",
         [("Categories", "Hate, SelfHarm, Sexual, Violence"), ("Levels", "0, 2, 4, 6: blocked from 4")]),
        ("h-ask-c", "alert", "Fails closed", "503 if no answer",
         [("Refusal", "503 content_safety_unavailable"), ("Why", "an unchecked prompt never reaches the model")]),
        ("h-ask-d", "doc", "On the masked text", "chat completions",
         [("Checks", "the text after the PII step: placeholders, never the values"), ("Completions", "not checked (enforce-on-completions false)"),
          ("Second layer", "the deployment's default content filter; the app's own guard (ADR-043)")]),
    ], [("Controls", "llm-content-safety through the Foundry account's Content Safety"), ("Page", "05 · AI gateway")]),
    ("h-key", "6 · Keyless to the model", "uami", "page 06 · T8, T10", 1372, 222, [
        ("h-key-a", "uami", "APIM's own identity", "OpenAI User role",
         [("First", "the API policy deletes the caller's api-key header and query parameter: the gateway key stays at the "
                    "gateway (ADR-053)"),
          ("Policy", "5 · the backend's managed identity credentials"), ("Roles", RUNTIME_IDS[0][1])]),
        ("h-key-b", "pep", "Foundry private endpoint", "public access off",
         [("Endpoint", "pe-aif-aiplz-<env> in the hub's snet-pe"), ("Reached by", "APIM's VNet integration only")]),
        ("h-key-c", "keyvault", "Key access off", "local auth + policy",
         [("Foundry", "local_auth_enabled = false"), ("Policy", "aiplz-deny-ai-key-access (Deny, ADR-036)")]),
        ("h-key-d", "internet", "Outbound restricted", "calls out to no host",
         [("Setting", "outbound_network_access_restricted = true, no allowed FQDNs"),
          ("Not yet confirmed on a deployment", "models, Content Safety and Language keep working with it")]),
    ], [("Controls", "managed identity backend, private endpoint, keys off, outbound restricted"),
        ("Caller's key", "removed before the backend call: no key travels towards the models"),
        ("Account", f"aif-aiplz-<env>-eus2-{SFX}")]),
]
# Who each layer stops: (id, layer index, x, w, label, val, test). Layer 2 has three: no key, no token, not onboarded.
STOPPED = [
    ("h-s-inet", 0, 192, 100, "Internet", "401/403 · T2", "T2"),
    ("h-s-skip", 0, 296, 106, "Direct to model", "no DNS · T8", "T8"),
    ("h-s-nokey", 1, 408, 72, "No key", "401 · T14", "T14"),
    ("h-s-notok", 1, 484, 72, "No token", "401 · T3", "T3"),
    ("h-s-probe", 1, 560, 96, "Not onboarded", "403 · T4", "T4"),
    ("h-s-loop", 2, 670, 156, "A runaway loop", "429 · T5", "T5"),
    ("h-s-pii", 3, 866, 124, "Check fails", "503 · fail closed", ""),
    ("h-s-inj", 4, 1179, 160, "Prompt injection", "403 · T6", "T6"),
    ("h-s-key", 5, 1403, 160, "A stolen model key", "none exist", ""),
]


# What each policy assignment does, in a few words (the diagram's rows).
GOV_SHORT = {"aiplz-deny-ai-public-access": "Deny: public AI Services accounts (T10)", "aiplz-deny-ai-key-access": "Deny: AI Services keys",
             "aiplz-allowed-locations": "Deny: anything outside eastus2", "aiplz-audit-apim-private-link": "Audit: APIM private link (T9 checks)"}


def _hero11():
    """One request with synthetic personal data (T11's text) crosses six layers left to right and comes back; the fourth
    masks the personal data before the model, traces only the masked text and restores the values for the app. The app
    brings two credentials: its token and its gateway key, read from its landing zone's Key Vault (ADR-053). Under the
    layers: who each one stops; below: the central workspace that holds the masked traces, and the controls that span every
    layer (one error shape, one secret per agent, Azure Policy, lab compromises)."""
    ex = PII_EXAMPLE
    d = D(1800, 844)
    d.text(20, 26, "Security, privacy & guardrails · one request crosses six layers; each can stop it on its own · the fourth masks "
                   "personal data before the model and restores it after · red: who each layer stops", "t-cap")
    d.container("h-gw", 412, 44, 1194, 308, "plain", "Inside the AI gateway: the policies in order", icon="apim",
                props=[("Gateway", "APIM Standard v2, one per environment"),
                       ("Order", "gateway key (APIM, before any policy) → token → allow-list and key binding → model list and "
                                 "token limit → PII step → content safety → key removed, keyless backend; outbound: completion "
                                 "trace → restore → headers"),
                       ("Code", "aiplz-gateway-config policies/ (page 05)")])
    d.node("h-kv", 20, 140, "keyvault", "Key Vault (private)", val="its gateway key", sub="own identity only", w=156,
           kind="Key Vault",
           props=[("Name", f"kvagent<code><env><sfx> (dev: {DEV['key_vault']}), one per landing zone"),
                  ("Secret", "aiplz-gateway-key-staff-assistant: the agent's gateway key, the one secret it holds"),
                  ("Network", f"public network access off; private endpoint {_env(DEV['key_vault_pe'])} in the landing zone's snet-pe"),
                  ("Reader", "the agent's own identity only: Key Vault Secrets User on that one secret"),
                  ("Writer", "the agent's onboarding state in aiplz-gateway-config, over the management plane: the key is never "
                             "in Terraform state, a plan, an output or a pipeline log"),
                  ("Rotation", "regenerated every 60 days, or when key_generation is raised; the secret expires 90 days after "
                               "its rotation"),
                  ("Decision", "ADR-053")])
    d.node("h-app", 20, 262, "containerapps", "Staff assistant", val="onboarded app", sub="token + gateway key", w=156,
           props=[("Agent", "ca-agent-sta-asst-<env>"), ("Identity", "id-agent-sta-asst-<env>-eus2 (its own)"), ("Token", "audience api://app-aigw-<env>"),
                  ("Gateway key", "read at run time from its landing zone's Key Vault with its own identity (GATEWAY_KEY_SECRET_URI), "
                                  "kept in memory, sent as the api-key header; after a 401 subscription_key_invalid it reads the "
                                  "secret once more and retries"),
                  ("Sends (T11's synthetic text)", ex["prompt"]), ("Gets back", ex["answer"]),
                  ("Its own spans", "no message text (ENABLE_SENSITIVE_DATA=false, ADR-049)")])
    d.flow("h-f-kv", [(98, 214), (98, 262)], "id", speed=40,
           props=[("Read", "the agent's identity gets a token for Key Vault and reads its secret over the private endpoint"),
                  ("When", "at start, and again after a 401 subscription_key_invalid (a rotated key)"),
                  ("Never", "an environment variable with the key, a log line or a smoke report")])
    for lid, title, icon, val, x, w, rows, props in LAYERS:
        d.container(lid, x, L_Y, w, L_H, "zone", title, icon=icon, val=val, props=props)
        for j, (rid, ricon, label, rval, rprops) in enumerate(rows):
            d.row(rid, x + 10, ROW0 + j * ROW_STEP, ricon, label, val=rval, w=w - 20, kind="Control", props=rprops)
    d.node("h-aif", 1620, 262, "foundry", "Foundry model", val="gpt-5-mini", sub="sees placeholders only", w=160,
           props=[("Account", f"aif-aiplz-<env>-eus2-{SFX}"), ("Models", ", ".join(m for m, _, _, _ in DEV["models"])),
                  ("Receives", ex["masked"]), ("Answers", ex["answer_masked"]),
                  ("Proven by", "T1: the private path works end to end; T11: the values come back restored")])

    # ---------------------------------------------------------------- the request and the answer; their text changes at layer 4
    xm = 1001  # the middle of layer 4: masking on the way in, restoring on the way out
    d.flow("h-req-a", [(176, REQ_Y), (xm, REQ_Y)], "data", label=ex["prompt"], lx=516, ly=REQ_Y - 6, speed=90,
           props=[("Text", ex["prompt"]), ("Path", "app → network → gateway key, token, allow-list and binding → limits → the PII step"),
                  ("Headers", "Authorization: Bearer <managed identity token>; api-key: <its gateway key>; traceparent (W3C)")])
    d.flow("h-req-b", [(xm, REQ_Y), (1620, REQ_Y)], "data", label=ex["masked"], lx=1383, ly=REQ_Y - 6, speed=90,
           props=[("Text", ex["masked"] + ", after a system message about the placeholders"),
                  ("Path", "the PII step → content safety → the gateway key removed → APIM's own identity → Foundry private "
                           "endpoint → gpt-5-mini"),
                  ("Credentials", "APIM's own token for the model; neither the caller's token nor its key")])
    d.flow("h-ans-b", [(1620, ANS_Y), (xm, ANS_Y)], "data", label=ex["answer_masked"], lx=1383, ly=ANS_Y + 16, speed=90,
           props=[("Text", ex["answer_masked"]), ("Path", "gpt-5-mini → APIM → the completion trace → the restore")])
    d.flow("h-ans-a", [(xm, ANS_Y), (176, ANS_Y)], "data", label=ex["answer"], lx=516, ly=ANS_Y + 16, speed=90,
           props=[("Text", ex["answer"]), ("Path", "the restore → headers stripped → back to the app"),
                  ("Test", "T11: the three values back, no placeholder left")])

    # ---------------------------------------------------------------- who each layer stops
    d.text(20, 392, "Who each layer stops", "t-cap")
    d.text(20, 406, "and the test that proves it", "t-small")
    for sid, li, x, w, label, val, tid in STOPPED:
        props = [("Stopped by", LAYERS[li][1])]
        if tid:
            t = TEST[tid]
            props += [("Test", f"{tid} — {t[1]}"), ("How", t[2]), ("Expected", t[3])]
        elif sid == "h-s-pii":
            props += [("Refusals", "503 pii_check_unavailable (Language unreachable, in error or partial: fail closed) · "
                                   "413 pii_check_too_large · 400 streaming_not_supported (anonymize mode) · 403 pii_blocked (block mode)"),
                      ("Why", "an unchecked prompt never reaches the model or the logs")]
        else:
            props += [("Why", "no key to the models exists: APIM calls them with its own identity, Foundry key access is off "
                              "and Azure Policy denies AI Services keys (ADR-008, ADR-036); the caller's gateway key is removed "
                              "before the backend call (ADR-053)")]
        d.node(sid, x, 372, "internet" if sid == "h-s-inet" else "alert" if sid == "h-s-pii" else "user", label, val=val, w=w,
               kind="Stopped", props=props)
        d.flow(f"{sid}-f", [(x + w / 2, 372), (x + w / 2, L_Y + L_H)], "blocked", static=True,
               props=props[1:3] if len(props) > 2 else [("Threat", label)])

    # ---------------------------------------------------------------- the central workspace: masked traces only
    d.container("h-ws", 856, 464, 738, 128, "zone", "Central workspace", icon="loganalytics",
                props=[("App Insights", f"{_env(DEV['appi'])}: workspace-based, local authentication off"),
                       ("Workspace", f"{_env(DEV['law'])} in {_env(DEV['rg_mon'])}, 30 days"),
                       ("Readers", "Security (Reader on the subscription, Log Analytics Reader on the monitoring resource groups) and "
                                   "platform engineers (Reader on the subscription)"),
                       ("No read", "FinOps, gateway operators and workload teams"), ("Page", "10 · Observability & FinOps")])
    ws = [("h-ws-p", 868, 510, "appinsights", "Prompt trace (masked)", "[[PERSON_1]], MRN [[MRN_1]] …",
           [("Source", "aiplz-content, direction prompt"), ("Holds", "system: … user: " + ex["masked"]),
            ("Metadata", "app, model, deployment, operation, data_classification confidential, pii_mode anonymize, "
                         "entity_counts {MRN: 1, PERSON: 1, PHONE: 1}, content masked")]),
          ("h-ws-c", 1106, 510, "appinsights", "Completion trace (masked)", "written before the restore",
           [("Source", "aiplz-content, direction completion"), ("Holds", "choice 0 (stop): " + ex["answer_masked"]),
            ("Detect mode", "sizes only: the model saw the original text")]),
          ("h-ws-llm", 1344, 510, "lock", "GatewayLlmLogs: off", "raw bodies never logged",
           [("Why", "Microsoft does not document whether it records the body before or after the policies run, so it could "
                    "hold the original values (ADR-040)"), ("Diagnostic", "body_bytes = 0 in all four directions")]),
          ("h-ws-app", 868, 550, "containerapps", "App spans: no message text", "same operation ID",
           [("Telemetry contract", "telemetry_env from the landing zone template (ADR-049)"),
            ("Trace context", "W3C traceparent on every gateway call: one transaction per question"),
            ("Never", "questions, answers, prompts, completions: inside the app the text is the original")]),
          ("h-ws-who", 1106, 550, "group", "Read by Security + platform", "engineers · 30 days",
           [("Security", "Reader on the subscription, Log Analytics Reader on the monitoring resource groups"),
            ("Platform engineers", "Reader on the subscription"), ("No read there", "FinOps, gateway operators, workload teams")]),
          ("h-ws-gap", 1344, 550, "alert", "Gap: pipeline identities", "with Reader can query",
           [("Who", "the agent plan and apply identities, the platform plan and gateway-config identities (Reader on the "
                    "monitoring resource group or the subscription)"), ("Mitigation", "they run reviewed pipeline code only"),
            ("Production", "a dedicated table or workspace with table-level RBAC; custom roles that cannot query data (ADR-049)")])]
    # The header's values sit right of the two trace flows, which enter the workspace at x 1040 and 1120.
    d.text(1140, 484, f"{_env(DEV['appi'])} → {_env(DEV['law'])}", "t-val")
    d.text(1140, 498, "30 days · masked text only · ADR-049", "t-small")
    for wid, x, y, icon, label, val, props in ws:
        d.row(wid, x, y, icon, label, val=val, w=230 if x < 1344 else 238, kind="Trace" if wid in ("h-ws-p", "h-ws-c") else "Control",
              props=props)
    d.flow("h-t-prompt", [(1040, L_Y + L_H - 72), (1040, 510)], "log", speed=50,
           props=[("From", "the PII step, after masking"), ("To", "App Insights traces → the central workspace"), ("Holds", ex["masked"])])
    d.flow("h-t-comp", [(1120, L_Y + L_H - 72), (1120, 510)], "log", speed=50,
           props=[("From", "aiplz-pii-restore, before restoring"), ("To", "App Insights traces → the central workspace"),
                  ("Holds", ex["answer_masked"])])

    # ---------------------------------------------------------------- across every layer
    d.container("h-err", 20, 464, 816, 128, "plain", "One error shape for every refusal (ADR-040)", icon="doc",
                val='{"error": {"code", "message"}} · no backend detail',
                props=[("Shape", '{"error": {"code": "...", "message": "..."}}, no backend detail'),
                       ("Codes", " · ".join(f"{st} {code}" for st, code, *_ in ERRORS)),
                       ("Logs", "metadata and the masked copy only: body_bytes = 0, no Authorization header, the gateway key "
                                "masked, GatewayLlmLogs off (page 10)"),
                       ("Confirm on your first build", "APIM's own key refusals reach on-error and get this shape (ADR-053)"),
                       ("Code", "policies/fragments/aiplz-errors.xml + aiplz-strip-headers.xml; the PII step answers its own codes")])
    d.lines(32, 516, ["Who calls: 401 subscription_key_missing · 401 subscription_key_invalid · 401 unauthorized · 403 caller_not_onboarded",
                      "403 subscription_mismatch · 403 model_not_allowed · 429 token_limit (Retry-After) · 403 token_quota",
                      "PII step: 400 streaming_not_supported · 403 pii_blocked · 413 pii_check_too_large · 503 pii_check_unavailable",
                      "403 private_access_only · 403 content_blocked · 503 content_safety_unavailable · 5xx gateway_error",
                      "Logs: metadata and the masked copy only; body_bytes = 0, no Authorization header, the gateway key masked"],
            "t-small", gap=15)
    d.container("h-keyless", 20, 612, 1540, 92, "zone", "One secret per agent, its gateway key · every identity keyless towards Azure",
                icon="lock",
                props=[("Decisions", "ADR-008 (apps, amended by ADR-053), ADR-022 (pipelines), ADR-026 and ADR-030 (rights), "
                                     "ADR-053 (the gateway key)"),
                       ("Keyless", "no identity holds a client secret or a certificate: managed identities and federation"),
                       ("The one secret", "each agent's gateway key: a container agent's in its landing zone's Key Vault, a "
                                          "Foundry project's in its gateway connection"),
                       ("Page", "06 · Identity & access")])
    keyless = [
        ("h-k-app", "uami", "Agents: managed identity tokens", "keyless towards Azure (ADR-008)",
         [("Agent", "id-agent-sta-asst-<env>-eus2 asks for api://app-aigw-<env>/.default"),
          ("Credentials", "none of its own: no client secret, no certificate"), ("Decision", "ADR-008")]),
        ("h-k-gwkey", "keyvault", "One secret: the gateway key", "private Key Vault · 60-day rotation",
         [("Secret", "aiplz-gateway-key-<app> in the landing zone's Key Vault, e.g. aiplz-gateway-key-staff-assistant in "
                     f"{DEV['key_vault']}"),
          ("Written by", "the agent's onboarding state, over the ARM management plane, with a write-only body; the key is "
                         "read by an ephemeral listSecrets"),
          ("Never in", "Terraform state, a plan, an output, a pipeline log, the gateway's diagnostics or a smoke report"),
          ("Read by", "the agent's own identity only (Key Vault Secrets User on that one secret), through the private endpoint"),
          ("Rotation", "regenerated every 60 days or when key_generation is raised; the secret expires 90 days after its "
                       "rotation; the agent re-reads it after one 401 subscription_key_invalid"),
          ("Foundry projects", "the key travels in the project's gateway connection aiplz-gateway, as the api-key custom header"),
          ("Confirm on your first build", "the management-plane write works on a vault with public access off, from a hosted agent"),
          ("Decision", "ADR-053")]),
        ("h-k-pipe", "pipeline", "Pipelines: identity federation", "12 identities, no secrets",
         [("Connections", "service connections federated to user-assigned identities"), ("Decision", "ADR-022")]),
        ("h-k-plan", "rg", "Plan reads, apply writes", "own resource groups and state only",
         [("Plan identities", f"Reader + {PLAN_READER[0]}"), ("Apply identities", "Contributor in their own resource groups"), ("Decision", "ADR-030")]),
        ("h-k-abac", "policy", "ABAC: assign only listed roles", "RBAC Administrator with a condition",
         [(i, f"{scope}: {', '.join(roles)}") for i, scope, roles in DELEGATION]
         + [("id-aiplz-gwcfg-apply-<env>", "each workload's resource group: Key Vault Secrets User only (ADR-053)"),
            ("Decision", "ADR-026")]),
    ]
    for i, (kid, icon, label, val, props) in enumerate(keyless):
        d.row(kid, 32 + i * 305, 654, icon, label, val=val, w=297, kind="Identity control", props=props)
    d.container("h-policy", 20, 720, 1540, 104, "plain", f"Azure Policy on {SUB['name']} · governance stack (ADR-036)", icon="policy",
                val="seven assignments (four below) · models only behind the gateway, new Foundry only",
                props=[("Stack", "aiplz-platform stacks/governance (shared state; lab-down never touches it)"),
                       ("Assignments", ", ".join(GOV_POLICIES_NAMES)), ("Also", SHARED["budget"])])
    for i, (aid, dn, did, defn, eff, tid) in enumerate(GOV_POLICIES[:4]):  # the other three: the table under the diagram
        d.row(f"h-p{i + 1}", 32 + i * 382, 770, "policy", aid, val=GOV_SHORT[aid], w=372, kind="Policy assignment",
              props=[("Assignment", aid), ("Display name", dn), ("Built-in definition", f"{defn} ({did})"), ("Effect", eff)]
              + ([("Test", tid)] if tid else []))
    d.container("h-comp", 1576, 612, 204, 212, "warn", "Lab compromises", icon="exemption",
                props=[(a, f"lab: {b} · production: {c_}") for a, b, c_ in COMPROMISES] + [("Decision", "ADR-013")])
    d.lines(1588, 652, ["Public state and registry", "Microsoft-hosted agents", "No AMPLS, no firewall",
                        "Service tags for egress", "Global Standard chat", "Content traces in the", "shared workspace",
                        "Gateway keys written over", "the management plane",
                        "None is on the AI request", "path; each has its production", "alternative (listed below)."],
            "t-small", gap=13)

    # ---------------------------------------------------------------- callouts: what the text looks like at each step
    d.callout("h-c-req", 20, 92, 156, 1, ["Each layer can stop", "a call on its own"], kind="data")
    d.callout("h-c-who", 30, 472, 620, 2, ["Badge + door code: the token says who calls, the key which door is theirs",
                                            "APIM checks the key first; the app's fragment checks that both belong to the same app"],
              kind="data")
    m = {k: v for k, v, _ in ex["map"]}
    d.callout("h-c-det", 30, 472, 620, 4, [f"Language: {m['PERSON_1']} (Person), {m['PHONE_1']} (PhoneNumber)",
                                            f"the MRN pattern: {m['MRN_1']} · confidence {PII['confidence']} or more · else 503, fail closed"], kind="data")
    d.callout("h-c-mask", 30, 472, 620, 5, [" · ".join(f"{v} → [[{k}]]" for k, v, _ in ex["map"]),
                                             "the map: this request's variable pii-mapping only, never logged or stored"], kind="data")
    d.callout("h-c-logp", 30, 472, 620, 6, ["prompt trace: user: " + ex["masked"],
                                             "source aiplz-content · direction prompt · entity_counts MRN 1, PERSON 1, PHONE 1"], kind="data")
    d.callout("h-c-res", 30, 472, 620, 9, [" · ".join(f"[[{k}]] → {v}" for k, v, _ in ex["map"]),
                                            "in choices[].message.content only, after the completion trace"], kind="data")
    d.callout("h-c-t11", 30, 472, 620, 10, [f"T11: 200 with {ex['answer']}; no placeholder left",
                                             "t11_pii_logs.py: placeholders in the traces, no original value"], kind="data")

    steps = [
        {"title": "One request, six layers: the network",
         "text": f"The staff assistant sends T11's synthetic text, “{ex['prompt']}”, to the model. It crosses six layers and "
                 "each can stop it on its own, so one mistake in one layer does not open the path. First the network: the app "
                 "has no public ingress and its NSG lets it out only to the gateway and its own Key Vault; /openai answers only "
                 "the private network: from the internet a call gets 401 without a gateway key, 403 with one (T2, T9); "
                 "Foundry's DNS zones are linked to the hub only, so an app cannot skip the gateway (T8).",
         "focus": ["h-app", "h-aif", "h-c-req", "h-net", "h-s-inet", "h-s-skip"], "flows": ["h-req-a", "h-s-inet-f", "h-s-skip-f"]},
        {"title": "Who calls: a token and a key of the same app",
         "text": "Two credentials, like a staff badge and a door code. The app reads its gateway key from its landing zone's "
                 "private Key Vault and sends it with its Entra token. APIM checks the key before any policy: none → 401 "
                 "subscription_key_missing (T14). Policy 1 checks the token, else 401: a key alone is not enough (T3). Policy 2 "
                 "matches the token's object ID in the app's fragment, else 403 caller_not_onboarded: the probe identity "
                 "brings the agent's key and still fails (T4). Then the key must be the app's own, else 403 "
                 "subscription_mismatch. The token is deleted here, the key before the backend call.",
         "focus": ["h-gw", "h-who", "h-kv", "h-app", "h-c-who", "h-s-nokey", "h-s-notok", "h-s-probe"],
         "flows": ["h-f-kv", "h-req-a", "h-s-nokey-f", "h-s-notok-f", "h-s-probe-f"]},
        {"title": "How much",
         "text": f"Inside the app's fragment: a model not in its list gets 403 model_not_allowed; llm-token-limit counts the app's "
                 f"tokens: over {TPM_LIMIT:,} a minute (dev) → 429 token_limit with Retry-After (T5); the monthly {MONTH_LIMIT:,} "
                 "used up → 403 token_quota. It sits in each app's fragment, so it runs just before the PII step, and it counts "
                 "the model's reported usage: the masked request.",
         "focus": ["h-gw", "h-much", "h-s-loop"], "flows": ["h-req-a", "h-s-loop-f"]},
        {"title": "Detect personal data",
         "text": "The PII step sends the message text, not the whole body, to Azure AI Language on the Foundry account, with "
                 "APIM's managed identity over the same private endpoint (explicit categories, logging opted out). It finds "
                 f"{m['PERSON_1']} (Person) and {m['PHONE_1']} (PhoneNumber) at a confidence of {PII['confidence']} or more. "
                 f"Language has no category for record numbers, so a pattern finds the number after “MRN”: {m['MRN_1']}. If "
                 "Language cannot answer, the request is refused with 503 pii_check_unavailable: it fails closed.",
         "focus": ["h-pii", "h-pii-det", "h-s-pii", "h-c-det"], "flows": ["h-req-a", "h-s-pii-f"]},
        {"title": "Mask into [[LABEL_n]]",
         "text": "Each distinct value becomes a placeholder, numbered per label: " + ", ".join(f"{v} → [[{k}]]" for k, v, _ in ex["map"])
                 + ". Only the message text is rewritten (as JSON, whole words, longest value first), and a system message "
                 "tells the model to keep every placeholder exactly and never guess its value. The map from placeholder to "
                 "value lives in this request's variable only: never logged, never stored.",
         "focus": ["h-pii", "h-pii-mask", "h-c-mask"], "flows": ["h-req-b"]},
        {"title": "The masked prompt is logged",
         "text": "The trace policy writes the masked prompt to the platform App Insights, which keeps its data in the central "
                 "workspace: source aiplz-content, direction prompt, with the app, model, operation and the entity counts, at "
                 f"most {PII['log_max']}. No original value, no map. An app with log_content: false logs sizes and counts only. "
                 "Security and platform engineers read it, for 30 days.",
         "focus": ["h-pii-log", "h-ws", "h-ws-p", "h-ws-who", "h-c-logp"], "flows": ["h-t-prompt"]},
        {"title": "The model sees only placeholders",
         "text": "Content safety checks the masked text (Prompt Shields and harm categories: blocked → 403, T6; no answer → 503). "
                 "The caller's gateway key is removed (header and query parameter); then APIM calls the model with its own "
                 "managed identity over the Foundry private endpoint: no key to the models exists. "
                 f"gpt-5-mini receives “{ex['masked']}” and answers with the placeholders: “{ex['answer_masked']}”.",
         "focus": ["h-ask", "h-key", "h-aif", "h-s-inj", "h-s-key"], "flows": ["h-req-b", "h-s-inj-f", "h-s-key-f"]},
        {"title": "The masked completion is logged",
         "text": "On the way back the completion is traced first, as the model wrote it, placeholders included (source "
                 "aiplz-content, direction completion). It carries the same operation ID as the prompt trace, so App Insights "
                 "shows both in one transaction with the app's own spans, which hold no message text. GatewayLlmLogs stays off: "
                 "it could hold the original body.",
         "focus": ["h-pii-log", "h-ws", "h-ws-c", "h-ws-app", "h-ws-llm"], "flows": ["h-ans-b", "h-t-comp"]},
        {"title": "Restore",
         "text": "aiplz-pii-restore swaps each placeholder in choices[].message.content back for its value from the map; "
                 "[[ PERSON_1 ]] with spaces is accepted and a placeholder this request did not create stays as it is. It needs "
                 "no service call. The same happens inside the tool calls the model asks for, so an agent's tools run with "
                 "the real values (ADR-050); a streamed answer cannot be restored, so anonymize mode refuses \"stream\": true "
                 "with 400.",
         "focus": ["h-pii", "h-pii-res", "h-c-res"], "flows": ["h-ans-b"]},
        {"title": "The app gets its real values (T11)",
         "text": f"The answer leaves the gateway as “{ex['answer']}” and goes back to the app, which never sees a placeholder. "
                 "T11 proves both halves: the smoke job expects the three values back with no placeholder left, and "
                 "t11_pii_logs.py reads that operation's traces in App Insights: placeholders present, originals absent.",
         "focus": ["h-app", "h-pii-res", "h-ws-p", "h-ws-c", "h-c-t11"], "flows": ["h-ans-a"]},
        {"title": "Across every layer: errors, identities, one secret",
         "text": 'Every refusal answers {"error": {"code", "message"}} with no backend detail (ADR-040), the key refusals and '
                 "the PII step's 400, 403, 413 and 503 included. Every identity is keyless towards Azure: agents use managed "
                 "identity tokens, pipelines use workload identity federation. Each agent holds one secret, its gateway key, in "
                 "its landing zone's private Key Vault: written over the management plane, readable by the agent's identity only, "
                 "regenerated every 60 days, never in Terraform state or a log (ADR-053). Plan identities only read, apply "
                 "identities write only in their own resource groups, and the only delegation right is RBAC Administrator with "
                 "an ABAC condition (ADR-026, ADR-030).",
         "focus": ["h-err", "h-keyless", "h-k-app", "h-k-gwkey", "h-k-pipe", "h-k-plan", "h-k-abac", "h-kv"]},
        {"title": "Azure Policy and lab compromises",
         "text": "Seven policy assignments on the subscription: deny public AI Services accounts (T10), deny AI Services keys, allow "
                 "only East US 2, audit APIM private link, and keep models behind the gateway: no model deployment and no AI "
                 "account other than a Foundry resource outside the platform's AI services resource groups, no Azure Machine "
                 "Learning workspace (T10, ADR-050). No built-in policy can deny a public APIM gateway, so T9 checks it. "
                 "Every shortcut taken for cost or simplicity is written down with its production alternative (ADR-013), "
                 "content traces in the shared workspace included.",
         "focus": ["h-policy", "h-p1", "h-p2", "h-p3", "h-p4", "h-comp"]},
    ]
    return d, steps


def _fig_gateway_key():
    """The gateway key in one picture (ADR-053): onboarding creates and writes it, the agent reads it, the gateway checks
    key, token, caller and binding in that order, and the model sees neither the caller's key nor its token."""
    d = D(1500, 305)
    d.text(20, 26, "The gateway key · a staff badge (token) and a door code (key) of the same caller · dev shown", "t-cap")
    d.node("gk-gwcfg", 20, 60, "pipeline", "Onboarding state (gateway-config)", val="product + subscription aiplz-<app>",
           sub="regenerates the key every 60 days", w=250, kind="Terraform state",
           props=[("State", "one per onboarding file (ADR-037)"),
                  ("Creates", "APIM product aiplz-<app> (subscription required, linked to the API of the agent's kind only) and "
                              "subscription aiplz-<app>: its primary key is the gateway key"),
                  ("Rotation", "every 60 days, or when key_generation is raised in the onboarding file"),
                  ("Rights", "API Management Service Contributor on the gateway; aiplz Gateway Key Writer on each workload's "
                             "resource group (bootstrap)")])
    d.node("gk-vault", 20, 180, "keyvault", "Landing zone Key Vault", val="aiplz-gateway-key-<app>",
           sub="private endpoint · own identity reads", w=250, kind="Key Vault",
           props=[("dev", f"{DEV['key_vault']}, private endpoint {DEV['key_vault_pe']}"),
                  ("prod", f"{PROD['key_vault']}, private endpoint {PROD['key_vault_pe']}"),
                  ("Settings", "Standard, RBAC authorisation, public network access off, purge protection on, firewall Deny"),
                  ("Reader", "the agent's own identity: Key Vault Secrets User on its own secret only"),
                  ("Expiry", "90 days after the key's rotation")])
    d.node("gk-app", 340, 180, "containerapps", "Staff assistant", val="token + gateway key", sub="reads the key at run time",
           w=200, props=[("Setting", "GATEWAY_KEY_SECRET_URI: the secret's versionless URI, never the key"),
                         ("Sends", "Authorization: its managed identity token; api-key: its gateway key"),
                         ("After a rotation", "one 401 subscription_key_invalid, one more read of the secret, a retry")])
    d.container("gk-gw", 610, 60, 560, 220, "zone", "AI gateway: four checks in order", icon="apim",
                val="a call passes only when all four pass", props=[("Code", "aiplz-gateway-config policies/ (page 05)")])
    checks = [
        ("gk-c1", "keyvault", "Key: APIM itself, before any policy",
         "none → 401 subscription_key_missing · wrong → 401 subscription_key_invalid", "T14"),
        ("gk-c2", "entra", "Token: validate-azure-ad-token", "none or not for our gateway app → 401 unauthorized", "T3"),
        ("gk-c3", "group", "Caller: object ID in app-<app>", "not onboarded → 403 caller_not_onboarded", "T4"),
        ("gk-c4", "lock", "Binding: the key is the app's own", "another app's key → 403 subscription_mismatch", ""),
    ]
    for i, (cid, icon, label, val, tid) in enumerate(checks):
        d.row(cid, 625, 105 + i * 42, icon, label, val=val, w=530, kind="Check",
              props=[("Check", label), ("Refusal", val)] + ([("Test", f"{tid}: {TEST[tid][2]}")] if tid else
                                                             [("Test", "offline only: the golden-file tests of the app fragment")]))
    d.node("gk-model", 1240, 143, "foundry", "Foundry model", val="APIM's own identity", sub="no caller key, no caller token",
           w=230, props=[("Credentials", "APIM's managed identity token for Cognitive Services"),
                         ("Caller's key", "removed before the backend call (header and query parameter)"),
                         ("Caller's token", "removed right after policy 1")])
    d.flow("gk-f-write", [(145, 134), (145, 180)], "mgmt", label="write (ARM)", lx=200, ly=161, speed=40,
           props=[("How", "the management plane: an azapi PUT of the secret, the value in a write-only body"),
                  ("Never", "in Terraform state, a plan, an output or a pipeline log")])
    d.flow("gk-f-regen", [(270, 97), (610, 97)], "mgmt", label="regenerate · listSecrets", lx=440, ly=90, speed=40,
           props=[("Regenerate", "APIM regeneratePrimaryKey on rotation"), ("Read", "an ephemeral listSecrets: the key stays out of state")])
    d.flow("gk-f-read", [(270, 217), (340, 217)], "id", label="read", lx=305, ly=210, speed=40,
           props=[("Who", "the agent's identity, through the private endpoint"), ("When", "at start and after a rotation")])
    d.flow("gk-f-call", [(540, 217), (610, 217)], "data", label="token + key", lx=575, ly=210, speed=60,
           props=[("Headers", "Authorization and api-key"), ("Path", "private, through the gateway's private endpoint")])
    d.flow("gk-f-model", [(1170, 180), (1240, 180)], "data", label="key removed", lx=1205, ly=173, speed=60,
           props=[("Path", "VNet integration → Foundry private endpoint"), ("Auth", "APIM's own identity")])
    d.text(20, 296, "The badge says who you are, the code which door is yours: the gateway opens only when both are valid and "
                    "belong to the same caller. A key alone, a token alone or a mixed pair opens nothing.", "t-small")
    return figure(d, f"The gateway key ({adr(53)}): written by onboarding, read by the agent, checked with its token, never "
                     "sent to the model. Hover anything for its values.", "The gateway key")


def p11():
    s = []
    threats = [
        ("An app calls the model directly and skips the gateway (no limits, no safety, no metrics)",
         f"Foundry's private DNS zones are linked to hub VNets only, so apps cannot resolve its private address; Foundry public network access is off ({adr(14)})",
         test_link("T8")),
        ("A gateway key or a token is stolen",
         f"One without the other opens nothing: every call needs the agent's token and its own {term('gateway key')}, and the "
         f"app's fragment checks that both belong to the same app ({term('key binding')}, 403 subscription_mismatch). The key "
         f"lives only in its landing zone's private {term('Key Vault')}, readable by the agent's identity only, regenerated every "
         f"60 days and masked in the gateway's diagnostics; the token is deleted at the gateway after the check ({adr(8)}, "
         f"{adr(53)}). The models have no key at all: APIM uses its own identity and Azure Policy denies AI Services keys ({adr(36)})",
         ", ".join(test_link(t) for t in ("T3", "T4", "T14"))),
        ("An identity that was never onboarded calls the gateway",
         f"The caller registry checks the token's object ID against one fragment per onboarded app, even when the call brings a "
         f"valid key; onboarding is a reviewed pull request ({pg('08')})", test_link("T4")),
        ("Runaway cost: a loop or a busy app burns tokens",
         f"llm-token-limit per app (tokens per minute + monthly quota); subscription budget with alerts; gateways up only on demand, nightly lab-down of both environments ({adr(21)})",
         test_link("T5")),
        ("Prompt injection or jailbreak", f"llm-content-safety with {term('Prompt Shields')} before the model, on the masked text ({adr(18)})", test_link("T6")),
        ("Personal data in a prompt reaches the model, or the logs",
         f"the gateway's PII step masks it before content safety and the model, logs only the masked text and restores the values "
         f"for the app; it fails closed; GatewayLlmLogs stays off and the app's spans hold no message text ({adr(48)}, {adr(49)})",
         test_link("T11")),
        ("The gateway or the models are exposed to the internet",
         f"both gateways (dev and prod): inbound private endpoint, public access kept by the second apply only for the Foundry "
         f"entrance ({adr(35)}, {adr(50)}); from the internet a call without a gateway key gets 401 on both entrances, and "
         f"/openai refuses it with 403 even with a key; Foundry private endpoint; Azure Policy denies a public AI Services "
         f"account ({adr(36)})",
         ", ".join(test_link(t) for t in ("T2", "T9", "T10"))),
        ("A pipeline change or a stolen pipeline identity widens its own rights",
         f"apply identities may assign only listed roles (ABAC conditions; in a workload's resource group gateway-config's "
         f"may hand out Key Vault Secrets User only, {adr(53)}); prod apply connections work only from main; each pipeline may "
         f"use only its own connections ({adr(28)}, {adr(30)})",
         "—"),
    ]
    s.append(("threats", "Threat model", f"""
<p class="lead">Eight things that can go wrong on an AI platform, the control against each, and the test that proves the
control works where one exists.</p>
{table(["Threat", "Control", "Test"], threats)}
<p>The diagram above draws the same controls as layers along the request path, with what each one stops.</p>"""))

    ex = PII_EXAMPLE
    views = table(["Where", "The text", "Who sees it"], [
        ("At the app", c(ex["prompt"]), "the app only"),
        ("After the PII step", c(ex["masked"]), "content safety, the model and the prompt trace"),
        ("The model's answer", c(ex["answer_masked"]), "the gateway and the completion trace"),
        ("Back at the app", c(ex["answer"]), "the app only"),
    ])
    pii_steps = table(["#", "What happens", "Where in the code"], [
        ("1", "the token, the caller registry, the app's model list and token limit (layers 2 and 3)", c("aiplz-validate-token") + ", " + c("app-<app>")),
        ("2", "detect: the message text goes to the app's detector with APIM's identity, Azure AI Language (" + E(PII["api"])
              + ") or, where switched on, the de-identification service, plus the MRN pattern " + c(PII["mrn_pattern"])
              + "; no answer → 503", c("aiplz-pii-anonymize")),
        ("3", "mask: each distinct value → " + term("placeholder") + " " + c("[[LABEL_n]]") + "; the map stays in the request's "
              "variable " + c("pii-mapping") + "; a system message about the placeholders is added", c("aiplz-pii-anonymize")),
        ("4", "trace the masked prompt (" + c("aiplz-content") + ", direction prompt)", c("aiplz-pii-anonymize")),
        ("5", "content safety, then the model: both read the masked text only", c("aiplz-content-safety") + ", the backend"),
        ("6", "trace the completion as the model wrote it (direction completion)", c("aiplz-pii-restore")),
        ("7", term("restore") + ": placeholders in " + c("choices[].message.content") + " → the app's values", c("aiplz-pii-restore")),
    ])
    cats = table(["Found by", "Placeholder"], [(E(cat), c(f"[[{lab}_n]]")) for cat, lab in PII["labels"]])
    modes = table(["<code>pii_mode</code>", "What it does"], [(c(m), E(w)) for m, w in PII["modes"]])
    detectors = table(["", "<code>language</code> (default)", "<code>deid</code> (option)"],
                      [(head, E(PII["detectors"][0][i]), E(PII["detectors"][1][i]))
                       for i, head in enumerate(["", "Service", "Call", "Finds", "APIM's role", "Cost", "In the lab"]) if i > 0])
    classes = table(["<code>data_classification</code>", "Meant for", "Default <code>pii_mode</code>", "Also allowed"],
                    [(" or ".join(c(x.strip()) for x in cls.split(",")), E(meant), c(dflt), ", ".join(c(x.strip()) for x in also.split(",")))
                     for cls, meant, dflt, also in PII["classes"]])
    pii_errors = table(["Status", "Code", "When"], [(st, c(code), E(by.split(" · ", 1)[1])) for st, code, _, by, _ in ERRORS
                                                     if by.startswith("PII step")])
    s.append(("privacy", "Personal data (PII/PHI)", f"""
<p class="lead">The core fact: <b>the model and the logs see {c("[[PERSON_1]]")}; only the app sees “Jordan Avery”.</b> Like a
cloakroom ticket: the gateway keeps the coat (the value) for the length of one request, hands the model the ticket, and swaps
them back on the way out ({adr(48)}).</p>
<p>Every agent calls the models through the gateway, so the gateway is the one place where one control covers all of them.
Hospital staff will type names, phone numbers and record numbers; the model does not need them to answer, and the platform
wants prompts and completions in its traces, which it can only keep when they hold no {term('PHI')}. The lab uses synthetic
values only: the ones of {test_link('T11')}.</p>
<h3 id="pii-views">One request, four views</h3>
{views}
<h3 id="pii-steps">Step by step</h3>
{pii_steps}
<p>It runs for chat completions and embeddings (embeddings get steps 2–4; their answers are vectors, nothing to restore).</p>
<h3 id="pii-detect">What is detected</h3>
<p>Azure AI Language PII detection on the existing Foundry account (domain <code>none</code>, explicit categories,
<code>loggingOptOut: true</code>, confidence at least {PII['confidence']}), called with APIM's managed identity, which already
holds Cognitive Services User on the account for content safety: no new role. Not the <code>phi</code> domain: it leaves out
Person and the social security number. Age and Date carry clinical meaning, so an app opts in to them. Language has no category
for a hospital's {term('MRN', 'record number')}, so the gateway finds the number after “MRN” itself. A value Language reports in
another category is still masked, as <code>[[PII_n]]</code>.</p>
{cats}
<h3 id="pii-detectors">Two detectors: Language (default) or de-identification (option)</h3>
<p>Only the question “where is the personal data?” changes; masking, restore, traces and errors are the same. Each app
chooses with <code>data_protection.detector</code> in its onboarding file ({pg('08')}). Clinical apps that send patient
data (<code>highly_confidential</code>) should use <code>deid</code> where it exists: CI and the onboarding stack warn when
they mask with Language instead ({adr(48)}).</p>
{detectors}
<p>De-identification limits: {E(PII["deid_limits"])}. In the platform it is private like Foundry: public access off, a
private endpoint in snet-pe behind its own ASG (nsg-pe rule 120, the gateway only), its private DNS zone linked to the
hub only, and the gateway's identity holds DeID Realtime Data User. Switching it on is a short, optional step:
{pg('12', '12 · switch on de-identification', 'deid')}.</p>
<h3 id="pii-modes">Per app: the data classification decides the mode</h3>
<p>Controls follow the data. Each onboarding file declares how sensitive the app's data is, its
{term("Data classification", "data classification")} in Microsoft Purview's label names, and the gateway derives the mode from
it ({pg('08', '08 · the onboarding file', 'classification')}). The Cloud Adoption Framework asks for AI data to be governed by its
sensitivity; AI Citadel's access contracts make masking an opt-in per use case. Here protection is the default: an app sends
personal data unmasked only by declaring data that needs it, which Security reviews.</p>
{classes}
<p>{c("detect")} {E(PII["detect_rule"].split(" ", 1)[1])}. A <code>pii_mode</code> outside the table is refused three
times: by the schema, by <code>check_onboarding.py</code> (with the allowed modes in the message) and by the onboarding stack.
The staff assistant is <code>confidential</code>, so it gets <code>anonymize</code>. What each mode does:</p>
{modes}
{pii_errors}
<h3 id="pii-logs">What is logged, and who can read it</h3>
<ul>
<li>The masked prompt and the masked completion, as two {term('Content trace', 'content traces')} per chat call (source
<code>aiplz-content</code>), at most {PII['log_max']} each, with the app, model, deployment, operation, data classification,
mode and entity counts; the metric <code>PII Entities</code> counts per app, label, mode and classification.
<code>log_content: false</code> keeps sizes and counts only; detect mode logs the completion as sizes only (the model saw the
original text); off mode logs sizes only.</li>
<li>Never: the original values, the map, a raw body (<code>body_bytes = 0</code>), APIM's LLM message logging
(<code>GatewayLlmLogs</code> stays off, {adr(40)}).</li>
<li>Where: the platform App Insights, workspace-based, so the central workspace; 30 days; read by Security and platform
engineers. The pipeline identities with Reader there can technically query too, a gap with a production fix ({adr(49)},
{pg('10', '10 · Observability', 'traces')}).</li>
<li>Every agent is traced by default by the landing zone template, and the app's own spans hold no message text
({pg('07')}).</li>
</ul>
<h3 id="pii-tools">Agent tool calls, for every app</h3>
<p>An agent's history carries more than the user's words: the tools' results (messages with the role <code>tool</code>) and the
assistant's tool calls, whose arguments are JSON text, for example <code>{{"patient_mrn": "4471923"}}</code>. The PII step masks
both ({adr(48)}, {adr(50)}): tool results like any message, and each string value inside the arguments with its key as context
(<code>patient mrn: 4471923</code>, so the record-number pattern sees what the value is), written back as valid JSON. On the way
out the restore puts the values back into the answer's content <b>and</b> into the arguments of the tool calls the model asks
for, so the tools run with the real values, and the traces show <code>[tool call &lt;name&gt;: &lt;masked arguments&gt;]</code>.
It is the same for the staff assistant and for Foundry prompt agents.</p>
<h3 id="pii-limits">Limits, said plainly</h3>
<ul>
<li><b>Streaming</b>: refused in anonymize mode (400 <code>streaming_not_supported</code>); a streamed answer cannot be restored token by token.</li>
<li><b>Size</b>: {E(PII['documents'])} of message text; more is refused (413), never truncated, so apps must trim their history.</li>
<li><b>Placeholder fidelity</b>: the model may reword, merge or drop a placeholder; an unknown one stays as it is. A value is
replaced wherever it appears as a whole word (a detected age 45 also masks “45 mg”). Numbering restarts with every request.</li>
<li><b>Detector coverage</b>: a name Language misses, or a record number written without “MRN”, reaches the model and the traces.
That is why the traces are treated as sensitive: two groups, 30 days.</li>
<li><b>Tool calls</b>: a date-time inside tool-call arguments is read as a date and is not masked (Date is opt-in anyway); long
agent histories with tool results reach the size limit sooner.</li>
<li><b>Cost</b>: one Language call per chat or embeddings request (one text record per 1,000 characters) and some latency; a
Language outage stops model traffic for apps that have detection on.</li>
</ul>
<h3 id="pii-confirm">Not yet confirmed on a deployment</h3>
<p>Language's analyze-text answers APIM's identity over the private endpoint ({test_link('T11')}); the api-version accepts the
category names, Age and Date included; the trace policy's output reaches App Insights traces on Standard v2. Check them on
your first build.</p>
{labprod([
    ("Detection", "Azure AI Language PII (common categories) plus an MRN pattern, on the existing Foundry account; the "
                  "de-identification detector is in the code, off (deid_enabled = false)",
     "Azure Health Data Services de-identification (HIPAA Safe Harbor's 18 identifiers) for clinical apps, Language for the rest"),
    ("Content traces", "the shared platform workspace; Security, platform engineers and Reader pipeline identities",
     "a dedicated table or workspace with table-level RBAC (Security only); pipeline identities that cannot query data"),
    *[(E(a), E(b), E(cc)) for a, b, cc in COMPROMISES if a == "PHI apps on Global deployments"],
])}
<p><b>Alternatives considered</b> ({adr(48)}): masking in each app (every team re-implements it, and nothing stops an app that
forgets); Presidio (a service to host, patch and scale, no managed-identity integration with APIM); the Foundry PII guardrail
(checks the output only and can annotate or block, not mask and restore).</p>"""))

    nsg_rows = [(c(n), E(dr), str(pr), E(sd), c(port), pill("done" if act == "Allow" else "blocked", act), E(why))
                for n, dr, pr, sd, port, act, why in NSG]
    nsgs = list(dict.fromkeys(n for n, *_ in NSG))
    apim_out = next(n for n in nsgs if "-apim-out-" in n)
    hub_pe = next(n for n in nsgs if n.startswith("nsg-aiplz-pe-"))
    aca = next(n for n in nsgs if "-aca-" in n)
    app_pe = next(n for n in nsgs if n.startswith("nsg-agent-") and "-pe-" in n)
    s.append(("network", "Network guardrails", f"""
<ul>
<li><b>Gateway</b>: dev and prod are built the same way. APIM Standard v2 is reached through an inbound
{term('Private endpoint', 'private endpoint')} in the hub's {c('snet-pe')}, reaches the models through outbound
{term('VNet integration', 'VNet integration')} in {c('snet-apim-out')}. Its public access stays on after the second apply
({term('Two-pass apply', 'two-pass apply')}, {adr(35)}) only for the {term('Foundry entrance')}: Foundry prompt agents call from
Microsoft's {term('managed agent inference plane')}, which no private endpoint reaches ({adr(50)}). <code>/openai</code> answers only
the private endpoint and the environment's address block (403 <code>private_access_only</code> otherwise, {test_link('T2')}).
APIM checks the {term('gateway key')} before any policy, this source rule included, so a call from the internet without a key
gets 401 <code>subscription_key_missing</code> on both entrances; with an agent's key, <code>/openai</code> still answers 403
({adr(53)}).</li>
<li><b>The trade-off, said plainly</b>: the Foundry entrance is on the internet. Entra ID (a token for our gateway app), the caller
registry (onboarded Foundry projects only), the onboarding kind and the project's own gateway key guard it, not the network; there
is no WAF or DDoS layer in the lab (an Application Gateway WAF v2 or Front Door Premium costs about $300 a month or more), and
anonymous requests still cost gateway capacity before the key check refuses them. Production puts a WAF in front of it.</li>
<li><b>Models</b>: the Foundry account is reached only through its private endpoint in the hub; public network access is
off, key authentication is off, and the account may not call out to any host (outbound access restricted; not yet
confirmed on a deployment that models and Content Safety still work with it).</li>
<li><b>App</b>: a {term('Container Apps internal environment')} — no public ingress; its subnet can only reach the gateway on 443,
its landing zone's own {c('snet-pe')} on 443, where the {term('Key Vault')} with its gateway key has its private endpoint
({adr(53)}), and the Microsoft service tags it needs.</li>
<li><b>DNS</b>: Foundry's {term('Private DNS zone', 'private zones')} are linked to the hub only; the gateway's zone is linked to the hub and
each attached landing zone VNet ({adr(14)}). So is {c('privatelink.vaultcore.azure.net')}, also in the hub: the landing zone's
attachment links it and writes its Key Vault's record ({adr(53)}).</li>
<li><b>Isolation</b>: each landing zone VNet peers only with its environment's hub, when its landing-zone file merges; landing zones never
see each other, and an agent workload's agents share one only within one owner and one side of the PHI boundary ({adr(15)}, {adr(52)}).</li>
</ul>
<h3>NSG rules</h3>
<p>Four {term('NSG', 'NSGs')} per environment, the same in dev and prod: two in the hub (aiplz-platform
{c('modules/network-hub')}) and two in the app's landing zone ({c('modules/agent-landing-zone/network.tf')}). Each allows a
few narrow paths and ends with a deny at priority 4000:</p>
<ul>
<li>{c(apim_out)} on the gateway's integration subnet: out to the Foundry private endpoint, and to the AzureKeyVault,
AzureActiveDirectory and AzureMonitor service tags on 443 (Key Vault is a Microsoft requirement for APIM v2 VNet
integration); nothing else reaches the internet.</li>
<li>{c(hub_pe)} on the hub's private-endpoint subnet: in only from the environment's /20 to the gateway's endpoint, and from
{c('snet-apim-out')} to the Foundry endpoint. Both rules target {term('Application security group', 'application security groups')}
({", ".join(c(a) for a, _ in ASGS)}) rather than addresses, because the gateway's endpoint gets a new IP at every lab-up.
NSGs apply to private endpoints only when private endpoint network policies are on, so the network module turns them on
for {c('snet-pe')}.</li>
<li>{c(aca)} on the app's subnet: out to the hub's {c('snet-pe')}, to the landing zone's own {c('snet-pe')} on 443 (rule
101, the Key Vault where each agent reads its gateway key, {adr(53)}), the service tags Container Apps requires (Entra ID,
the registries and their storage, Front Door first party, Azure Monitor), Azure DNS on 53, and inside its own subnet; in
only the load balancer's health probes.</li>
<li>{c(app_pe)} on the landing zone's private-endpoint subnet, where its Key Vault's endpoint sits: in only from
{c('snet-aca')}.</li>
</ul>
{table(["NSG", "Dir", "Priority", "From → to", "Port", "Action", "Why"], nsg_rows)}
<p><b>Default outbound access.</b> Both {c('snet-pe')} subnets have it off. {c('snet-aca')} and {c('snet-apim-out')} keep it
on: their Microsoft-required egress has no NAT gateway or firewall to leave through in the lab (a lab compromise,
{adr(13)}), so the NSG's deny at 4000 is what stops the rest of the internet (not yet confirmed on a deployment whether it
can be off).</p>
<p>No management rules for APIM itself are needed: those belong to classic APIM injected into a subnet, which is not used
here. Details, addresses and DNS records: {pg('04')}.</p>"""))

    deleg_rows = [(c(i), E(scope), ", ".join(E(r) for r in roles)) for i, scope, roles in DELEGATION]
    s.append(("identity", "Identity guardrails", f"""
<ul>
<li><b>Two credentials, one caller</b> ({adr(8)}, {adr(53)}): agents call with their {term('Managed identity', 'managed identity')}
token for the audience {c('api://app-aigw-<env>')} and their own {term('gateway key')}; the gateway checks that both belong to
the same onboarded caller. It deletes the token after checking it and the key before the backend call, and APIM calls
Foundry with its own identity: no key to the models.</li>
<li><b>One secret per agent</b> ({adr(53)}): the gateway key, in its landing zone's private {term('Key Vault')}, readable by the
agent's identity only. The identities themselves stay keyless: no client secret, no certificate.</li>
<li><b>No secrets in pipelines</b> ({adr(22)}): every {term('Service connection', 'service connection')} uses
{term('Workload identity federation', 'workload identity federation')} to a user-assigned managed identity.</li>
<li><b>Least privilege</b> ({adr(30)}): plan identities only read; apply identities write in their own resource groups and
state; the gateway operator's identity cannot touch the models; the workload team's identity only its own resource group.</li>
<li><b>People</b>: {E(TENANT['licence'])} — Security Defaults require MFA; no PIM or Conditional Access on Free.</li>
</ul>
<h3 id="gateway-key">The gateway key: a token and a key of the same app</h3>
<p>The core fact: <b>every call needs two credentials of the same onboarded caller</b>, its Entra token and its own
{term('gateway key')} ({adr(53)}). Think of a staff badge and a door code: the badge says who you are, the code which door is
yours, and the guard opens only when both are valid and belong to the same person. Microsoft says a {term('subscription key')}
on its own is not a strong form of authentication, so the key never replaces the token; the gateway checks that they belong
together (the {term('key binding')}).</p>
{_fig_gateway_key()}
{table(["Check, in order", "Where", "Refused with", "Test"], [
    ("the key belongs to a product linked to this API", "APIM itself, before any policy", "401 " + c("subscription_key_missing") + " · 401 " + c("subscription_key_invalid"), test_link("T14")),
    ("the token is for our gateway app", "policy 1, " + c("validate-azure-ad-token"), "401 " + c("unauthorized"), test_link("T3")),
    ("the token's object ID is onboarded for this entrance", "policy 2, the app's fragment " + c("app-<app>"), "403 " + c("caller_not_onboarded"), test_link("T4")),
    ("the key is the app's own (" + c("aiplz-<app>") + ")", "the same fragment, right after the caller match", "403 " + c("subscription_mismatch"), "offline only: the golden-file tests of the app fragment"),
])}
<ul>
<li><b>One key, one entrance</b>: onboarding creates a product and a subscription {c('aiplz-<app>')} per agent and links the
product to the API of its kind only (kind app → {c('/openai')}, kind foundry-project → {c('/foundry/openai')}). The apis stack
suspends APIM's built-in all-access subscription (its ID is {c('master')}).</li>
<li><b>Where it lives</b>: a container agent's key is the secret {c('aiplz-gateway-key-<app>')} in its landing zone's Key Vault
({c('kvagent<code><env><sfx>')}: dev {c(DEV['key_vault'])}, prod {c(PROD['key_vault'])}); public
network access off, private endpoint {c(_env(DEV['key_vault_pe']))}, RBAC only, purge protection on. A Foundry project's key
travels in its gateway connection {c('aiplz-gateway')}, as the custom header {c('api-key')}.</li>
<li><b>Who writes it</b>: the agent's onboarding state in aiplz-gateway-config, over the Azure Resource Manager management
plane, with the value in a write-only body; the key is read by an ephemeral {c('listSecrets')}. So it is never in Terraform
state, a plan, an output or a pipeline log. Confirm on your first build that this write works on a vault with public access
off, from a Microsoft-hosted agent.</li>
<li><b>Who reads it</b>: the agent's own identity only (Key Vault Secrets User on its own secret), at run time, through the
private endpoint; the app keeps it in memory and refuses to start if a key is set in its environment.</li>
<li><b>Rotation</b>: APIM regenerates the key every 60 days, or when the onboarding file raises {c('key_generation')}; the
secret expires 90 days after its rotation. The agent gets one 401 {c('subscription_key_invalid')}, reads the secret once more
and retries: no restart ({pg('12')}).</li>
<li><b>Logs</b>: the gateway's diagnostics hide the {c('api-key')} header and query parameter; the usage events name the
subscription and product only ({pg('10', '10 · Observability', 'where')}).</li>
</ul>
<p>Adopted from AI Citadel's access contracts (one product and one subscription per consumer, keys kept out of Terraform
state, 60-day rotation). Where the lab differs: the token is always required and bound to the key, the key is regenerated
rather than given a new expiry, and the secret is written over the management plane.</p>
<h3>The plan-reader role</h3>
<p>Reader is not quite enough to plan: while it refreshes state, the azurerm provider reads a few secrets (APIM named
values, Log Analytics shared keys, Container Apps secrets, Cognitive Services keys). So bootstrap creates one custom role,
<b>{E(PLAN_READER[0])}</b> (AI Citadel's pattern), with {c('*/read')} plus exactly those list actions, and gives it to
each plan identity on the resource groups whose state it plans. A plan identity can't create or lock a state file that
doesn't exist yet, so a new state is planned from an empty local state; the apply identity creates it and applies only
the reviewed changes.</p>
{table(["Actions of " + E(PLAN_READER[0])], [(c(a),) for a in PLAN_READER[1]])}
<h3>ABAC conditions: who may hand out which role</h3>
<p>The only delegation right is Role Based Access Control Administrator, with an {term('ABAC condition')}: writing or
deleting a role assignment is allowed only when its role is on a short list ({adr(26)}). Anything else — Owner, User
Access Administrator, Contributor — is refused, even though the identity holds an administrator role.</p>
{table(["Apply identity", "Scope", "May assign only"], deleg_rows)}
<h3>Branch control and pipeline authorisation</h3>
<ul>
<li><b>Branch control</b> on each prod apply connection ({c('sc-<repo>-prod-apply')}, check “Only main may use …”): only
runs of {c('refs/heads/main')} may use it; once branch policies are on ({pg("12", "setup step 2.4", "s2-4")}), main must also be protected by
them. The check verifies <i>every</i> repository a run uses, not only the run's own: the gateway-config and agent
pipelines take the shared templates from aiplz-platform's {c('release/v1')}, so their connections accept {c('refs/heads/main,refs/heads/release/*')}
and that branch carries the same policies as main; a tag would fail, because a tag can't be protected ({adr(54)}). The platform's own
connection stays main-only. This matters because the teardown jobs of lab-down and agent-staff-assistant-down are plain jobs that never wait for
an approval ({adr(28)}).</li>
<li><b>Pipeline authorisation</b>: each pipeline may use exactly the connections, environments, variable groups and
repositories it needs — no “grant access to all pipelines”. lab-down holds the four apply connections of aiplz-platform
and aiplz-gateway-config and no environment; agent-staff-assistant-down, in its own project {c(ADO['agent_project'])}, holds
the agent's two. The bootstrap never authorises one project's connections or environments for another project's
pipelines (its preconditions refuse it); across projects, the agent's pipelines are authorised only on the repository
{c('aiplz-platform')} ({adr(47)}).</li>
<li><b>Approvals</b> on the three {c('-prod')} environments stop every prod apply that has changes ({pg('09')}).</li>
</ul>
<h3>All identities</h3>
{table(["Runtime identity", "Rights", "Used for"], [(E(a), E(b), E(cc)) for a, b, cc in RUNTIME_IDS])}
{table(["Pipeline identity", "Service connection", "Rights"], [(c(a), c(b), E(cc)) for a, b, cc in PIPELINE_IDS])}
<p>The full picture: {pg('06')}.</p>"""))

    pol_rows = [(c(a), E(dn), f"{E(defn)}<br>{c(did)}", pill("blocked" if eff == "Deny" else "lab", eff),
                 test_link(t) if t else "—") for a, dn, did, defn, eff, t in GOV_POLICIES]
    s.append(("policy", "Azure Policy", f"""
<p class="lead">Seven assignments, built-in definitions wherever one fits exactly and one custom definition, on {c(SUB['name'])}
by {c('aiplz-platform/stacks/governance')} ({c('modules/governance')}, {adr(36)}), enforced, each with a non-compliance message
naming its decision.</p>
{table(["Assignment", "Display name", "Definition", "Effect", "Test"], pol_rows)}
<p><b>Models only through the gateway</b> ({adr(50)}): a call that skips the gateway needs a model deployment, and outside the
platform's AI services resource groups there can be none, Azure OpenAI, serverless and marketplace models alike (all are
<code>accounts/deployments</code>). Outside those resource groups the only AI account allowed is a {term('Foundry resource')} (kind
AIServices), which a landing zone uses for prompt agents and which stays model-free; and no Azure Machine Learning workspace may
exist, so classic Foundry hubs and hub-based projects cannot be created: <b>new Microsoft Foundry only</b>. No built-in definition
restricts where deployments live or which account kinds exist (Learn, built-in policies for Foundry Tools), hence the custom one;
Resource Policy Contributor, which the governance identity holds, creates definitions as well as assignments. {test_link('T10')}
also tries a model deployment in an agent resource group. <b>Residual risk</b>: a team's Foundry resource still offers its non-model
AI APIs (Language, Vision) to identities with a data role on it; only the project's own identity gets one, and the team's apply
identity cannot grant any Cognitive Services role (its ABAC allow-list).</p>
<ul>
<li>Policy is free, and a deny stops a mistake even when the pipeline has the rights to make it. The Foundry module itself
sets public access and key authentication off; the policy is the second lock.</li>
<li>No assignment needs a managed identity: there is no DeployIfNotExists or Modify effect, so nothing writes behind
Terraform's back.</li>
<li>The governance stack is shared (state {c('shared/governance.tfstate')}), applied with the prod platform apply identity
(Resource Policy Contributor and Cost Management Contributor on the subscription); lab-down never touches it. It also holds
the budget: {E(SHARED['budget'])} ({adr(21)}).</li>
<li>There is <b>no</b> deny on APIM public access: Azure has no built-in policy that can deny a public gateway, and Azure
rejects creating a Standard v2 gateway closed, so a deny would block pass 1 of every build. Both gateways are created open;
the second apply closes them, or keeps public access on for the Foundry entrance where foundry_agents_enabled is set, as in
the lab ({adr(35)}, {adr(50)}); {test_link('T9')} checks that public access matches the switch in each environment, and the
private-link policy only audits.</li>
<li>Left out on purpose: “Container Apps environments must be internal” (the template only creates
internal ones) and a required {c('env')} tag with Modify (every stack tags its resources; Modify would need a managed
identity with write rights on the subscription).</li>
<li>Allowed locations also governs bootstrap's resources: anything outside {c(SUB['region_code'])} needs an exemption.</li>
</ul>"""))

    s.append(("safety", "Content safety", f"""
<p class="lead">Step 4 of the policy pipeline: {E(next(w for st, _, w in POLICY if st == "4"))} ({adr(18)}).</p>
<ul>
<li>{term('Prompt Shields')} detect prompt-injection and jailbreak attempts in what the caller sends.</li>
<li>Harm categories Hate, SelfHarm, Sexual and Violence are checked too, blocked from severity 4 (four severity levels:
0, 2, 4, 6). A blocked prompt returns 403 {c('content_blocked')} and never reaches the model ({test_link('T6')}); if
Content Safety cannot answer, the call fails closed with 503 {c('content_safety_unavailable')}.</li>
<li>It runs for chat completions only, not for embeddings; completions are not checked
({c('enforce-on-completions="false"')}).</li>
<li>APIM calls the Content Safety API of the same Foundry account through the backend {c('foundry-content-safety')}, with
its managed identity (Cognitive Services User).</li>
<li>Each app's onboarding file turns it on: {c('content_safety: prompt_shields: true')} ({pg('08')}); a missing setting counts
as on.</li>
<li>The model deployment's own default content filter is a second layer; the app itself refuses clinical and patient
questions in code, before any model call ({adr(43)}).</li>
<li>Not yet confirmed on a deployment (check on your first build): APIM accepts {c('llm-content-safety')} inside a
{c('<choose>')} in a fragment, and Prompt Shields blocks both injection samples of {test_link('T6')}.</li>
</ul>"""))

    hipaa = [
        ("Access control (§164.312(a))", "one managed identity and one gateway key per agent, bound together; caller allow-list; "
         "least-privilege RBAC; no shared keys",
         f"{test_link('T3')}, {test_link('T4')}, {test_link('T14')}"),
        ("Audit controls (§164.312(b))", "gateway logs, token metrics and masked prompt and completion traces per app; every agent "
         "traced by default; Activity Log for every change; changes only through pipelines",
         f"{test_link('T7')}, {test_link('T11')}"),
        ("Integrity (§164.312(c))", f"infrastructure as code through reviewed pull requests; prod runs the image digest dev tested ({adr(12)})", "—"),
        ("Person or entity authentication (§164.312(d))", "Entra tokens with audience check, plus the agent's own gateway key; "
         "federation for pipelines; MFA for people",
         f"{test_link('T3')}, {test_link('T14')}"),
        ("Transmission security (§164.312(e))", "TLS on every hop; the AI request path on private addresses only",
         ", ".join(test_link(t) for t in ("T1", "T2", "T8"))),
        ("Minimum necessary (Privacy Rule, §164.502(b))", "personal data masked before the model and restored only for the app; "
         "no raw bodies in logs, only the masked copy; each app gets only its listed models; synthetic data only",
         f"{test_link('T11')}, " + pg("10", "10 · PHI-safe logging", "phi")),
    ]
    s.append(("hipaa", "HIPAA-style controls, practised with synthetic data", f"""
<p class="lead">The lab practises the technical safeguards of the HIPAA Security Rule. {E(LAB['data'])}</p>
{table(["Safeguard", "In the lab", "Proof"], hipaa)}
{call("A rehearsal, not a compliance claim. A real deployment also needs the hospital's risk analysis and policies, and a "
      "Business Associate Agreement with Microsoft covering the services used.", warn=True)}"""))

    s.append(("compromises", "Lab compromises", f"""
<p class="lead">Every shortcut taken for cost or simplicity is written down with its production alternative ({adr(13)}).
None of them touches the AI request path.</p>
{labprod([(E(a), E(b), E(cc)) for a, b, cc in COMPROMISES])}"""))

    s.append(("production", "Production profile", f"""
<p class="lead">What the same design looks like on the hospital's estate.</p>
{talk(
    "Network: the AI hub becomes a spoke of the enterprise hub; Azure Firewall with FQDN rules replaces service-tag egress.",
    "Gateway: Standard v2 with two or more units across zones, or Premium (classic or v2) with VNet injection for full network "
    "control; Defender for APIs. Keeping dev and prod on the same pattern, as the lab does, is standard practice.",
    "Identity: Entra app roles granted through access packages, PIM for administrators, Conditional Access for people.",
    "Monitoring: AMPLS and Microsoft Sentinel; delivery from a Managed DevOps Pool inside the network, with state and registry behind private endpoints.",
    "Models: Data Zone (US) or regional deployments for data residency, with content filters agreed with clinical safety.",
)}
<p><b>Next:</b> {pg('12')} — the build, step by step.</p>"""))

    d, steps = _hero11()
    for i, (a, t) in {0: ("#network", "Network guardrails and every NSG rule ↓"),
                      1: ("#gateway-key", "The gateway key: badge and door code ↓"), 3: ("#privacy", "Personal data, step by step ↓"),
                      5: ("#pii-logs", "What is logged, and who can read it ↓"), 9: ("#pii-limits", "The limits, said plainly ↓"),
                      10: ("#identity", "Identity guardrails ↓"), 11: ("#policy", "The seven policy assignments ↓")}.items():
        steps[i]["link"], steps[i]["linkText"] = a, t
    notes = f"""<p>Defence in layers: one request crosses six, left to right, and each can stop it on its own. The text on the
blue lines is what travels: T11's synthetic personal data on the way in, placeholders after layer 4, the real values again on
the way back. Under the layers: who each one stops; below: the central workspace that holds only the masked text, and the
controls that span every layer. Hover anything for its values.</p>
<ul><li>Blue lines: the request (top) and the answer (below it).</li>
<li>Teal dashed line: the app reads its gateway key from its landing zone's Key Vault.</li>
<li>Amber dotted lines: the masked prompt and completion traces.</li>
<li>Red dashed lines: refused requests.</li></ul>
{talk("Defence in depth is the answer to “what if one control fails?”: a stolen token still needs its app's key, a stolen key still needs its app's token, a valid caller still meets the limits, the masking and content safety.",
      "Masking at the gateway covers every agent with one control; each agent's file chooses a mode, not an implementation.",
      "Azure Policy is the second lock: it stops a mistake even when the pipeline has the rights to make it.")}
<p><b>Next:</b> {pg("12")} — the build, step by step.</p>"""
    return page(
        "11-security-guardrails.html", "Security, privacy & guardrails",
        "The threats an AI platform faces and the layers against them: the network, who calls (a token and a gateway key of "
        "the same app), how much, personal data masked before the model and restored after it, content safety and the keyless "
        "path to the model; then Azure Policy, the HIPAA-style safeguards practised with synthetic data, and every lab "
        "compromise with its production alternative. Walkthrough: one request with synthetic personal data, layer by layer.",
        d, steps, boxes=("zone",), flows=("data", "id", "log", "blocked"), notes=notes, sections=s, learn=[
            "A threat model: eight threats, the control against each, and the test that proves it",
            f"How personal data ({term('PII')}, {term('PHI')}) is masked before the model, logged only masked, and restored "
            f"for the app ({test_link('T11')})",
            f"Network and identity guardrails: NSGs and ASGs, a token plus a {term('gateway key')} bound to it "
            f"({test_link('T14')}), the plan-reader role, ABAC conditions, branch control",
            "The seven Azure Policy assignments, and why APIM public access is not denied by policy",
            "How the lab maps to HIPAA technical safeguards, and what it does not claim",
        ],
        sources="Sources: data.py (NSG, ASGS, PIPELINE_IDS, RUNTIME_IDS, POLICY, ERRORS, PII, PII_EXAMPLE, COMPROMISES, TESTS); code: "
                "aiplz-gateway-config policies/api-azure-openai.xml.tftpl, app-fragment.xml.tftpl, fragments/aiplz-validate-token.xml, "
                "aiplz-errors.xml, aiplz-pii-anonymize.xml.tftpl and aiplz-pii-restore.xml.tftpl, modules/app-onboarding/gateway-key.tf, "
                "aiplz-platform modules/governance, modules/network-hub, modules/agent-landing-zone (network.tf, key-vault.tf, telemetry.tf), "
                "modules/foundry, bootstrap (rbac.tf, rbac-plan-role.tf, devops-environments-and-checks.tf, devops-authorizations.tf); "
                "ADR-008, 013, 014, 018, 021, 022, 026, 028, 030, 035, 036, 040, 048, 049, 053.")
