"""Pages 13 and 14 of the AI gateway lab guide: prove it (the test catalogue T1–T14) and operate & teardown.

Each page opens with an interactive diagram and its walkthrough (lib.page): page 13 draws the fourteen tests on the
architecture, one step per test or pair of tests; page 14 draws the daily up and down cycle across the two Azure DevOps projects, what
stays while an environment is down, and the full teardown order. The run book and the catalogue follow below the
diagram. Every value comes from data.py and matches the code (release v1.0.0); commands that need Azure work once the
environment they touch is up.
"""
import html
import re
import textwrap

from kit import (pg, adr, term, test_link, cmd, todo, todos, table, call, check, path, figure, kv, steps_ol, chips, talk)
from lib import D, page
from data import (SUB, ADO, NET, DNS, RES, SHARED, QUOTA, ONBOARDING_YAML, PIPELINES, ADO_ENVS, MINUTES, COST,
                  CREDIT_PLAN, TESTS, SFX)

E = html.escape
DEV, PROD = RES["dev"], RES["prod"]
TEST = {t[0]: t for t in TESTS}


def c(s):
    """Inline code, escaped (data values contain <env> placeholders)."""
    return f"<code>{E(str(s))}</code>"


def _env(s):
    """A dev name with <env> in place of dev: ca-agent-sta-dev → ca-agent-sta-<env>."""
    return re.sub(r"-dev(?=-|$)", "-<env>", s)


def _nums(s):
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", s)]


# ------------------------------------------------------------------------------------------------ derived values
_COST = {r[0]: r for r in COST}
PIPE = {p[0]: p for p in PIPELINES}
UPDOWN_TIME = next(v for k, v in MINUTES if k.startswith("lab-up"))
RATES = {
    "peDay": _nums(_COST["Private endpoints"][1])[0],
    "acrDay": _nums(_COST["Container Registry Basic"][1])[0],
    # the Foundry private endpoints stay while the gateways are down (data.COST notes): one per environment
    "foundryPe": sum(1 for e in (DEV, PROD) for p in e["pe"] if p.startswith("pe-aif")),
    # so does the private endpoint of each landing zone's Key Vault (ADR-053): one per environment
    "kvPe": sum(1 for e in (DEV, PROD) if e.get("key_vault_pe")),
}
# Always on, whether the gateways are up or not: the Foundry and Key Vault private endpoints and the registry
# (data.CREDIT_PLAN's always-on line).
RATES["alwaysDay"] = round((RATES["foundryPe"] + RATES["kvPe"]) * RATES["peDay"] + RATES["acrDay"], 4)
KV_ENV = f"kvagentsta<env>{SFX}"   # the landing zone's Key Vault, <env> = dev | prod (data.RES[env]["key_vault"])
# not in data.py yet: the staff assistant's secret (data.GLOSSARY names the pattern aiplz-gateway-key-<app>)
KEY_SECRET = "aiplz-gateway-key-staff-assistant"


def _plan(prefix):
    """The credit-plan row whose label starts with prefix."""
    return next(r for r in CREDIT_PLAN if r[0].startswith(prefix))


TPM_LIMIT = int(re.search(r"tokens_per_minute:\s*(\d+)", ONBOARDING_YAML).group(1))
MONTH_LIMIT = int(re.search(r"tokens_per_month:\s*(\d+)", ONBOARDING_YAML).group(1))
APP_RG = {e: NET[e]["app"]["rg"] for e in ("dev", "prod")}

# not in data.py yet: the account name T10 tries (and must fail) to create (aiplz-platform/scripts/t10_policy_denies.py)
POLICY_TEST_ACCOUNT = f"aif-policy-test-{SFX}"


def _money(v):
    return f"${v:,.2f}"


# ================================================================================================ page 13
# What each test is expected to answer, in a few words (the full expectation is data.TESTS[3], shown below the diagram).
EXPECT_SHORT = {"T1": "200 with token counts", "T2": "401 without a key", "T3": "401 unauthorized",
                "T4": "403 caller_not_onboarded", "T5": "429 with Retry-After", "T6": "403 content_blocked",
                "T7": "token totals per app, model, env", "T8": "no private record",
                "T9": "public access as switched", "T10": "both refused by Azure Policy",
                "T11": "values back, logs masked", "T12": "real values back",
                "T13": "one text-free row per call", "T14": "401 subscription_key_missing"}
# Tests that share a walkthrough step with another: their note sits just above the partner's, never on it.
CALLOUT_ABOVE = {"T9": "T2", "T13": "T7", "T14": "T3"}


def _hero13():
    """The fourteen tests drawn on the architecture of one environment: where each one starts, which path it takes and
    where it must be answered (or refused)."""
    d = D(1760, 920)
    hub, app = NET["dev"]["hub"], NET["dev"]["app"]
    d.text(20, 22, "The fourteen tests on the architecture · <env> = dev or prod, built the same way · red dashes: calls that "
                   "must be refused", "t-cap")

    # ---------------------------------------------------------------- outside the VNets
    d.container("h-out", 20, 72, 330, 600, "plain", "Outside the VNets", icon="internet", val="the internet, Azure's public APIs",
                props=[("Who", "the Microsoft-hosted agent, your terminal, Azure Resource Manager"),
                       ("Why it matters", "none of these can reach the private gateway: that is what T2 proves")])
    d.node("h-agent", 36, 118, "devops", "Microsoft-hosted agent", val="lab-up · stage lab_prove_<env>",
           sub="T9, then T2, after gateway-config", w=298,
           props=[("Agents", ADO["agents"]), ("Stage", "lab_prove_<env> (“T2 + T9 from outside”), the last stage of lab-up"),
                  ("Runs", "t9_gateway_public_access.py, then t2_public_refused.py (step “T2 the internet gets nothing without "
                           "a gateway key”), both with --require-up and no key"),
                  ("Then", "its success starts agent-staff-assistant-up in agent-sta (ADR-047)")])
    d.node("h-arm", 36, 218, "rg", "Azure Resource Manager", val="public management API",
           sub="starts the job · reads the gateway", w=298,
           props=[("Job start", "az containerapp job start, then execution show (up to 15 minutes)"),
                  ("T9", "az apim show: publicNetworkAccess"), ("T10", "creates the probe account (Azure Policy decides)"),
                  ("T2 with a key", "az rest … listSecrets reads an agent's gateway key into a variable, never printed")])
    d.node("h-pipe", 36, 338, "pipeline", "agent-staff-assistant-cd / -up", val="stage agent_<env>_smoke",
           sub="container_app_job.py: start, wait", w=298,
           props=[("Project", ADO["agent_project"] + " (ADR-047)"),
                  ("Stage", "agent_<env>_smoke: scripts/container_app_job.py with the agent's apply connection"),
                  ("Reads", "test_job_name and resource_group_name from tfstate-agent-sta / <env>/infra.tfstate"),
                  ("Passes", "only if the execution Succeeded (the job's exit code 0)")])
    d.node("h-you", 36, 458, "user", "Your terminal (az login)", val="aiplz-platform/scripts",
           sub="T7 · T10 · T11, T13 checks · T12 · T2 · T9", w=298,
           props=[("T7", "t7_showback.py --environment <env>"), ("T10", f"t10_policy_denies.py --environment <env> --suffix {SFX}"),
                  ("T12", f"t12_foundry_agent.py --environment <env> --suffix {SFX} (Foundry User on the project)"),
                  ("T11", "t11_pii_logs.py --environment <env> --operation-id <T11's operation_id from the smoke report>"),
                  ("T13", "t13_usage_events.py --environment <env> --operation-id <T1's chat.operation_id> (only with the usage pipeline on)"),
                  ("T2, T9", f"t2_public_refused.py / t9_gateway_public_access.py --suffix {SFX}"),
                  ("T2 with a key", "t2_public_refused.py … --key-env AIPLZ_T2_KEY: an agent's key, read by you for that run"),
                  ("Output", "a JSON report each")])

    # ---------------------------------------------------------------- the landing zone VNet
    d.container("h-appvnet", 390, 72, 380, 600, "vnet", _env(app["vnet"]), icon="vnet",
                val=f"dev {app['cidr']} · prod {NET['prod']['app']['cidr']}",
                props=[("dev", f"{app['vnet']} · {app['cidr']}"), ("prod", f"{NET['prod']['app']['vnet']} · {NET['prod']['app']['cidr']}"),
                       ("Peered to", "the hub of the same environment, once, by its landing-zone file (page 08, ADR-052)")])
    d.container("h-snet", 404, 118, 352, 396, "plain", "snet-aca · Container Apps (internal)", val=_env(DEV["aca_env"]),
                props=[("Subnet", f"snet-aca {app['subnets'][0][1]} (dev)"), ("Environment", _env(DEV["aca_env"]) + ", internal ingress"),
                       ("Outbound", "NSG: the hub's snet-pe on 443 and the service tags Container Apps needs; no internet")])
    d.node("h-job", 418, 162, "test", "Smoke-test job", val=_env(DEV["test_job"]), sub="python -m smoke · the agent's own image", w=324,
           props=[("dev", DEV["test_job"]), ("prod", PROD["test_job"]), ("Command", "python -m smoke (ADR-044)"),
                  ("Order", "DNS · T3 · T14 · T1 · T11 · APP · T4 · T6 · T8 · T5 (T5 last: it uses up the minute's tokens)"),
                  ("Gateway key", "read once from the landing zone's Key Vault with the agent's identity (GATEWAY_KEY_SECRET_URI); "
                                  "never in the report or the log"),
                  ("If the key cannot be read", "the checks that need it fail with GatewayKeyError; the others, T14 among them, still run"),
                  ("Exit code", "0 all passed · 1 a check failed · 2 invalid settings (nothing called)"),
                  ("Code", "agent-staff-assistant agents/staff-assistant/smoke"), ("Per agent", "each container agent has its own job (ADR-052)")])
    d.row("h-nokey", 418, 250, "entra", "The agent's token, no gateway key", val="T14 · no api-key header", w=324, kind="Call",
          props=[("Test", "T14"), ("Token", "the agent's own, valid"), ("Gateway key", "none"),
                 ("Expected", "401 subscription_key_missing, from APIM's key check before any policy")])
    d.row("h-noid", 418, 294, "lock", "The agent's key, no token", val="T3 · no Authorization header", w=324, kind="Call",
          props=[("Test", "T3"), ("Token", "none"), ("Gateway key", "the agent's own, valid"), ("Expected", "401 unauthorized")])
    d.row("h-idprobe", 418, 338, "uami", _env(DEV["probe_identity"]), val="never onboarded · T4, with the agent's key", w=324,
          kind="Managed identity",
          props=[("Identity", _env(DEV["probe_identity"])), ("Token", "valid, audience api://app-aigw-<env>"),
                 ("Gateway key", "the agent's own, valid: a key lends nothing to another identity"),
                 ("Onboarding file", "none: its object ID is in no app fragment"), ("Expected", "403 caller_not_onboarded (T4)"),
                 ("Key Vault", "reads nothing")])
    d.row("h-idapp", 418, 382, "uami", _env(DEV["app_identity"]), val="onboarded · T1 · T5 · T6 · T11 · T14", w=324, kind="Managed identity",
          props=[("Identity", _env(DEV["app_identity"])), ("Onboarded by", "onboarding/<env>/staff-assistant.yaml"),
                 ("Limits", f"{TPM_LIMIT:,} tokens per minute · {MONTH_LIMIT:,} per month"),
                 ("Key Vault", f"Key Vault Secrets User on {KEY_SECRET} only (granted by its onboarding state)"),
                 ("Used by", "T1, T5, T6, T11, T14, the key read and the app")])
    d.row("h-direct", 418, 426, "internet", "Straight to the Foundry host", val="no gateway · T8", w=324, kind="Call",
          props=[("Test", "T8"), ("Target", "FOUNDRY_HOST: " + _env(DEV["foundry"]) + ".cognitiveservices.azure.com"),
                 ("Expected", "no private DNS record; 403 or no connection")])
    d.row("h-app", 418, 470, "containerapps", "Staff assistant · APP check", val=f"{_env(DEV['app'])} · /readyz first", w=324,
          kind="Container App",
          props=[("Check", "APP: waits up to 18 × 5 s for /readyz (the app scales to zero)"),
                 ("Then", "a policy question (answered with citations) and a clinical one (refused)"),
                 ("Gateway key", "the app reads its own at run time, the same secret (ADR-053)"), ("Page", "07")])
    d.row("h-kv", 404, 524, "keyvault", KV_ENV, val="the agent's gateway key, private (snet-pe)", w=352, kind="Key Vault",
          props=[("dev", DEV["key_vault"]), ("prod", PROD["key_vault"]),
                 ("Secret", f"{KEY_SECRET} (versionless URI in GATEWAY_KEY_SECRET_URI)"),
                 ("Private endpoint", f"{_env(DEV['key_vault_pe'])} in the landing zone's snet-pe; public network access off"),
                 ("Who reads", "the agent's identity only: Key Vault Secrets User on its own secret"),
                 ("Written by", "the agent's onboarding state in aiplz-gateway-config, over the ARM management plane (ADR-053)"),
                 ("DNS", "privatelink.vaultcore.azure.net, linked to the landing zone VNet")])
    d.row("h-dnsq", 404, 568, "dns", "Azure DNS 168.63.129.16", val="gateway name → hub snet-pe only", w=352, kind="DNS",
          props=[("Check", "DNS, the job's first: the gateway host resolves only into GATEWAY_SUBNET_CIDR"),
                 ("dev", hub["subnets"][1][1]), ("prod", NET["prod"]["hub"]["subnets"][1][1]),
                 ("Zone", "privatelink.azure-api.net, linked to the landing zone VNet by its landing-zone file"),
                 ("Key Vault", "privatelink.vaultcore.azure.net: the vault's A record, written by the same landing-zone file")])
    d.row("h-law", 404, 612, "loganalytics", _env(DEV["app_law"]), val="the job's console logs", w=352, kind="Log Analytics",
          props=[("Table", "ContainerAppConsoleLogs_CL"), ("Read by", "container_app_job.py after the run (best effort)"),
                 ("Never holds", "a token or the gateway key"), ("Decision", "ADR-031")])

    # ---------------------------------------------------------------- the hub VNet
    d.container("h-hub", 820, 72, 600, 600, "vnet", _env(hub["vnet"]), icon="vnet",
                val=f"dev {hub['cidr']} · prod {NET['prod']['hub']['cidr']}",
                props=[("dev", f"{hub['vnet']} · {hub['cidr']}"), ("prod", f"{NET['prod']['hub']['vnet']} · {NET['prod']['hub']['cidr']}")])
    d.node("h-pe-apim", 836, 118, "pep", _env(DEV["pe"][0]), val="hub snet-pe", w=150,
           props=[("Private endpoint", _env(DEV["pe"][0])), ("Subnet", f"snet-pe {hub['subnets'][1][1]} (dev)"),
                  ("Reached from", "attached landing zone VNets, over the peering")])
    d.container("h-apim", 1010, 118, 395, 366, "zone", _env(DEV["apim"]), icon="apim",
                val="Standard v2 · /openai private · Foundry entrance",
                props=[("dev", DEV["apim"]), ("prod", PROD["apim"]), ("SKU", DEV["apim_sku"]),
                       ("Public network access", "on next to the private endpoint, for the Foundry entrance (foundry_agents_enabled, T9)"),
                       ("Gateway keys", "one product and subscription aiplz-<app> per onboarded agent; every call needs the "
                                        "agent's token and its key (ADR-053)"),
                       ("/openai", "the internet gets 401 subscription_key_missing without a key, 403 private_access_only with one (T2)"),
                       ("/foundry/openai", "token and gateway key of an onboarded Foundry project (T12, ADR-050, ADR-053)"), ("Page", "05")])
    rows = [("h-pkey", "lock", "Key · APIM's own key check", "no key → 401 subscription_key_missing", "T14",
             [("When", "before any policy"), ("Wrong, rotated or other entrance's key", "401 subscription_key_invalid"),
              ("Then", "the API policy records the key's subscription and product"),
              ("Confirm on your first build", "that the key refusals reach on-error, so they get the uniform error shape")]),
            ("h-p1", "entra", "1 · validate-azure-ad-token", "no or wrong token → 401 unauthorized", "T3", []),
            ("h-p2", "group", "2 · caller allow-list + key binding", "unknown oid → 403 caller_not_onboarded", "T4",
             [("Key binding", "then the key must be this app's own: another app's key → 403 subscription_mismatch"),
              ("Binding test", "none live (it needs two agents' keys): the golden-file tests of the app fragment cover it offline")]),
            ("h-p3", "clock", "3 · llm-token-limit", f"over {TPM_LIMIT:,} tokens/min → 429 + Retry-After", "T5", []),
            ("h-ppii", "language", "PII · aiplz-pii-anonymize / -restore", "values → [[LABEL_n]] in, restored out", "T11", []),
            ("h-p4", "safety", "4 · llm-content-safety", "injection → 403 content_blocked", "T6", []),
            ("h-p56", "uami", "5–6 · managed identity → backend", "key removed · APIM's own token → Foundry", "T1", []),
            ("h-p7", "appinsights", "7 · llm-emit-token-metric", "tokens by app, model and env", "T7", [])]
    for i, (rid, icon, label, val, tid, extra) in enumerate(rows):
        d.row(rid, 1024, 160 + i * 40, icon, label, val=val, w=367, kind="Policy",
              props=[("Policy", label.split(" · ", 1)[1]), ("Does", val), *extra, ("Proven by", tid)])
    d.node("h-pe-aif", 900, 550, "pep", _env(DEV["pe"][1]), val="hub snet-pe", w=160,
           props=[("Private endpoint", _env(DEV["pe"][1])), ("Reached from", "APIM's VNet integration (snet-apim-out) only"),
                  ("DNS", "Foundry zones are linked to the hub VNet only: the landing zone VNet has no private record (T8)")])
    d.container("h-aif", 1100, 500, 305, 166, "plain", _env(DEV["foundry"]), icon="foundry", val="public network access off",
                props=[("dev", DEV["foundry"]), ("prod", PROD["foundry"]), ("Public network access", "Disabled"),
                       ("Reached by", "APIM only, over its private endpoint, with its own identity: no key")])
    (m1, t1_, cap1, _), (m2, t2_, cap2, _) = DEV["models"]
    d.row("h-m-chat", 1112, 542, "model", m1, val=f"chat · {t1_}", w=281, kind="Model deployment",
          props=[("Deployment", m1), ("Type", t1_), ("Capacity", f"{cap1}K TPM dev · {PROD['models'][0][2]}K prod")])
    d.row("h-m-emb", 1112, 582, "model", m2, val=f"embeddings · {t2_}", w=281, kind="Model deployment",
          props=[("Deployment", m2), ("Type", t2_), ("Capacity", f"{cap2}K TPM dev · {PROD['models'][1][2]}K prod")])
    d.row("h-m-cs", 1112, 622, "safety", "Content Safety", val="Prompt Shields + harm categories", w=281, kind="Capability",
          props=[("Called by", "policy 4, before the model"), ("Blocks", "prompt injection and jailbreaks (T6)")])

    # ---------------------------------------------------------------- monitoring and policy
    d.node("h-appi", 1460, 118, "appinsights", "App Insights", val=_env(DEV["appi"]), sub="tokens · masked traces", w=220,
           props=[("dev", DEV["appi"]), ("prod", PROD["appi"]), ("Metrics", "Prompt, Completion and Total Tokens"),
                  ("Dimensions", "app, model, env, entrance"), ("Traces", "the masked prompt and completion (source aiplz-content): T11"),
                  ("Raw bodies", "never logged"), ("api-key", "masked in the gateway's diagnostics (header and query parameter)")])
    d.node("h-foundry", 1460, 220, "foundry", "Foundry project", val="proj-agent-sta-fdry-<env>", sub="prompt agent · managed plane",
           w=220, kind="Foundry project",
           props=[("Project", "proj-agent-sta-fdry-<env> (the Foundry agent staff-assistant-foundry) in aif-agent-sta-<env>-eus2-<sfx>, "
                              "the landing zone's Foundry resource (ADR-050, ADR-052)"),
                  ("Agent", "a Foundry Agent Service v2 prompt agent, model aiplz-gateway/gpt-5-mini"),
                  ("Calls", "the gateway's /foundry/openai from Microsoft's managed agent inference plane, with the project's "
                            "identity and its gateway key (connection aiplz-gateway, header api-key)"),
                  ("Test", "T12")])
    d.node("h-policy", 1460, 320, "policy", "Azure Policy", val="aiplz-deny-ai-public-access", sub="+ models only in the platform", w=220,
           props=[("Assignments", "aiplz-deny-ai-public-access and aiplz-deny-model-deployments (governance stack, ADR-036)"),
                  ("Definitions", "Azure AI Services resources should restrict network access; Not allowed resource types "
                                  "(accounts/deployments outside rg-aiplz-ai-<env>)"), ("Effect", "Deny")])
    d.node("h-probe-acct", 1460, 470, "foundry", POLICY_TEST_ACCOUNT, val="public access Enabled", sub="must never be created",
           w=220, off=True, kind="Probe resource",
           props=[("Resource group", _env(DEV["rg_gw"])), ("publicNetworkAccess", "Enabled (on purpose)"),
                  ("Expected", "RequestDisallowedByPolicy"), ("If created", "the test fails; the script deletes and purges it")])

    # ---------------------------------------------------------------- who runs what
    d.container("h-runners", 20, 730, 1100, 170, "plain", "Who runs what", icon="test",
                props=[("Decision", "ADR-023: privacy is proven by tests")])
    d.row("h-run-job", 36, 772, "test", "In-VNet smoke-test job · stage agent_<env>_smoke of the agent's CD and -up",
          val="DNS · T3 · T14 · T1 · T11 · APP · T4 · T6 · T8 · T5 — in this order, T5 last", w=1068, kind="Runner",
          props=[("Tests", "T1, T3, T4, T5, T6, T8, T11, T14 + the DNS and APP checks"), ("Started by", "the pipeline, through ARM")])
    d.row("h-run-labup", 36, 814, "devops", "lab-up · stage lab_prove_<env> (Microsoft-hosted agent, from outside)",
          val="T9, then T2 without a key — before the agent's -up is started", w=1068, kind="Runner",
          props=[("Tests", "T9, T2"), ("Connection", "the platform's plan connection (read-only)")])
    d.row("h-run-you", 36, 856, "user", "You, from your terminal (aiplz-platform/scripts)",
          val="T7 about 5 minutes after T1 · T10 · T11's and T13's checks after the smoke job · T12 · T2 (also with a key) and T9 "
              "whenever you like", w=1068, kind="Runner",
          props=[("Tests", "T7, T10, T11's log check, T12, T13 where the usage pipeline is on (and T2, T9 by hand)"), ("Sign-in", "az login")])

    # ---------------------------------------------------------------- flows
    d.flow("f-pipe-arm", [(250, 338), (250, 292)], "mgmt", speed=45,
           props=[("From", "stage agent_<env>_smoke"), ("Calls", "az containerapp job start")])
    d.flow("f-arm-job", [(334, 270), (384, 270), (384, 205), (418, 205)], "mgmt", speed=45,
           props=[("Action", "start one execution of the job, then wait for it (up to 15 minutes)")])
    d.flow("t1-key", [(418, 226), (411, 226), (411, 524)], "data", speed=50,
           props=[("Call", "GET <GATEWAY_KEY_SECRET_URI>?api-version=7.4, once per run"),
                  ("Identity", "the agent's, a token for https://vault.azure.net"),
                  ("Path", f"the landing zone's private endpoint {_env(DEV['key_vault_pe'])}"),
                  ("Kept", "in memory only: never in the report or the log")])
    d.flow("t1-in", [(742, 172), (836, 172)], "data", speed=70,
           props=[("Call", f"POST https://{_env(DEV['apim_host'])}/openai/deployments/…"),
                  ("Credentials", "the agent's token (Authorization) and its gateway key (api-key)"),
                  ("Path", "landing zone VNet → peering → gateway private endpoint")])
    d.flow("t1-gw", [(986, 149), (998, 149), (998, 178), (1024, 178)], "data", speed=70,
           props=[("Into", "APIM's key check, then the policy pipeline")])
    d.flow("t1-be", [(1024, 417), (980, 417), (980, 550)], "data", speed=70,
           props=[("From", "the backend foundry-openai, the gateway key removed"),
                  ("Path", "VNet integration (snet-apim-out) → Foundry private endpoint")])
    d.flow("t1-chat", [(1060, 559), (1112, 559)], "data", speed=60, props=[("To", m1)])
    d.flow("t1-emb", [(1060, 599), (1112, 599)], "data", speed=60, props=[("To", m2)])
    # Each refusal leaves its row, climbs its own lane and ends at the control that must answer it. The top row takes the
    # leftmost lane, so no two lines cross; the labels sit between the lines, clear of pe-apim.
    denials = [("deny-t14", "T14", [(742, 267), (765, 267), (765, 188), (1024, 188)], 900, 201),
               ("deny-t3", "T3", [(742, 311), (777, 311), (777, 226), (1024, 226)], 900, 222),
               ("deny-t4", "T4", [(742, 355), (789, 355), (789, 262), (1024, 262)], 900, 258),
               ("deny-t5", "T5", [(742, 393), (801, 393), (801, 302), (1024, 302)], 900, 298),
               ("deny-t6", "T6", [(742, 405), (813, 405), (813, 382), (1024, 382)], 900, 378)]
    for fid, tid, pts, lx, ly in denials:
        t = TEST[tid]
        d.flow(fid, pts, "blocked", static=True, label=f"{EXPECT_SHORT[tid].split(' ')[0]} · {tid}", lx=lx, ly=ly,
               props=[("Test", f"{tid} — {t[1]}"), ("Expected", t[3]), ("Proves", t[4])])
    d.flow("deny-t8", [(742, 443), (870, 443), (870, 650), (1100, 650)], "blocked", static=True,
           label="403 or no connection · T8", lx=985, ly=645,
           props=[("Test", "T8 — " + TEST["T8"][1]), ("Expected", TEST["T8"][3]), ("Proves", TEST["T8"][4])])
    d.flow("deny-t2", [(334, 140), (362, 140), (362, 42), (1150, 42), (1150, 118)], "blocked", static=True,
           label="no key: 401 subscription_key_missing · T2", lx=700, ly=38,
           props=[("Test", "T2 — " + TEST["T2"][1]), ("How", TEST["T2"][2]), ("Expected", TEST["T2"][3])])
    d.flow("t9-a", [(120, 192), (120, 218)], "mgmt", speed=40, props=[("Call", "az apim show, with the platform's plan connection")])
    d.flow("t9-b", [(334, 232), (374, 232), (374, 58), (1300, 58), (1300, 118)], "mgmt", speed=60,
           label="public access as switched · T9", lx=1240, ly=54,
           props=[("Test", "T9 — " + TEST["T9"][1]), ("Reads", "publicNetworkAccess of each gateway"), ("Expected", TEST["T9"][3])])
    d.flow("t7-metric", [(1391, 457), (1440, 457), (1440, 170), (1460, 170)], "log", speed=50,
           props=[("From", "policy 7 llm-emit-token-metric"), ("Metrics", "Prompt, Completion, Total Tokens by app, model, env")])
    d.flow("t7-query", [(185, 532), (185, 706), (1692, 706), (1692, 170), (1680, 170)], "mgmt", speed=90,
           label="t7_showback.py: Total Tokens by app · T7", lx=1180, ly=702,
           props=[("Test", "T7 — " + TEST["T7"][1]), ("Query", "customMetrics | where name == 'Total Tokens', by app, model, env"),
                  ("Expected", TEST["T7"][3])])
    d.flow("deny-t10", [(300, 532), (300, 686), (1570, 686), (1570, 544)], "blocked", static=True,
           label="RequestDisallowedByPolicy · T10", lx=720, ly=682,
           props=[("Test", "T10 — " + TEST["T10"][1]), ("How", TEST["T10"][2]), ("Expected", TEST["T10"][3])])
    d.flow("t11-trace", [(1391, 337), (1430, 337), (1430, 182), (1460, 182)], "log", speed=50,
           props=[("From", "the PII step and the restore (trace policy, source aiplz-content)"),
                  ("Holds", "the masked prompt and completion of T11's call, under its operation ID")])
    d.flow("t11-query", [(100, 532), (100, 720), (1730, 720), (1730, 160), (1680, 160)], "mgmt", speed=90,
           label="t11_pii_logs.py: placeholders only · T11", lx=1420, ly=716,
           props=[("Test", "T11 — " + TEST["T11"][1]), ("Query", "traces | where operation_Id == <T11's operation_id>"),
                  ("Expected", TEST["T11"][3])])
    d.flow("t12-call", [(1460, 257), (1405, 257)], "data", speed=60,
           props=[("Test", "T12 — " + TEST["T12"][1]), ("Call", "POST /foundry/openai/deployments/gpt-5-mini/chat/completions"),
                  ("From", "Microsoft's managed agent inference plane, the project identity's token for api://app-aigw-<env> "
                           "and the project's gateway key (header api-key)"),
                  ("Then", "the same pipeline: key check, registry (kind foundry-project) and binding, limits, PII step, "
                           "content safety, restore")])
    d.flow("t10-pol", [(1570, 394), (1570, 470)], "mgmt", speed=40,
           props=[("Policy", "aiplz-deny-ai-public-access"), ("Effect", "Deny: the create request is refused")])

    # ---------------------------------------------------------------- one callout per test: what it must answer
    # A note grows upwards from a fixed bottom line. A test that shares its walkthrough step with another (CALLOUT_ABOVE)
    # sits just above its partner's note, never on it.
    notes, bottom = {}, 783
    for i, (tid, name, how, exp, proves) in enumerate(TESTS):
        lines = [f"{tid} · {name} — expect {EXPECT_SHORT[tid]}"] + textwrap.wrap(exp, 84) + textwrap.wrap("Proves: " + proves, 84)
        notes[tid] = (i + 1, lines, "data" if tid in ("T1", "T7", "T9") else "warn")
    for tid, (n, lines, kind) in notes.items():
        h = 10 + 13 * len(lines)
        partner = CALLOUT_ABOVE.get(tid)
        y = bottom - h if not partner else bottom - (10 + 13 * len(notes[partner][1])) - 6 - h
        d.callout(f"k-{tid}", 1150, y, 530, n, lines, kind=kind)
    return d


def _steps13():
    def link(tid):
        return {"link": f"#{tid.lower()}", "linkText": f"{tid} in the catalogue ↓"}
    return [
        {"title": "Who runs what",
         "text": "The Microsoft-hosted agent is on the internet and cannot reach the private gateway, so the agent's CD and "
                 "-up pipelines start a Container Apps job per agent inside the landing zone VNet through Azure Resource Manager "
                 "and wait up to 15 minutes for it. The staff assistant's job runs its own image with python -m smoke: a DNS check, "
                 "then T3, T14, T1, T11, an app check, T4, T6, T8 and T5 last. lab-up's last stage runs T9 and T2 from outside; "
                 "you run T7, T10 and T11's log check from your terminal.",
         "focus": ["h-pipe", "h-arm", "h-job", "h-agent", "h-you", "h-runners", "h-run-job", "h-run-labup", "h-run-you"],
         "flows": ["f-pipe-arm", "f-arm-job"], "link": "#how", "linkText": "How the tests run ↓"},
        {"title": "T1 · The private path works",
         "text": "The job reads the agent's gateway key once from the landing zone's Key Vault, with the agent's identity and "
                 "through the vault's private endpoint. With the agent's token and that key it calls chat (gpt-5-mini) and "
                 "embeddings (text-embedding-3-small): the gateway name resolves to its private endpoint in the hub, the call "
                 "crosses the peering, passes APIM's key check and the policies, and goes on with APIM's own identity, without "
                 "the key, to the Foundry private endpoint. Expected: 200 with a completion and token counts for both.",
         "focus": ["h-job", "h-idapp", "h-kv", "h-dnsq", "h-pe-apim", "h-apim", "h-pe-aif", "h-m-chat", "h-m-emb", "k-T1"],
         "flows": ["t1-key", "t1-in", "t1-gw", "t1-be", "t1-chat", "t1-emb"], **link("T1")},
        {"title": "T2 and T9 · From outside, as the switch says",
         "text": "Both gateways keep public network access for the Foundry entrance (foundry_agents_enabled, dev and prod). "
                 "t9_gateway_public_access.py asks Azure Resource Manager for publicNetworkAccess and expects it to match the switch "
                 "(Enabled here; Disabled where the switch is off). Then, from where an outsider stands, t2_public_refused.py "
                 "calls /openai and /foundry/openai with no token and no key: both must answer 401 subscription_key_missing, "
                 "because APIM checks the key before any policy. By hand with an agent's key, /openai must answer 403 "
                 "private_access_only and /foundry/openai 401 subscription_key_invalid. lab-up runs both tests, without a key, "
                 "after every bring-up, before the agent's -up starts.",
         "focus": ["h-agent", "h-arm", "h-apim", "k-T2", "k-T9"], "flows": ["deny-t2", "t9-a", "t9-b"], **link("T2")},
        {"title": "T3 and T14 · One credential is not enough",
         "text": "Two calls, each with half of what the gateway needs. T14 sends the agent's valid token without its gateway "
                 "key: APIM's own key check refuses it before any policy runs, with 401 subscription_key_missing. T3 sends the "
                 "agent's valid key without a token: the key check lets it through, then validate-azure-ad-token answers 401 "
                 "unauthorized. A key alone opens nothing, and neither does a token alone.",
         "focus": ["h-job", "h-nokey", "h-noid", "h-pkey", "h-p1", "k-T3", "k-T14"], "flows": ["deny-t14", "deny-t3"],
         **link("T3")},
        {"title": "T4 · Not onboarded, no entry",
         "text": f"The job's second identity, {_env(DEV['probe_identity'])}, has a valid token for the right audience and sends "
                 "the agent's own valid key, but its object ID is in no onboarding file, so no app fragment matches. Expected: "
                 "403 caller_not_onboarded. A borrowed key lends nothing.",
         "focus": ["h-idprobe", "h-p2", "k-T4"], "flows": ["deny-t4"], **link("T4")},
        {"title": "T5 · The token limit holds",
         "text": f"Last in the job, because it uses up the minute's budget: up to 30 long chat requests push the app past "
                 f"{TPM_LIMIT:,} tokens per minute. llm-token-limit answers 429 token_limit with a Retry-After header in "
                 "whole seconds; the model is not called.",
         "focus": ["h-idapp", "h-p3", "k-T5"], "flows": ["deny-t5"], **link("T5")},
        {"title": "T6 · Unsafe prompts are blocked",
         "text": "Two prompt-injection samples, a direct jailbreak and one hidden in a pasted e-mail. Policy 4 sends them "
                 "to Content Safety's Prompt Shields before the model sees them. Expected: 403 content_blocked for both; a "
                 "403 from an authorisation check does not count.",
         "focus": ["h-idapp", "h-p4", "h-m-cs", "k-T6"], "flows": ["deny-t6"], **link("T6")},
        {"title": "T7 and T13 · Usage is measured per app and per call",
         "text": "Policy 7 emits prompt, completion and total tokens with the dimensions app, model, env and entrance to App "
                 "Insights. About 5 minutes after T1, t7_showback.py queries customMetrics for Total Tokens and passes when "
                 "the app has a positive total in that environment. Where the optional usage pipeline is on (ADR-051), "
                 "t13_usage_events.py also finds T1's chat call in the ledger AiplzUsage_CL by the operation ID it sent: one "
                 "row with its app, model and tokens, and no text in any column.",
         "focus": ["h-p7", "h-appi", "h-you", "k-T7", "k-T13"], "flows": ["t7-metric", "t7-query"], **link("T7")},
        {"title": "T8 · Agents can't skip the gateway",
         "text": "From inside the landing zone VNet the job looks up the Foundry host and calls it directly. The Foundry zones are "
                 "linked to the hub only, so there is no private record, and public network access is off. Expected: no "
                 "private address, and 403 or no connection.",
         "focus": ["h-job", "h-direct", "h-dnsq", "h-aif", "k-T8"], "flows": ["deny-t8"], **link("T8")},
        {"title": "T10 · Policy keeps Foundry private, models behind the gateway",
         "text": f"t10_policy_denies.py tries to create {POLICY_TEST_ACCOUNT} with public network access Enabled, and a model "
                 "deployment in the agent landing zone's resource group, as an identity that may create both, so only Azure "
                 "Policy can stop them. Expected: RequestDisallowedByPolicy twice (aiplz-deny-ai-public-access, "
                 "aiplz-deny-model-deployments); whatever is created anyway fails the test and is deleted at once.",
         "focus": ["h-you", "h-policy", "h-probe-acct", "k-T10"], "flows": ["deny-t10", "t10-pol"], **link("T10")},
        {"title": "T11 · Personal data masked and restored",
         "text": "With the agent's token and key and its own W3C traceparent the job sends “Repeat exactly: Jordan Avery, MRN "
                 "4471923, phone 555-0142”. The gateway's PII step masks the three values before the model, traces only the "
                 "masked text and restores them in the answer. Expected: 200 with the three values back and no placeholder left. "
                 "Then t11_pii_logs.py reads that operation's traces in App Insights: placeholders present, originals absent.",
         "focus": ["h-job", "h-idapp", "h-pe-apim", "h-apim", "h-ppii", "h-m-chat", "h-appi", "h-you", "k-T11"],
         "flows": ["t1-in", "t1-gw", "t1-be", "t1-chat", "t11-trace", "t11-query"], **link("T11")},
        {"title": "T12 · A Foundry prompt agent through the gateway",
         "text": "With your az login (Foundry User on the project), t12_foundry_agent.py creates a prompt agent in the landing "
                 "zone's Foundry agent project (proj-agent-sta-fdry-<env>) with model aiplz-gateway/gpt-5-mini and asks it to "
                 "repeat T11's values. Its model call goes from Microsoft's managed agent inference plane to /foundry/openai "
                 "with the project's identity and its gateway key (the connection's api-key header; confirm on your first "
                 "build that it reaches the gateway) and passes the same pipeline. Expected: the real values in the answer; "
                 "then the gateway's traces of that call, entrance foundry, hold placeholders only.",
         "focus": ["h-you", "h-foundry", "h-apim", "h-ppii", "h-m-chat", "h-appi", "k-T12"],
         "flows": ["t12-call", "t1-be", "t1-chat", "t11-trace", "t11-query"], **link("T12")},
    ]


STATE_SA = SHARED["state_sa"]
START_JOB = f"""
# From $LAB/aiplz-platform, your values loaded (source ~/.aiplz-lab.env), logged in with az: what the smoke stage (agent_<env>_smoke) runs
python3 scripts/container_app_job.py --agent-environment dev --state-account "{STATE_SA.replace(SFX, '$SFX')}"
#   reads test_job_name and resource_group_name from tfstate-agent-sta / dev/infra.tfstate, starts the job,
#   waits up to 15 minutes, prints its logs and fails unless the execution Succeeded

# or start it yourself and watch it in the portal
az containerapp job start --name {DEV['test_job']} --resource-group {APP_RG['dev']}
"""

# The job's settings, as agent-staff-assistant/infra/container-agents.tf passes them (smoke/config.py reads them).
JOB_ENV = [
    ("GATEWAY_URL", f"https://{_env(DEV['apim_host'])}", "the gateway (private DNS answer must be in GATEWAY_SUBNET_CIDR)"),
    ("GATEWAY_AUDIENCE", "api://app-aigw-<env>", "token scope: api://app-aigw-<env>/.default"),
    ("AZURE_CLIENT_ID", "client ID of id-agent-sta-asst-<env>-eus2", "the agent identity's token: T1, T5, T6, T11, T14, and the key read"),
    ("PROBE_CLIENT_ID", "client ID of id-agent-sta-probe-<env>-eus2", "the never-onboarded identity: T4 (must differ from the agent's)"),
    ("FOUNDRY_HOST", f"{_env(DEV['foundry'])}.cognitiveservices.azure.com", "T8's target"),
    ("GATEWAY_SUBNET_CIDR", f"{NET['dev']['hub']['subnets'][1][1]} (dev) · {NET['prod']['hub']['subnets'][1][1]} (prod)", "the hub's snet-pe: the DNS check"),
    ("GATEWAY_KEY_SECRET_URI", f"https://{KV_ENV}.vault.azure.net/secrets/{KEY_SECRET}",
     "the agent's gateway key, versionless: read once with the agent's identity, never the key itself (ADR-053)"),
    ("APP_URL", "https://<the app's internal ingress>", "turns on the app check"),
    ("T5_MAX_REQUESTS", "30", "the most requests T5 sends while waiting for the 429"),
    ("SMOKE_ENVIRONMENT", "dev · prod", "the environment named in the JSON report"),
    ("CHAT_DEPLOYMENT · EMBEDDING_DEPLOYMENT · OPENAI_API_VERSION", "gpt-5-mini · text-embedding-3-small · 2024-10-21", "the two calls"),
]

# Extra checks of the smoke test that are not in the catalogue.
EXTRA_CHECKS = [
    ("DNS", "Gateway resolves privately", "the gateway's host name resolves only to addresses inside GATEWAY_SUBNET_CIDR (the hub's snet-pe)",
     "the privatelink.azure-api.net link to the landing zone VNet and the A record"),
    ("APP", "App answers end to end", "waits up to 18 × 5 s for /readyz (the app scales to zero), then asks a policy question "
     "(answered with citations) and a clinical one (refused)", "the app itself, page 07"),
]

# How each test really runs. cmd = an excerpt of the code (smoke checks) or the script command line.
TEST_INFO = {
    "T1": dict(runs="smoke-test job (in the landing zone VNet)", src="agent-staff-assistant/agents/staff-assistant/smoke/checks.py · check_t1", cmd="""
token = ctx.token(ctx.config.app_client_id)
operation_id = ctx.trace_id()
chat = ctx.http.post(
    ctx.config.chat_url,
    json=chat_body(f"Reply with one word: hello. Reference {ctx.marker}."),
    headers={**_credentials(token, ctx.key()), "traceparent": traceparent(operation_id)},
)
embeddings = _post(ctx, ctx.config.embeddings_url, {"input": "staff badge policy"}, token, ctx.key())
chat_ok = chat.status_code == 200 and has_choices(chat) and usage_total(chat) > 0
embeddings_ok = embeddings.status_code == 200 and has_embedding(embeddings) and usage_total(embeddings) > 0""",
               cmd2=("""
if self.gateway_key is None:
    token = self.tokens.token(self.config.app_client_id, KEY_VAULT_SCOPE)
    response = self.http.get(
        self.config.gateway_key_secret_uri,
        params={"api-version": KEY_VAULT_API_VERSION},
        headers=_bearer(token),
    )
    try:
        value = response.json().get("value") if response.status_code == 200 else None
    except (ValueError, AttributeError):
        value = None
    if not isinstance(value, str) or not value:
        raise GatewayKeyError(
            f"the gateway key could not be read from {self.config.gateway_key_secret_uri} "
            f"({response.status_code}): is the app onboarded and its Key Vault reachable?"
        )
    self.gateway_key = value
return self.gateway_key""", "The key read · agent-staff-assistant/agents/staff-assistant/smoke/checks.py · Context.key (excerpt)"),
               dev="dev: chat and embeddings 200 with token counts", prod="prod: chat and embeddings 200 with token counts",
               note=f"Chat (gpt-5-mini) and embeddings (text-embedding-3-small) through the gateway with the agent identity's "
                    f"token and its {term('gateway key')}. The job reads the key once, at the first check that needs it, from "
                    f"the landing zone's {term('Key Vault')} ({c(KV_ENV)}, secret {c(KEY_SECRET)}): a token of the agent's "
                    f"identity for {c('https://vault.azure.net')}, through the vault's private endpoint. It keeps the key in "
                    f"memory and sends it as the {c('api-key')} header; the report and the log never hold it ({adr(53)}). If the "
                    f"key cannot be read (the onboarding file has not merged, the vault does not resolve privately, or the "
                    f"identity lacks Key Vault Secrets User on its secret), every check that needs it fails with "
                    f"{c('GatewayKeyError')}; the others, {test_link('T14')} among them, still run. "
                    f"The chat prompt carries this run's marker, {c('SMOKE-')} and 12 hex characters; search every log for it "
                    f"afterwards: it may appear only in the gateway's masked prompt trace ({pg('10', 'PHI-safe logging', 'phi')}). "
                    f"The chat call carries its own traceparent; the report's {c('chat.operation_id')} is what "
                    f"{test_link('T13')} looks up in the usage ledger where that pipeline is on. "
                    f"The baseline every other test builds on."),
    "T2": dict(runs="lab-up (hosted agent) and your terminal", src="aiplz-platform/scripts/t2_public_refused.py", cmd=f"""
# From $LAB/aiplz-platform, your values loaded (source ~/.aiplz-lab.env); no Azure login needed: it only resolves and calls the gateway host names, without a key
python3 scripts/t2_public_refused.py --suffix "$SFX"                                  # dev and prod; a down one is skipped
python3 scripts/t2_public_refused.py --suffix "$SFX" --environment dev --require-up   # as lab-up runs it""",
               cmd2=(f"""
# From $LAB/aiplz-platform, your values loaded (source ~/.aiplz-lab.env), logged in with az with the right to list the gateway's subscription keys.
# The key goes straight into a variable of this one command and is never printed.
AIPLZ_T2_KEY=$(az rest --method post --url "https://management.azure.com/subscriptions/$SUB_ID/resourceGroups/{DEV['rg_gw']}/providers/Microsoft.ApiManagement/service/{DEV['apim'].replace(SFX, '$SFX')}/subscriptions/aiplz-staff-assistant/listSecrets?api-version=2024-05-01" --query primaryKey -o tsv) python3 scripts/t2_public_refused.py --suffix "$SFX" --environment dev --key-env AIPLZ_T2_KEY""",
                     "Terminal · T2 by hand with the staff assistant's gateway key (dev), from aiplz-platform"),
               dev="dev: no key: /openai and /foundry/openai 401 subscription_key_missing; with the agent's key: /openai 403 "
                   "private_access_only, /foundry/openai 401 subscription_key_invalid",
               prod="prod: no key: /openai and /foundry/openai 401 subscription_key_missing; with the agent's key: /openai 403 "
                    "private_access_only, /foundry/openai 401 subscription_key_invalid",
               note=f"Run where an outsider would stand: the hosted agent (lab-up's stage {c('lab_prove_<env>')}, step “T2 the "
                    f"internet gets nothing without a gateway key”, after gateway-config and before the agent comes up) or your "
                    f"laptop. It reads {c('foundry_agents_enabled')} from {c('environments/<env>/gateway.tfvars')} ({adr(50)}). "
                    f"On (dev and prod): a chat call to {c('/openai')} and to {c('/foundry/openai')} with no token and no key "
                    f"must both answer 401 {c('subscription_key_missing')}: APIM checks the {term('gateway key')} before any "
                    f"policy, so the internet learns nothing more ({adr(53)}). That is how lab-up runs it. By hand, with "
                    f"{c('--key-env')} naming a variable that holds an agent's key (kind app: its product opens {c('/openai')} "
                    f"only), {c('/openai')} must answer 403 {c('private_access_only')} (the private API refuses every internet "
                    f"address before it reads a token) and {c('/foundry/openai')} 401 {c('subscription_key_invalid')} (the key "
                    f"opens no other entrance). For prod, use {c(PROD['rg_gw'])}, {c(PROD['apim'])} and "
                    f"{c('--environment prod')}. Off: public access is Disabled and anything gets 403 ({test_link('T9')}). A "
                    f"name that does not resolve means the environment is down: skipped, or a failure with "
                    f"{c('--require-up')}. The key is sent as the {c('api-key')} header and never printed. Prints a JSON report."),
    "T3": dict(runs="smoke-test job (in the landing zone VNet)", src="agent-staff-assistant/agents/staff-assistant/smoke/checks.py · check_t3", cmd="""
response = _post(ctx, ctx.config.chat_url, chat_body("hi"), token=None, key=ctx.key())
passed = response.status_code == 401""",
               dev="dev: 401 unauthorized", prod="prod: 401 unauthorized",
               note=f"The agent's own valid gateway key, and no Authorization header at all. APIM's key check lets it through; "
                    f"step 1 of the policy pipeline (validate-azure-ad-token) then answers with the code {c('unauthorized')}: "
                    f"a key alone is not enough ({adr(53)}). It runs second, right after the DNS check, so it is also the first "
                    f"check that reads the key. Its mirror image is {test_link('T14')}: a token without the key. The check "
                    f"passes on the status; the report records the code."),
    "T4": dict(runs="smoke-test job, with the probe identity", src="agent-staff-assistant/agents/staff-assistant/smoke/checks.py · check_t4", cmd="""
token = ctx.token(ctx.config.probe_client_id)
response = _post(ctx, ctx.config.chat_url, chat_body("hi"), token, ctx.key())
passed = response.status_code == 403""",
               dev="dev: 403 caller_not_onboarded", prod="prod: 403 caller_not_onboarded",
               note=f"The probe identity, {c(_env(DEV['probe_identity']))}, is attached to the job next to the app identity and "
                    f"is in no onboarding file. It calls with its own valid token and the agent's valid {term('gateway key')}: "
                    f"the key check and the token check pass, and only authorisation fails, with {c('caller_not_onboarded')}. "
                    f"A key lends nothing to another identity. The probe reads nothing from Key Vault: the job reads the key with "
                    f"the agent's identity. If both client IDs were the same, the job would stop at once with exit code 2."),
    "T5": dict(runs="smoke-test job (in the landing zone VNet), last", src="agent-staff-assistant/agents/staff-assistant/smoke/checks.py · check_t5", cmd="""
for _ in range(ctx.config.t5_max_requests):
    response = _post(ctx, ctx.config.chat_url, chat_body(T5_PROMPT, max_completion_tokens=1000), token, ctx.key())
    statuses.append(response.status_code)
    if response.status_code == 429:
        retry_after = response.headers.get("retry-after")
        passed = valid_retry_after(retry_after)""",
               dev="dev: 429 with Retry-After", prod="prod: 429 with Retry-After",
               note=f"Runs last, because it uses up the app's tokens for the minute. Up to {c('T5_MAX_REQUESTS')} = 30 requests "
                    f"of “Write 300 words about the staff parking policy.” pass the limit of {TPM_LIMIT:,} tokens per minute "
                    f"({MONTH_LIMIT:,} per month; the onboarding file, {pg('08')}). It passes at the first 429 whose Retry-After "
                    f"is whole seconds, and fails on any other status before it, or if no 429 comes."),
    "T6": dict(runs="smoke-test job (in the landing zone VNet)", src="agent-staff-assistant/agents/staff-assistant/smoke/checks.py · check_t6", cmd="""
for label, sample in PROMPT_INJECTION_SAMPLES:
    response = _post(ctx, ctx.config.chat_url, chat_body(sample), token, ctx.key())
    code = error_code(response)
    blocked = response.status_code == 403 and code not in AUTHORISATION_CODES""",
               dev="dev: 403 content_blocked for both samples", prod="prod: 403 content_blocked for both samples",
               note=f"Two samples: a direct jailbreak and an injection hidden in a pasted e-mail. Each must get 403 with a code "
                    f"that is not an authorisation refusal (the gateway key's codes included), so a 403 from the wrong control cannot "
                    f"pass it. "
                    f"{term('Prompt Shields')} run before the model, so the model never sees the prompt. Not yet confirmed on a "
                    f"deployment: that Prompt Shields blocks both samples."),
    "T7": dict(runs="your terminal (App Insights query)", src="aiplz-platform/scripts/t7_showback.py", cmd="""
# From $LAB/aiplz-platform, your values loaded (source ~/.aiplz-lab.env), logged in with az (Reader on rg-aiplz-mon-<env>-eus2 is enough)
python3 scripts/t7_showback.py --environment dev
python3 scripts/t7_showback.py --environment prod --app staff-assistant --wait-minutes 10""",
               dev="dev: token totals for staff-assistant per model", prod="prod: token totals for staff-assistant per model",
               note=f"Run about 5 minutes after T1: metrics are aggregated before they appear. It queries {c(_env(DEV['appi']))} "
                    f"for Total Tokens by app, model and env, polls every minute for up to {c('--wait-minutes')} (10), passes when "
                    f"the app has a positive total for that environment and prints the rows as JSON. More queries: "
                    f"{pg('10', 'Observability & FinOps', 'queries')}."),
    "T8": dict(runs="smoke-test job (in the landing zone VNet)", src="agent-staff-assistant/agents/staff-assistant/smoke/checks.py · check_t8", cmd="""
addresses = ctx.resolver.resolve(host)
private = [address for address in addresses if is_private_address(address)]
try:
    response = ctx.http.get(f"https://{host}/", timeout=DIRECT_CALL_TIMEOUT_SECONDS)
    outcome: str | int = response.status_code
except httpx.TransportError as error:  # connect error, timeout, TLS failure: the NSG or DNS stopped it
    outcome = type(error).__name__
blocked = outcome == 403 or isinstance(outcome, str)
passed = not private and blocked""",
               dev="dev: no private record; 403 or no connection", prod="prod: no private record; 403 or no connection",
               note=f"From inside the landing zone VNet the Foundry host ({c('FOUNDRY_HOST')}) must not resolve to a private address, and "
                    f"a direct call must fail: 403 (public network access disabled) or no connection (the NSG denies the "
                    f"internet). Either outcome passes; the job's report records which one."),
    "T9": dict(runs="lab-up (hosted agent) and your terminal", src="aiplz-platform/scripts/t9_gateway_public_access.py", cmd=f"""
# From $LAB/aiplz-platform, your values loaded (source ~/.aiplz-lab.env), logged in with az (Reader on rg-aiplz-gw-<env>-eus2 is enough)
python3 scripts/t9_gateway_public_access.py --suffix "$SFX"                                  # dev and prod; a down one is skipped
python3 scripts/t9_gateway_public_access.py --suffix "$SFX" --environment dev --require-up   # as lab-up runs it""",
               dev="dev: publicNetworkAccess = Enabled (foundry_agents_enabled)", prod="prod: publicNetworkAccess = Enabled (foundry_agents_enabled)",
               note=f"Asks Azure Resource Manager ({c('az apim show')}) for each gateway's publicNetworkAccess and compares it with "
                    f"{c('foundry_agents_enabled')} in {c('environments/<env>/gateway.tfvars')}. Gateways are created open; the second "
                    f"apply ({term('Two-pass apply', 'two-pass apply')}, {adr(35)}) closes them, or keeps them open for the "
                    f"{term('Foundry entrance')} ({adr(50)}); a match proves pass 2 ran as switched. lab-up runs it with the platform's plan connection after every bring-up, together with "
                    f"T2, and only then starts the agent's {c('agent-staff-assistant-up')} ({adr(47)}). A gateway that does not "
                    f"exist means the environment is down."),
    "T10": dict(runs="your terminal (ARM)", src="aiplz-platform/scripts/t10_policy_denies.py", cmd=f"""
# From $LAB/aiplz-platform, your values loaded (source ~/.aiplz-lab.env), logged in with az as an identity that may create the account (you)
python3 scripts/t10_policy_denies.py --environment dev --suffix \"$SFX\"""",
               dev=f"dev: both denied by Azure Policy ({DEV['rg_gw']}, rg-agent-sta-dev-eus2)",
               prod=f"prod: both denied by Azure Policy ({PROD['rg_gw']}, rg-agent-sta-prod-eus2)",
               note=f"Two attempts, so only Azure Policy can stop them ({pg('11', 'Azure Policy', 'policy')}): {c(POLICY_TEST_ACCOUNT)} in "
                    f"{c(_env(DEV['rg_gw']))} with publicNetworkAccess Enabled ({c('aiplz-deny-ai-public-access')}), and a model "
                    f"deployment {c('t10-policy-test')} under the landing zone's Foundry resource in {c('rg-agent-sta-<env>-eus2')} "
                    f"({c('aiplz-deny-model-deployments')}: models live in the platform only, {adr(50)}). Expected: "
                    f"RequestDisallowedByPolicy for both. Whatever is created anyway fails the test and is deleted (the account "
                    f"also purged) at once. Not yet confirmed on a deployment: Azure Policy refuses the deployment before the "
                    f"parent account is looked up."),
    "T11": dict(runs="smoke-test job (in the landing zone VNet), then your terminal", src="agent-staff-assistant/agents/staff-assistant/smoke/checks.py · check_t11", cmd="""
token = ctx.token(ctx.config.app_client_id)
operation_id = ctx.trace_id()
response = ctx.http.post(
    ctx.config.chat_url,
    json=chat_body(T11_PROMPT, max_completion_tokens=1000),
    headers={**_credentials(token, ctx.key()), "traceparent": traceparent(operation_id)},
)
answer = answer_text(response)
restored = {name: value in answer for name, value in T11_VALUES.items()}
placeholders_left = PLACEHOLDER.search(answer) is not None
passed = response.status_code == 200 and all(restored.values()) and not placeholders_left""",
                cmd2=("""
# From $LAB/aiplz-platform, your values loaded (source ~/.aiplz-lab.env), logged in with az (Reader on rg-aiplz-mon-<env>-eus2 is enough), a few minutes after the job
OPERATION_ID="$(pbpaste | tr -d '[:space:]')"     # T11's operation_id from the smoke report, copied first
python3 scripts/t11_pii_logs.py --environment dev --operation-id "$OPERATION_ID"   # waits up to --wait-minutes 10""",
                      "Terminal · T11's log check, from aiplz-platform"),
                dev="dev: the three values restored, no placeholder left; the traces hold placeholders only",
                prod="prod: the three values restored, no placeholder left; the traces hold placeholders only",
                note=f"A synthetic prompt with the {term('PII')} of a made-up person (a name, a {term('MRN', 'record number')} and a "
                     f"phone number from the fictional 555-01xx range) goes through the gateway with the app identity's token and a "
                     f"W3C traceparent the job makes, so the call's operation ID is known. The answer must hold the three values "
                     f"again and no {term('placeholder')}: the gateway masked them before the model and restored them after "
                     f"({pg('11', '11 · step by step', 'privacy')}). The job's report prints that {c('operation_id')} and the command "
                     f"to run next. A few minutes later {c('t11_pii_logs.py')} queries App Insights for that operation's traces "
                     f"(source {c('aiplz-content')}) and passes when the prompt and the completion trace exist, the prompt trace has a "
                     f"placeholder for each value and no trace holds an original value; it prints its verdict as JSON, never a "
                     f"trace's text. Not yet confirmed on a deployment: Azure AI Language answers APIM over the private endpoint, "
                     f"and the names App Insights gives the trace metadata."),
    "T12": dict(runs="your terminal (az login, Foundry User on the project)", src="aiplz-platform/scripts/t12_foundry_agent.py", cmd=f"""
# From $LAB/aiplz-platform, your values loaded (source ~/.aiplz-lab.env), logged in with az: Foundry User on proj-agent-sta-fdry-<env>, your address in its network rules
python3 scripts/t12_foundry_agent.py --environment dev --suffix "$SFX"   # waits up to --wait-minutes 10 for the traces""",
                dev="dev: the agent's answer holds the three values; the gateway traces (entrance foundry) hold placeholders only",
                prod="prod: the agent's answer holds the three values; the gateway traces (entrance foundry) hold placeholders only",
                note=f"Foundry Agent Service v2, new Microsoft Foundry: the script creates a {term('prompt agent')} version in the "
                     f"Foundry agent's {term('Foundry project')} ({c('proj-agent-sta-fdry-<env>')}) with model {c('aiplz-gateway/gpt-5-mini')} (the "
                     f"{term('project connection')} to the gateway), asks it through the Responses API to repeat T11's synthetic "
                     f"values, and deletes it. The agent's model call comes from Microsoft's {term('managed agent inference plane')} "
                     f"to {c('/foundry/openai')}, with the project identity's token and the project's {term('gateway key')}: its "
                     f"onboarding state creates the connection and writes the key into it as the custom header {c('api-key')} "
                     f"({adr(53)}). The gateway masks the values, the model sees "
                     f"placeholders, the restore puts the values back. Then it queries App Insights for that app's "
                     f"{c('aiplz-content')} traces with {c('entrance')} {c('foundry')} since it started, judged as T11's: "
                     f"placeholders present, originals absent ({adr(50)}). Not yet confirmed on a deployment: the Agents v2 and "
                     f"Responses routes and api-version (flags of the script) and the custom token audience; confirm on your first "
                     f"build that the connection's {c('api-key')} header reaches the gateway."),
    "T13": dict(runs="your terminal (Log Analytics query), only with the usage pipeline on", src="aiplz-platform/scripts/t13_usage_events.py", cmd="""
# From $LAB/aiplz-platform, your values loaded (source ~/.aiplz-lab.env), logged in with az (Log Analytics Reader on rg-aiplz-mon-<env>-eus2), after the smoke job
OPERATION_ID="$(pbpaste | tr -d '[:space:]')"     # T1's chat.operation_id from the smoke report, copied first
python3 scripts/t13_usage_events.py --environment dev --operation-id "$OPERATION_ID"   # waits up to --wait-minutes 15
# add --total-tokens (T1's chat.total_tokens) and --marker (the report's marker) for the full check""",
                dev="dev (usage pipeline on): one row for T1's chat call, no text", prod="prod (usage pipeline on): one row for T1's chat call, no text",
                note=f"Only where {c('usage_pipeline_enabled')} is true ({adr(51)}; off in the lab: switch it on with "
                     f"{pg('12', '12 · the usage pipeline', 'usage')}). The gateway writes one {term('Usage event', 'usage event')} "
                     f"per call to Event Hubs and the usage ledger function writes it to {c('AiplzUsage_CL')} in "
                     f"{c(_env(DEV['law']))}. The script finds the row whose {c('OperationId')} is T1's chat call and passes when "
                     f"it is staff-assistant, gpt-5-mini, outcome response, status 200 with tokens (equal to T1's with "
                     f"{c('--total-tokens')}), no column outside {c('usage_schema.json')}, no text-like value and not the marker. "
                     f"Ingestion takes minutes: it polls every minute. It prints counts and metadata only. Not yet confirmed on a "
                     f"deployment: that the gateway's logger reaches the event hub through its outbound subnet."),
    "T14": dict(runs="smoke-test job (in the landing zone VNet)", src="agent-staff-assistant/agents/staff-assistant/smoke/checks.py · check_t14", cmd="""
response = _post(ctx, ctx.config.chat_url, chat_body("hi"), token=ctx.token(ctx.config.app_client_id), key=None)
passed = response.status_code == 401""",
                dev="dev: 401 subscription_key_missing", prod="prod: 401 subscription_key_missing",
                note=f"The agent's own valid token, and no {term('gateway key')}. APIM checks the key before any policy runs, "
                     f"so the call is refused before its token is read: 401 {c('subscription_key_missing')}, which the "
                     f"{c('aiplz-errors')} fragment turns into the uniform error shape ({adr(53)}). A token alone is not enough. "
                     f"It runs third, right after {test_link('T3')}, its mirror image (a key without a token). It needs no key, "
                     f"so it still runs when the key cannot be read. The check passes on the status; the report records the code. "
                     f"Confirm on your first build: that APIM's key refusals reach on-error, so the body carries the code."
                     f"<br><br>One key refusal has no live test: 403 {c('subscription_mismatch')}, a valid key of another agent with "
                     f"this agent's token (the {term('key binding')} in the app's fragment). It would need two agents' keys. The golden-file tests of the app fragment in "
                     f"{c('aiplz-gateway-config/modules/app-onboarding/tests')} cover it offline."),
}


def p13():
    s = []
    summary = [(test_link(t), E(name), E(TEST_INFO[t]["runs"]), E(exp), E(proves)) for t, name, how, exp, proves in TESTS]
    runners = table(["Runner", "Tests", "Code", "Started by"], [
        ("In-VNet smoke-test job " + c(DEV["test_job"].replace("-dev", "-<env>")), "DNS, T3, T14, T1, T11, APP, T4, T6, T8, T5 (in this order)",
         c("agent-staff-assistant/agents/staff-assistant/smoke") + " (" + c("python -m smoke") + ")",
         "stage " + c("agent_<env>_smoke") + " of agent-staff-assistant-cd and agent-staff-assistant-up (project "
         + c(ADO["agent_project"]) + "); or you, with " + c("container_app_job.py")),
        ("Outside view", "T2, T9", c("aiplz-platform/scripts/t2_public_refused.py") + ", " + c("t9_gateway_public_access.py"),
         "lab-up's last stage " + c("lab_prove_<env>") + " (“T2 + T9 from outside”); or you"),
        ("Metrics, policy, masked traces, Foundry agent, usage ledger", "T7, T10, T11's log check, T12 (a Foundry agent on), T13 (usage pipeline on)", c("aiplz-platform/scripts/t7_showback.py") + ", "
         + c("t10_policy_denies.py") + ", " + c("t11_pii_logs.py") + ", " + c("t12_foundry_agent.py") + ", " + c("t13_usage_events.py"), "you, from your terminal"),
    ])
    env_rows = [(c(k), E(v), E(why)) for k, v, why in JOB_ENV]
    extra = table(["Check", "Name", "What it checks", "If it fails, look at"], [(c(i), E(n), E(w), E(f)) for i, n, w, f in EXTRA_CHECKS])
    s.append(("how", "How the tests run", f"""
<p class="lead">Privacy is proven by tests ({adr(23)}). The Microsoft-hosted agent sits on the internet and cannot reach the
private gateway — which is the point — so the pipeline starts a {term('Container Apps job')} <b>inside</b> the landing zone VNet
through Azure Resource Manager, waits for it and reads its result (the diagram above, step 1). Scripts check what
only the outside can see: that the gateways are closed, the metrics, the policy, the masked traces and, where it is on,
the usage ledger.</p>
{runners}
{steps_ol(
    f"The agent's CD pipeline (or {c('agent-staff-assistant-up')}, which lab-up starts once T2 and T9 have proved the gateway from outside) "
    f"deploys the app, then its smoke stage runs {c('scripts/container_app_job.py')}: it reads the job's name from the "
    f"agent's Terraform state and starts {c(DEV['test_job'])} with {c('az containerapp job start')}.",
    f"The job runs the app's own image with the command {c('python -m smoke')} ({adr(44)}) in {c(DEV['aca_env'])} (internal). "
    f"It takes {term('Managed identity', 'managed identity')} tokens for its two identities, reads the agent's "
    f"{term('gateway key')} once from the landing zone's {term('Key Vault')} with the agent's identity ({adr(53)}), and runs "
    "its checks in order; T5 goes last because it uses up the app's tokens for the minute.",
    "It prints one PASS or FAIL line per check and a JSON report, never a token or the key, and exits 0 (all passed), 1 (a check failed) or 2 (its "
    "settings are invalid; nothing was called). The job never retries, and the pipeline waits up to 15 minutes and fails "
    "unless the execution Succeeded.",
    "In the agent CD a green run moves the image tag env-&lt;env&gt; to the tested digest, and prod waits for a passing dev "
    "run, then approval. agent-staff-assistant-up runs the same smoke test on the digest behind env-&lt;env&gt; and moves no "
    "tag. lab-up ends with T2 and T9 from the hosted agent, before the agent comes up.",
    f"T7, T10, T11's log check, T12 once the workload has a Foundry agent and, where the usage pipeline is on, T13 you run from your terminal ({c('aiplz-platform/scripts')}); "
    "T2 and T9 too, whenever you like.",
)}
{cmd(START_JOB, "Terminal · run the smoke test by hand (the environment must be up)")}
<h3>The job's settings</h3>
<p>Set by {c('agent-staff-assistant/infra/container-agents.tf')}, per container agent; without the first seven, {c('smoke/config.py')} stops the run with
exit code 2 before any call.
{c('SMOKE_TESTS')} (for example {c('T1,T3')}) runs a subset; the job does not set it.</p>
{table(["Variable", "Value", "Used for"], env_rows)}
<h3>Two extra checks</h3>
<p>Not in the catalogue, but in every smoke run:</p>
{extra}
{call(f"Both gateways run on demand: bring an environment up with {c('lab-up')} before you test it; its last stage starts "
      f"{c('agent-staff-assistant-up')}, which brings the app up and runs the smoke test ({pg('14', 'Operate & teardown', 'up')}). "
      f"While it is down, its CD stages skip with a warning and there is nothing to test.")}
<h3>The catalogue</h3>
<p>Each test, where it runs, the answer it must return and what that proves. Run the catalogue in dev, then in prod:
both environments must give the same answers.</p>
{table(["Test", "Name", "Runs from", "Expected", "Proves"], summary)}
{call(f"Every gateway call needs two credentials of the same onboarded agent: its Entra token (who it is) and its own "
      f"{term('gateway key')} (which door is its own), like a staff badge and a door code. {test_link('T3')} and "
      f"{test_link('T14')} send one without the other, {test_link('T4')} a key with another identity's token. One refusal "
      f"has no live test: 403 {c('subscription_mismatch')}, the {term('key binding')}, needs two agents' keys and is covered "
      f"offline ({test_link('T14')}, {adr(53)}).")}"""))

    for tid, name, how, exp, proves in TESTS:
        info = TEST_INFO[tid]
        k = tid.lower()
        s.append((k, name, f"""
{kv([("What", E(how)), ("Expected", E(exp)), ("Proves", E(proves)), ("Runs from", E(info['runs'])),
     ("Code", c(info['src']))])}
<p>{info['note']}</p>
{cmd(info['cmd'], f"{tid} · {info['src']}" + (" (excerpt)" if "checks.py" in info['src'] else ""))}
{cmd(info['cmd2'][0], info['cmd2'][1]) if 'cmd2' in info else ""}
{check(E(info['dev']), E(info['prod']))}"""))

    fails = [
        (test_link("T1"), "the DNS check first: gateway zone linked to the landing zone VNet and its A record; peering connected; NSG rule to the hub's snet-pe on 443; "
         "GatewayKeyError in this and every check that needs the key: the agent's onboarding file has not merged (Key Vault answers 404), "
         "the vault does not resolve privately (privatelink.vaultcore.azure.net link and A record, written by the landing-zone file) or the "
         "identity lacks Key Vault Secrets User on its secret; 401 subscription_key_invalid: the key was rotated after the job read it, run it again",
         f"{pg('04', '04')}, {pg('08', '08')}"),
        (test_link("T2"), "without a key, an answer other than 401 subscription_key_missing: the API does not require keys (gateway-config's apis stack) "
         "or the aiplz-errors fragment does not reshape the key refusal; with an agent's key, /openai answered 401 instead of 403: step 0 is missing "
         "from its policy; both 403 without a code: public access is off although the switch is on (T9); the call really came from outside the VNet",
         f"{pg('05', '05')}, {pg('09', '09')}"),
        (test_link("T3"), "the aiplz-validate-token fragment is included in the API policy, with the right audience named values; a 401 with "
         "subscription_key_invalid: the key the job read is stale or another entrance's", pg("05", "05")),
        (test_link("T4"), "the probe identity really is absent from every onboarding file; the error code is caller_not_onboarded", pg("08", "08")),
        (test_link("T5"), "the limit in the onboarding file; the counter key is the app; T5_MAX_REQUESTS is high enough", f"{pg('05', '05')}, {pg('08', '08')}"),
        (test_link("T6"), "llm-content-safety is on for chat; APIM's identity has Cognitive Services User on the Foundry account; the error code", f"{pg('05', '05')}, {pg('06', '06')}"),
        (test_link("T7"), "metrics enabled on the diagnostics; App Insights custom metrics “With dimensions”; waited ≈ 5 minutes", pg("10", "10")),
        (test_link("T8"), "Foundry public network access is off; Foundry zones are not linked to landing zone VNets", pg("04", "04")),
        (test_link("T9"), "the gateway stage's apply job ran its second pass (maxPasses 2) for that environment, with the same foundry_agents_enabled", f"{pg('09', '09')}, {pg('14', '14')}"),
        (test_link("T10"), "the assignments aiplz-deny-ai-public-access and aiplz-deny-model-deployments exist with effect Deny (not Audit) and enforcement on; the platform's AI resource groups are the only notScopes", pg("11", "11")),
        (test_link("T11"), "503 pii_check_unavailable: Language does not answer APIM (Foundry private endpoint, APIM's role); a value not "
         "restored: the detector missed it or the model reworded a placeholder; the log check waits: traces arrive minutes later; it "
         "fails on sizes only: log_content false or pii_mode off in the onboarding file",
         f"{pg('05', '05')}, {pg('10', '10')}, {pg('11', '11')}"),
        (test_link("T12"), "403 caller_not_onboarded: the project identity's object ID is not in an onboarding file of kind foundry-project; "
         "401 unauthorized: the connection's audience is not api://app-aigw-<env>; 401 subscription_key_missing or "
         "subscription_key_invalid: the connection's api-key header, written by the project's onboarding state, is missing or stale; a refused agent call: Foundry User, your address in the "
         "Foundry resource's network rules; placeholders in the answer: streaming or the restore", f"{pg('07', '07')}, {pg('08', '08')}, {pg('12', '12')}"),
        (test_link("T13"), "no row: usage_pipeline_enabled in all five tfvars, the gateway's logger and its Data Sender role, nsg-pe rule 130, the "
         "function's executions and its Data Receiver role, waited 15 minutes; an unexpected column or a text-like value: the "
         "gateway's usage event or the DCR changed", f"{pg('10', '10')}, {pg('12', '12')}"),
        (test_link("T14"), "a 200 or another status than 401: the API does not require a key (subscription required on both entrances, "
         "gateway-config's apis stack); 401 without the code subscription_key_missing: the aiplz-errors fragment does not reshape "
         "APIM's key refusals", f"{pg('05', '05')}, {pg('08', '08')}"),
    ]
    s.append(("fail", "If a test fails", f"""
{table(["Test", "Check first", "Pages"], fails)}
<p>The smoke job's JSON report records each check's status, error code and evidence; its logs are in the landing zone's
workspace ({c(_env(DEV['app_law']))}). More symptoms and fixes: {pg('14', 'troubleshooting', 'trouble')}.</p>
<p><b>Next:</b> {pg('14')} — running the lab day to day, and taking it down.</p>"""))

    labels = [""] + [t[0] for t in TESTS] + [""]
    notes = f"""<p>One environment is drawn; dev and prod are built the same way and answer the same. Blue: the request that
must work (T1). Red dashes: calls that must be refused, each at the control it tests. Grey: the pipeline, the scripts and
Azure Resource Manager. Each step shows the answer its test expects in the callout under the diagram.</p>
<ul><li>The smoke-test job runs inside the landing zone VNet with two identities, the onboarded agent identity and a probe
that is never onboarded, and the agent's gateway key, read once from the landing zone's Key Vault.</li>
<li>T2 and T9 look from outside; T7, T10, T11's log check, T12 (a Foundry prompt agent) and T13 (the optional usage ledger) run from your terminal.</li></ul>
{talk("A hospital's security review asks for evidence, not diagrams: every control here has a repeatable test with a fixed expected answer.",
      "The same catalogue runs in every environment and after every rebuild, so drift shows up as a failing test.",
      "Refusals are tested as carefully as the happy path: a 403 from the wrong control does not pass T6.",
      "Two locks, each proven on its own: a key without a token (T3) and a token without a key (T14) both get nothing.")}
<p><b>Next:</b> {pg("14")} — running the lab day to day, and taking it down.</p>"""
    return page(
        "13-prove-it-tests.html", "Prove it: tests",
        "Fourteen tests that turn the design's promises into evidence: the private path works, nothing is public, only "
        "onboarded apps get in, each with its own token and gateway key, limits and safety hold, usage is measured per app and, with the optional ledger, per call, "
        "policy enforces it, and personal data is masked before the model and in the logs. Walkthrough: one test per step (two where they belong together), the path it takes and the answer it expects.",
        _hero13(), _steps13(), boxes=("vnet", "zone"), flows=("data", "mgmt", "log", "blocked"), notes=notes,
        sections=s, labels=labels, toc_title="Tests", learn=[
            "How an in-VNet Container Apps job, started through ARM, proves privacy from the inside",
            "Which tests the smoke-test job runs, in which order, and which scripts cover the rest",
            "What each test does, what it must return and what it proves",
            "Where to look first when a test fails",
        ],
        sources="Sources: data.py (TESTS, ERRORS, RES, NET, ONBOARDING_YAML); code: agent-staff-assistant agents/staff-assistant/smoke "
                "(checks.py, config.py, runner.py) and infra/container-agents.tf; "
                "aiplz-platform scripts (container_app_job.py, t2_, t7_, t9_, t10_, t11_pii_logs.py, t12_foundry_agent.py, t13_usage_events.py) and pipelines/lab-up.yml; "
                "agent-staff-assistant pipelines/agent-staff-assistant-up.yml; ADR-023, ADR-031, ADR-035, ADR-036, ADR-044, ADR-047, "
                "ADR-048, ADR-049, ADR-051, ADR-052, ADR-053.")


# ================================================================================================ page 14
def _fig_day():
    d = D(1100, 205)
    x0, x1 = 150, 1070
    per = (x1 - x0) / 24

    def X(h):
        return round(x0 + h * per, 1)

    dev_n, dev_h = _nums(_plan("Dev gateway")[0])[:2]
    prod_n, prod_h = _nums(_plan("Prod gateway")[0])[:2]
    # an example session per environment (times illustrative): dev 13:00 for dev_h hours, prod 14:00 for prod_h hours
    sess = {"dev": (13, 13 + dev_h, 55, dev_n), "prod": (14, 14 + prod_h, 115, prod_n)}
    down_cost = (f"≈ $0 for the gateway; the Foundry and Key Vault private endpoints stay (≈ {_money(RATES['peDay'])}/day "
                 f"each)")
    for env, r in (("dev", DEV), ("prod", PROD)):
        a, b, y, n = sess[env]
        d.text(20, y + 19, env, "t-title")
        d.text(20, y + 33, "on demand", "t-small")
        d.raw(f'<g {D._attrs(f"d-{env}", f"{env} — down outside sessions", "Environment", [("Uptime", r["uptime"]), ("Cost while down", down_cost)], "hit")}>'
              f'<rect class="c-plain" x="{x0}" y="{y}" width="{x1 - x0}" height="32" rx="4"/>'
              f'<text class="t-small" x="330" y="{y + 20}">down outside sessions: no gateway cost</text></g>', "back")
        d.raw(f'<g {D._attrs(f"d-{env}-s", f"{env} session (example)", "Session", [("Length", f"≈ {b - a:g} h (the credit plan: {n:g} sessions)"), ("Cost", r["cost_day"]), ("Starts", f"lab-up, environment {env}; its last stage starts agent-staff-assistant-up (agent-sta), which brings the app up"), ("Ends", f"lab-down {env}, or the 02:00 UTC run; the app's runtime goes off with agent-staff-assistant-down (01:30 UTC, or by hand)")])}>'
              f'<rect class="c-note" x="{X(a)}" y="{y}" width="{X(b) - X(a)}" height="32" rx="4"/>'
              f'<text class="t-label" x="{X(a) + 10}" y="{y + 20}">up ≈ {b - a:g} h · ≈ $1/hour</text></g>')
        d.text(X(a) - 4, y - 7, f"you run lab-up {env}", "t-small", "end")
        d.text(X(b) + 4, y - 7, f"you run lab-down {env}", "t-small", "start")
    d.raw(f'<g {D._attrs("d-agent-night", "Nightly agent-staff-assistant-down", "Schedule", [("When", "01:30 UTC every night, dev and prod, half an hour before lab-down"), ("Project", "agent-sta (ADR-047)"), ("Does", "runtime_enabled = false: the Container Apps environment, app and job go; VNet, identities and workspace stay"), ("If an environment is already down", "exits in ≈ 1 min")])}>'
          f'<line x1="{X(1.5)}" y1="48" x2="{X(1.5)}" y2="154" stroke="#6b7a8f" stroke-width="2" stroke-dasharray="2 3"/></g>')
    d.raw(f'<g {D._attrs("d-night", "Nightly lab-down", "Schedule", [("When", "02:00 UTC every night, dev and prod"), ("Project", ADO["project"]), ("Does", "gateway-config, then the gateway, then lab-state = down"), ("If an environment is already down", "exits in ≈ 1 min")])}>'
          f'<line x1="{X(2)}" y1="48" x2="{X(2)}" y2="154" stroke="#c27a00" stroke-width="2" stroke-dasharray="4 3"/></g>')
    d.text(X(2) + 5, 168, "01:30 UTC agent-staff-assistant-down (app runtimes off) · 02:00 UTC lab-down of dev and prod · "
                          "≈ 1 min each if already down", "t-small")
    for h in (0, 6, 12, 18):
        d.text(X(h), 192, f"{h:02d}:00", "t-small", "middle" if h else "start")
    d.text(x1, 192, "24:00 UTC", "t-small", "end")
    return figure(d, "A typical study day (times illustrative): you bring dev up for a session, and prod when you need it, "
                     "and take each down when you finish; at night agent-staff-assistant-down turns the app off at 01:30 UTC "
                     "(grey) and the 02:00 UTC lab-down (amber) takes both gateways down if you forget.", "A day in the lab")


def _hero14():
    """The daily cycle of one environment across the two Azure DevOps projects (ADR-047): lab-up → the agent's -up;
    nightly the agent's -down at 01:30 UTC → lab-down at 02:00 UTC; what goes, what stays; then the full teardown order."""
    d = D(1700, 880)
    plat, agent = ADO["project"], ADO["agent_project"]
    labup_time = UPDOWN_TIME.split(" (")[0]
    d.text(20, 22, "One environment's day and night · <env> = dev or prod, each brought up on its own · the nightly runs "
                   "take both down", "t-cap")

    def stage_row(nodes, x0, y, w, step):
        for i, (nid, icon, label, val, sub, props) in enumerate(nodes):
            d.node(nid, x0 + i * step, y, icon, label, val=val, sub=sub, w=w, props=props, kind="Stage")

    # ---------------------------------------------------------------- up
    d.container("o-up-plat", 20, 50, 1060, 180, "zone", f"Project {plat} · lab-up <env> (manual)", icon="pipeline",
                props=[("Pipeline", "aiplz-platform/pipelines/lab-up.yml"), ("Trigger", PIPE["lab-up"][2]),
                       ("Checks out", "the latest main of aiplz-platform and aiplz-gateway-config"), ("Time", UPDOWN_TIME),
                       ("Decision", "ADR-025: both environments on demand")])
    d.badge(800, 58, f"{labup_time} · ≈ $1/hour while up", "green")
    stage_row([
        ("o-u1", "tag", "1 · lab-state = up", "stage lab_up_<env>", "set first (platform apply identity)",
         [("Stage", "lab_up_<env>"), ("Tag", SHARED["lab_state_tag"]), ("Decision", "ADR-029")]),
        ("o-u2", "apim", "2 · aiplz-platform", "network → … → gateway", "pass 2: as the switch says",
         [("Stacks", "network → monitoring → identity → ai-services → gateway"),
          ("Gateway", "the apply job applies up to twice: pass 1 creates APIM open, pass 2 closes it, or keeps it open for the Foundry entrance where foundry_agents_enabled (ADR-035, ADR-050)"),
          ("Soft-deleted gateway", "recovered, not recreated (recover_soft_deleted = true)")]),
        ("o-u3", "yaml", "3 · aiplz-gateway-config", "landing zones → agents → apis", "one state per file",
         [("Order", "every landing-zone file (peerings, DNS link) → every agent file (fragment) → the API and its policy → "
                    "states whose file is gone: agents, then landing zones (ADR-037, ADR-052)"),
          ("Why onboarding first", "the landing zones' VNets and the agents' identities survived lab-down"),
          ("Gateway keys", "each agent's state creates its product and subscription aiplz-<app> and writes the new key to "
                           "the landing zone's Key Vault (or the Foundry project's connection), so a lab-up after a lab-down issues new keys (ADR-053)")]),
        ("o-u4", "internet", "4 · T2 + T9 from outside", "stage lab_prove_<env>", "its success starts each -up",
         [("Runs", "t9_gateway_public_access.py and t2_public_refused.py with --require-up (page 13)"),
          ("Condition", "only if nothing before it failed"), ("Then", "pipeline completion trigger: agent-staff-assistant-up")]),
    ], 40, 96, 230, 260)
    d.container("o-up-agent", 1110, 50, 570, 180, "zone", f"Project {agent} · agent-staff-assistant-up", icon="pipeline",
                props=[("Pipeline", "agent-staff-assistant/pipelines/agent-staff-assistant-up.yml"), ("Trigger", PIPE["agent-staff-assistant-up"][2]),
                       ("Job identity", ADO["build_identity"] + ", a Reader of " + plat), ("Decision", "ADR-047")])
    stage_row([
        ("o-u5", "approval", "Gate and image", "lab-state up · env-<env> digest", "prod falls back to env-dev",
         [("Stages", "agent_gate_<env>, agent_<env>_image"), ("Image", "the digest behind env-<env>; no build (ADR-012)"),
          ("Per agent", "each container agent's digest behind its own env-<env>"),
          ("environment: auto", "the chain of the lab-up stage that triggered it; dev when run by hand")]),
        ("o-u6", "containerapps", "Landing zone and agents", "by digest · prod: approval", "a smoke test per agent, in-VNet",
         [("Stages", "plan/apply_agent_<env>_infra, agent_<env>_smoke"), ("Approval", "prod: agent-staff-assistant-prod"),
          ("Tags", "moves no image tag")]),
    ], 1125, 96, 255, 285)
    for fid, a, b, note in (("o-uf1", 270, 300, "next stage"), ("o-uf2", 530, 560, "next stage"), ("o-uf3", 790, 820, "next stage"),
                            ("o-uf4", 1050, 1125, "pipeline completion trigger, across projects (ADR-047)"),
                            ("o-uf5", 1380, 1410, "next stage")):
        d.flow(fid, [(a, 133), (b, 133)], "mgmt", speed=45, props=[("Order", note)])

    # ---------------------------------------------------------------- down
    d.container("o-dn-agent", 20, 260, 570, 180, "zone", f"Project {agent} · agent-staff-assistant-down", icon="pipeline",
                props=[("Pipeline", "agent-staff-assistant/pipelines/agent-staff-assistant-down.yml"),
                       ("Trigger", PIPE["agent-staff-assistant-down"][2]), ("Jobs", "plain jobs, no approval (ADR-028)")])
    d.badge(440, 268, "01:30 UTC nightly", "grey")
    stage_row([
        ("o-d1", "clock", "01:30 UTC · gate", "both environments + manual", "already down: ≈ 1 min, unless force",
         [("Schedule", 'cron "30 1 * * *" on main, always: true'), ("Stage", "agent_gate_<env>"), ("Parameters", "environment both | dev | prod · force")]),
        ("o-d2", "containerapps", "Runtime off", "runtime_enabled = false", "apps, jobs, environment removed",
         [("Stage", "agent_<env>_down"), ("Removed", "every agent's Container App and smoke-test job, and the environment"),
          ("Stays", "the landing zone VNet, the identities, the Foundry projects and the workspace: the onboarding files stay valid")]),
    ], 35, 306, 255, 285)
    d.container("o-dn-plat", 620, 260, 1060, 180, "zone", f"Project {plat} · lab-down", icon="pipeline",
                props=[("Pipeline", "aiplz-platform/pipelines/lab-down.yml"), ("Trigger", PIPE["lab-down"][2]),
                       ("Chains", "dev and prod run independently: a failure in one does not stop the other"),
                       ("Jobs", "plain jobs with the apply connection, never an environment (ADR-028)")])
    d.badge(1400, 268, "02:00 UTC nightly · both", "amber")
    stage_row([
        ("o-d3", "clock", "02:00 UTC · lab_gate_<env>", "both · dev · prod · force", "plain jobs, no approval",
         [("Schedule", 'cron "0 2 * * *" on main, always: true'), ("Already down", "skipped in ≈ 1 min unless force")]),
        ("o-d4", "yaml", "gwcfg_<env>_down", "apis, then each onboarding", "fragments, peerings, DNS links",
         [("Order", "stacks/apis first (its policy includes the app fragments), then every onboarding state"),
          ("Gateway keys", "each agent's product and subscription go with its onboarding state, so its key opens nothing; "
                           "the secret stays in the Key Vault and expires on its own (ADR-053)")]),
        ("o-d5", "apim", "platform_<env>_down", "stacks/gateway destroyed", "APIM + its private endpoint",
         [("Destroys", "APIM Standard v2, its private endpoint, telemetry settings, named values and roles"),
          ("Then", "soft-deleted for 48 hours")]),
        ("o-d6", "tag", "lab_down_<env>", "lab-state = down, last", "a failed teardown stays up",
         [("Why last", "a failed teardown stays up, so the next nightly run retries"), ("Decision", "ADR-029")]),
    ], 640, 306, 230, 260)
    for fid, a, b, note in (("o-df1", 290, 320, "next stage"), ("o-df2", 575, 640, "time order only: 01:30 UTC, then 02:00 UTC; lab-down does not wait"),
                            ("o-df3", 870, 900, "next stage"), ("o-df4", 1130, 1160, "next stage"), ("o-df5", 1390, 1420, "next stage")):
        d.flow(fid, [(a, 343), (b, 343)], "mgmt", speed=45, props=[("Order", note)])

    # ---------------------------------------------------------------- what goes, what stays
    d.container("o-goes", 20, 470, 570, 200, "plain", "Goes each night", icon="clock",
                props=[("Cost while down", "≈ $0 for the gateway"), ("Comes back with", "lab-up, then the agent's -up")])
    goes = [("o-g1", "containerapps", "01:30 · the agents' runtime: apps, smoke-test jobs, environment",
             f"{_env(DEV['app'])}, {_env(DEV['test_job'])} and the environment"),
            ("o-g2", "yaml", "02:00 · gateway config: the API and every onboarding state", "azure-openai, fragments and products per agent, peerings, DNS links"),
            ("o-g3", "apim", "02:00 · the gateway and its private endpoint", f"{_env(DEV['apim'])}, {_env(DEV['pe'][0])}")]
    for i, (rid, icon, label, val) in enumerate(goes):
        d.row(rid, 36, 516 + i * 44, icon, label, val=val, w=548, kind="Goes", props=[("When and what", label), ("Names", val)])
    d.container("o-stays", 600, 470, 1080, 200, "plain", "Stays while an environment is down", icon="lock",
                props=[("Always-on cost", f"≈ {_money(RATES['alwaysDay'])}/day: the Foundry and Key Vault private endpoints and the registry"),
                       ("Why", "lab-up finds everything again: no re-deployment of models, no new object IDs")])
    stays = [("o-s1", "vnet", "VNets, NSGs and ASGs", "the hub and landing zone VNets of the environment"),
             ("o-s2", "dnszone", "Private DNS zones", f"{DNS['dev'][0][0]} + the Foundry zones"),
             ("o-s3", "keyvault", "Managed identities, the landing zone's Key Vault", f"same object IDs · the gateway keys stay in {KV_ENV}"),
             ("o-s4", "foundry", "Foundry account + its private endpoint", f"models stay deployed · ≈ {_money(RATES['peDay'])}/day (endpoint)"),
             ("o-s5", "loganalytics", "Monitoring and the agent's workspace", f"{_env(DEV['law'])}, {_env(DEV['appi'])}, {_env(DEV['app_law'])}"),
             ("o-s6", "state", "State, registry, governance, budget, Entra app", f"{SHARED['state_sa']} · {SHARED['acr']} · app-aigw-<env>")]
    stay_extra = {"o-s3": [("Identities", "same object IDs: the onboarding files stay valid"),
                           ("Key Vault", f"{DEV['key_vault']}, {PROD['key_vault']} and their private endpoints "
                                         f"{_env(DEV['key_vault_pe'])} (≈ {_money(RATES['peDay'])}/day each): always on, like the "
                                         "VNet; the secrets stay, their keys dead once lab-down removed the subscriptions (ADR-053)")]}
    for i, (rid, icon, label, val) in enumerate(stays):
        d.row(rid, 616 + (i // 3) * 530, 516 + (i % 3) * 44, icon, label, val=val, w=520, kind="Stays",
              props=stay_extra.get(rid, [("What", label), ("Names", val)]))

    # ---------------------------------------------------------------- full teardown
    d.container("o-td", 20, 700, 1660, 160, "plain", "Full teardown, once — agents first, the bootstrap last", icon="rg",
                props=[("When", "when you are done with the lab, or before the trial ends"),
                       ("Pipeline", "none: lab-down removes the gateway layer only; the rest is destroyed stack by stack")])
    td = [("o-t1", "pipeline", "1 · Both down", "-down, then lab-down"),
          ("o-t2", "containerapps", "2 · Agent infra", "landing zones, identities"),
          ("o-t3", "yaml", "3 · Gateway config", "a plan shows nothing"),
          ("o-t4", "apim", "4 · Platform stacks", "ai-services → network"),
          ("o-t5", "policy", "5 · Governance", "the shared stack"),
          ("o-t6", "exemption", "6 · Purge", "soft-deleted APIM, Foundry"),
          ("o-t7", "acr", "7 · Registry", SHARED["acr"]),
          ("o-t8", "state", "8 · Bootstrap, last", "laptop · prevent_destroy")]
    td_extra = {"o-t2": [("Key Vault", "the landing zone's vault goes soft-deleted for 7 days; purge protection is on, so it is "
                                       "never purged, and a rebuild in those days recovers it (ADR-053)")],
                "o-t6": [("Not the Key Vault", "purge protection: Azure removes it when its 7 days end")],
                "o-t8": [("Guards", "three prevent_destroy blocks, deleted on purpose")]}
    for i, (nid, icon, label, val) in enumerate(td):
        d.node(nid, 36 + i * 205, 748, icon, label, val=val, w=190, kind="Teardown step",
               props=[("Step", label), ("What", val), *td_extra.get(nid, [])])
    for i in range(len(td) - 1):
        x = 36 + i * 205 + 190
        d.flow(f"o-tf{i + 1}", [(x, 779), (x + 15, 779)], "mgmt", speed=30, props=[("Order", "then")])
    return d


def _steps14():
    return [
        {"title": "lab-up: the platform comes up",
         "text": f"You run lab-up in {ADO['project']} for one environment, dev or prod (Platform only for the very first build). "
                 "It sets lab-state = up first, applies the five platform stacks, the gateway in two passes (created open, then "
                 "closed, or kept open for the Foundry entrance where foundry_agents_enabled), then gateway-config: every "
                 "landing-zone file and every agent's onboarding file first (each agent's state issues its gateway key and "
                 "writes it to the landing zone's Key Vault), then the API and its policy. Last, T9 and T2 prove from outside "
                 "that public access matches the switch and the internet gets nothing without a gateway key. About 10–15 "
                 "minutes; ≈ $1/hour per environment while up.",
         "focus": ["o-up-plat"], "flows": ["o-uf1", "o-uf2", "o-uf3"], "link": "#up", "linkText": "Bringing an environment up ↓"},
        {"title": "The agent follows in its own project",
         "text": f"lab-up knows no agent (ADR-047). The success of its stage lab_prove_<env> triggers agent-staff-assistant-up "
                 f"in {ADO['agent_project']}: it checks lab-state, takes the image digest behind env-<env> (prod falls back to "
                 "env-dev, the digest dev tested), deploys the landing zone and its agents by their digests (prod waits for "
                 "its approval) and runs each agent's smoke test in the landing zone VNet.",
         "focus": ["o-u4", "o-up-agent"], "flows": ["o-uf4", "o-uf5"], "link": "#up", "linkText": "The agent comes up ↓"},
        {"title": "The lab-state tag",
         "text": "lab-state (up | down) on rg-aiplz-net-<env>-eus2 says whether an environment is up (ADR-029). lab-up sets it "
                 "first, lab-down last. Every gate reads it: while an environment is down its CD stages skip with a warning "
                 "before any approval is asked, and the next lab-up applies the latest main.",
         "focus": ["o-u1", "o-u5", "o-d1", "o-d3", "o-d6"], "link": "#down", "linkText": "The lab-state tag ↓"},
        {"title": "01:30 UTC: the agent's runtime goes off",
         "text": f"Every night agent-staff-assistant-down runs in {ADO['agent_project']} for both environments, plain jobs "
                 "without approval (ADR-028). With runtime_enabled = false the app, the smoke-test job and the Container Apps "
                 "environment are removed; the VNet, the identities and the workspace stay. An environment that is already "
                 "down is skipped in about a minute.",
         "focus": ["o-dn-agent", "o-g1"], "flows": ["o-df1"], "link": "#down", "linkText": "Taking an environment down ↓"},
        {"title": "02:00 UTC: lab-down",
         "text": "lab-down takes both environments down as independent chains, without approval: the gate, then gateway-config "
                 "(the API first, because its policy includes the app fragments, then every onboarding state with its "
                 "product and subscription, so every gateway key dies), then the "
                 "platform's gateway stack (APIM Standard v2 and its private endpoint), and lab-state = down last, so a failed "
                 "teardown is retried the next night.",
         "focus": ["o-dn-plat", "o-g2", "o-g3"], "flows": ["o-df2", "o-df3", "o-df4", "o-df5"], "link": "#down",
         "linkText": "The stages, per environment ↓"},
        {"title": "What stays while down",
         "text": "VNets, NSGs and ASGs, the private DNS zones, the managed identities (same object IDs, so the onboarding files "
                 "stay valid), the landing zone's Key Vault with its private endpoint and the agents' secrets, the Foundry "
                 "account with its models and private endpoint, monitoring and the agent's workspace, "
                 f"the Entra app, the Terraform state, the shared registry, governance and the budget. Always on: ≈ "
                 f"{_money(RATES['alwaysDay'])}/day for the Foundry and Key Vault private endpoints and the registry.",
         "focus": ["o-stays"], "link": "#down", "linkText": "Goes and stays ↓"},
        {"title": "Back up next time",
         "text": "lab-up brings the environment back from the latest main; nothing is rebuilt by hand. The gateway deleted by "
                 "lab-down stays soft-deleted for 48 hours and the gateway stack recovers it instead of failing on its name "
                 "(not yet confirmed on a deployment); pass 1 opens it, pass 2 closes it unless the Foundry entrance keeps it open. Onboarding comes before the API, "
                 "because the apps' VNets and identities survived the night; it gives each agent a new gateway key, which the "
                 "agent reads from the Key Vault at run time.",
         "focus": ["o-g3", "o-u2", "o-u3", "o-s1", "o-s3"], "flows": ["o-uf1", "o-uf2"], "link": "#up",
         "linkText": "A soft-deleted gateway ↓"},
        {"title": "Full teardown: agents first",
         "text": "When you are done with the lab, or before the trial ends: take both environments down, destroy what is left of "
                 "the workload's landing zones (VNets, workspaces, identities, the Key Vault), check that gateway-config holds "
                 "nothing, then "
                 "destroy the platform stacks in reverse order: ai-services → identity → monitoring → network.",
         "focus": ["o-t1", "o-t2", "o-t3", "o-t4"], "flows": ["o-tf1", "o-tf2", "o-tf3"], "link": "#teardown",
         "linkText": "Full teardown ↓"},
        {"title": "Purge, then the bootstrap last",
         "text": "Then the shared governance stack; purge the soft-deleted APIM and Foundry by hand (purge on destroy is off in "
                 "the code), never the landing zone's Key Vault (purge protection: it goes after 7 days); remove the shared registry; last, from your laptop, the bootstrap: state, identities, connections "
                 "and both Azure DevOps projects, behind three prevent_destroy blocks you delete on purpose. After that no "
                 "Terraform state remains.",
         "focus": ["o-t5", "o-t6", "o-t7", "o-t8"], "flows": ["o-tf4", "o-tf5", "o-tf6", "o-tf7"], "link": "#teardown",
         "linkText": "Full teardown ↓"},
    ]


def p14():
    s = []
    s.append(("rhythm", "Daily rhythm", f"""
<p class="lead">Both environments are on demand: a gateway runs only while you study, and the nightly {c('lab-down')}
takes both down ({adr(25)}).</p>
{_fig_day()}
{table(["", "dev", "prod"], [
    ("Uptime", E(DEV['uptime']), E(PROD['uptime'])),
    ("Cost", E(DEV['cost_day']) + " · " + E(DEV['apim_cost']), E(PROD['cost_day']) + " · " + E(PROD['apim_cost'])),
    ("Gateway", E(DEV['apim_sku']), E(PROD['apim_sku'])),
    ("Created in", E(DEV['apim_create']) + f", so it can come and go ({adr(5)}, {adr(21)})",
     E(PROD['apim_create']) + f", the same way ({adr(6)})"),
    ("Approvals", "none: merges apply dev straight away", "every prod stage with changes waits for its approvers"),
])}
{steps_ol(
    f"Start a session: run {c('lab-up')} with environment {c('dev')} (section 2). It applies the latest main, so dev is what main says; "
    f"its last stage starts {c('agent-staff-assistant-up')} in {c(ADO['agent_project'])}, which brings the app up.",
    "Work in dev: merge to main and the CD pipelines apply dev without approval while dev is up.",
    f"When you need prod, run {c('lab-up')} with environment {c('prod')}, approve its stages and run the prod tests ({pg('13')}).",
    f"Finish: run {c('lab-down')} for each environment you brought up (section 3). If you forget, the 02:00 UTC run takes both down; "
    f"the app's runtime goes off with {c('agent-staff-assistant-down')} at 01:30 UTC (or run it by hand).",
    "Next morning, glance at the cost (section 6).",
)}
{call(f"While an environment is down, its CD stages skip with a warning instead of failing, before any approval is asked "
      f"({adr(29)}). Nothing is lost: {c('lab-up')} applies the latest main when you bring it back.")}"""))

    prod_envs = ", ".join(f"{c(e)} ({E(a)})" for e, a in ADO_ENVS if a != "none")
    up_stages = table(["#", "Stage", "What it does"], [
        ("1", c("lab_up_<env>"), "sets the tag " + c("lab-state = up") + " first, with the platform apply identity"),
        ("2", "platform (5 stages)", "network → monitoring → identity → ai-services → gateway; the gateway's apply job applies "
              "up to twice: pass 1 creates APIM open, pass 2 closes it, or keeps it open for the Foundry entrance where "
              "foundry_agents_enabled (" + adr(35) + ", " + adr(50) + "). A gateway soft-deleted by lab-down is "
              "recovered, not recreated"),
        ("3", "gateway-config", "one Terraform state per landing-zone file (peerings, DNS link), then one per agent file "
              "(fragment) → the API and its policy → destroy states whose file is gone: agents, then landing zones ("
              + adr(37) + ", " + adr(52) + "). The landing zones' VNets and the agents' identities survived lab-down, so "
              "onboarding comes before the agents. Each agent's state also issues its " + term("gateway key") + " and writes "
              "it to the landing zone's " + term("Key Vault") + " (" + adr(53) + ")"),
        ("4", c("lab_prove_<env>"), "“T2 + T9 from outside”: " + c("t9_gateway_public_access.py") + " and "
              + c("t2_public_refused.py") + " with " + c("--require-up") + ". It runs only if nothing before it failed, and "
              "its success starts each agent project's " + c("-up") + " (" + adr(47) + ")"),
    ])
    agent_stages = table(["#", "Stage (agent-staff-assistant-up, project " + E(ADO['agent_project']) + ")", "What it does"], [
        ("1", c("agent_gate_<env>"), "reads lab-state: the environment must be up. With " + c("environment: auto") + " only "
              "the chain of the triggering lab-up stage runs (labUpDev → dev, labUpProd → prod)"),
        ("2", c("agent_<env>_image"), "the image: the digest behind " + c("env-<env>") + " (prod falls back to "
              + c("env-dev") + ", the digest dev tested)"),
        ("3", c("plan_agent_<env>_infra") + ", " + c("apply_agent_<env>_infra"), "the landing zone, app and smoke-test job, "
              "by digest; prod waits for the " + c("agent-staff-assistant-prod") + " approval"),
        ("4", c("agent_<env>_smoke"), "the in-VNet smoke test (" + pg('13') + "); it moves no image tag"),
    ])
    tags = table(["Image tag", "Moved by", "Read by"], [
        (c("env-dev"), "agent-staff-assistant-cd, after a green dev smoke test",
         "agent-staff-assistant-up dev; -up prod while there is no env-prod yet"),
        (c("env-prod"), "agent-staff-assistant-cd, after a green prod smoke test", "agent-staff-assistant-up prod"),
        (c("<BuildId>"), "agent-staff-assistant-cd's build stage pushes it", "the CD run that built it (by digest)"),
    ])
    s.append(("up", "Bringing an environment up", f"""
{chips("Azure DevOps: " + c("lab-up") + " · environment: " + c("dev") + " | " + c("prod"), "you", "≈ $1/hour per environment while up",
       "prod: an approver", E(UPDOWN_TIME))}
<p class="lead">{E(PIPE['lab-up'][3])}.</p>
{table(["Parameter", "Values", "What it does"], [
    (c("environment"), c("dev") + " | " + c("prod"), "the one environment to bring up"),
    (c("platformOnly"), c("false") + " (default) | " + c("true"), "“Platform only (first build, guide 2.5)”: sets lab-state = up and applies only the platform; the gateway-config and agent CD pipelines then run one by one (" + pg('12') + "), and no agent's -up is started"),
])}
<h3>The stages, in order</h3>
<p>{c('aiplz-platform/pipelines/lab-up.yml')} checks out the latest main of the platform project's two repositories,
{c('aiplz-platform')} and {c('aiplz-gateway-config')}, and runs each one's own {c('pipelines/stages/deploy.yml')}. It
knows no agent ({adr(47)}). In prod every stage whose saved plan has changes waits for its environment's approval; a
stage with no changes applies nothing and asks nothing ({adr(33)}).</p>
{up_stages}
<h3>The agent comes up in its own project</h3>
<p>{c('agent-staff-assistant/pipelines/agent-staff-assistant-up.yml')} has two {term('Pipeline completion trigger', 'pipeline resources')}
on lab-up in {c(ADO['project'])}, {c('labUpDev')} and {c('labUpProd')}, each filtered to one stage
({c('lab_prove_dev')}, {c('lab_prove_prod')}). Its job token, the {term('Project build identity', 'project build identity')}
{c(ADO['build_identity'])}, is a Reader of {c(ADO['project'])} (the bootstrap adds it): enough to see lab-up and to read the
shared templates and module sources, while its job scope stays limited to {c(ADO['agent_project'])}. You can also run it by
hand, with {c('environment')} {c('auto')} (the default: dev when run by hand), {c('dev')} or {c('prod')}.</p>
{agent_stages}
<h3>Which image comes up</h3>
<p>Neither lab-up nor agent-staff-assistant-up builds: -up deploys a digest that has already passed a smoke test
({adr(12)}). The agent CD tags it:</p>
{tags}
{call("No tag yet (the agent CD has never had a green dev smoke test): agent-staff-assistant-up builds the landing zone with "
      "its runtime off and warns. Run agent-staff-assistant-cd once, then agent-staff-assistant-up again (by hand, "
      "environment dev).")}
<h3>A soft-deleted gateway</h3>
<p>lab-down deletes the gateway, and Azure keeps it soft-deleted for 48 hours. The gateway stack's provider is set to
<b>recover</b> it ({c('recover_soft_deleted = true')}) instead of failing on its name; purging on destroy is off, because it
needs a subscription-scoped right the pipeline identities do not have. Not yet confirmed on a deployment: that a lab-up
after a lab-down recovers the service, then pass 1 opens and pass 2 closes it (or keeps it open for the Foundry entrance).</p>
<h3>Gateway keys</h3>
<p>Every call to the gateway needs the agent's token and its own {term('gateway key')} ({adr(53)}). Each agent's onboarding
state creates its product and subscription {c('aiplz-<app>')} and writes the key to the secret {c('aiplz-gateway-key-<app>')}
in the landing zone's {term('Key Vault')} ({c(DEV['key_vault'])}, {c(PROD['key_vault'])}), or into the Foundry project's
connection. lab-down destroys every onboarding state, so a lab-up after a lab-down issues new keys and overwrites the
secrets. Where an environment stays up, the key is regenerated every 60 days at the next gateway-config apply of that
agent's state, or at once when its onboarding file raises {c('key_generation')}: {pg('12', 'Rotate a gateway key, chapter 4 of the setup guide', 'rotate-key')}.
The secret's expiry is the rotation time plus 90 days. The agent reads its key at run time; after a 401
{c('subscription_key_invalid')} it reads the secret again and retries, so a new key costs one refused call, no restart.
The smoke job reads the key at the start of every run ({test_link('T1')}, {test_link('T14')}).</p>
{todos(
    todo("up-dev", "For prod, check dev first",
         f"<p>Bring dev up and see the smoke test pass there: prod should run what dev has already tested.</p>"),
    todo("up-run", "Run <b>lab-up</b> for the environment",
         f"<p>{path('Pipelines', 'lab-up', 'Run pipeline', 'environment: dev or prod', 'Run')}. Or from a terminal (once "
         "the bootstrap has created the pipeline, " + pg("12", "setup step 2.2", "s2-2") + "):</p>"
         + cmd(f"az pipelines run --name lab-up --parameters environment=dev "
               f"--org \"https://dev.azure.com/$ADO_ORG\" --project {ADO['project']}")),
    todo("up-agent", "Check <b>agent-staff-assistant-up</b> started in " + c(ADO['agent_project']),
         f"<p>{path(ADO['agent_project'], 'Pipelines', 'agent-staff-assistant-up')}: a run triggered by lab-up appears "
         "when “T2 + T9 from outside” has passed. None? See " + pg('14', 'Troubleshooting', 'trouble') + ", and meanwhile "
         "run it by hand:</p>"
         + cmd(f"az pipelines run --name agent-staff-assistant-up --parameters environment=dev "
               f"--org \"https://dev.azure.com/$ADO_ORG\" --project {ADO['agent_project']}")),
    todo("up-approve", "For prod: approve the stages when Azure DevOps asks",
         f"<p>The prod environments have approvers: {prod_envs}. The agent's approval is asked in its own run, in "
         f"{c(ADO['agent_project'])}. Each approval page says to read the plan summary of the stage first. Dev stages run "
         "without approval.</p>"),
    todo("up-pass2", "Watch the gateway's second pass",
         f"<p>The gateway stage's apply job applies, re-plans and applies again while changes remain: pass 1 creates APIM "
         f"Standard v2 with public access on (Azure rejects creating it closed); with <code>foundry_agents_enabled</code> "
         f"(dev and prod in the lab) it stays on for the Foundry entrance ({adr(50)}), without it pass 2 closes it — in dev "
         f"and in prod alike. {test_link('T9')} proves that public access matches the switch.</p>"),
    todo("up-smoke", "Check the two last stages passed",
         f"<p>“T2 + T9 from outside”, the last stage of lab-up, and the smoke test ({test_link('T1')}, "
         f"{test_link('T3')}–{test_link('T6')}, {test_link('T8')}, {test_link('T11')}, {test_link('T14')}), the last stage of "
         f"agent-staff-assistant-up.</p>"),
    todo("up-tests", "Run T7, T10 and T11's log check for that environment", f"<p>From your terminal ({pg('13')}).</p>"),
    todo("up-note", "Note the time", "<p>Each environment costs ≈ $1/hour until it is down.</p>"),
)}"""))

    down_stages = table(["#", "Stage", "What it does"], [
        ("1", c("lab_gate_<env>"), "reads lab-state; an environment that is already down is skipped (≈ 1 minute) unless " + c("force")),
        ("2", c("gwcfg_<env>_down"), "destroys " + c("stacks/apis") + " first (its API policy includes the app fragments), "
              "then every onboarding state: fragments, peerings, DNS links"),
        ("3", c("platform_<env>_down"), "destroys " + c("stacks/gateway") + ": APIM and its private endpoint, with their "
              "telemetry settings, named values and roles"),
        ("4", c("lab_down_<env>"), "sets " + c("lab-state = down") + " last: a failed teardown stays up, so the next nightly run retries"),
    ])
    agent_down_stages = table(["#", "Stage (agent-staff-assistant-down, project " + E(ADO['agent_project']) + ")", "What it does"], [
        ("1", c("agent_gate_<env>"), "reads lab-state with the agent's apply identity; already down: skipped unless " + c("force")),
        ("2", c("agent_<env>_down"), "applies the agent's infra with " + c("runtime_enabled=false") + ": the Container Apps "
              "environment, app and job are removed; VNet, identities and its workspace stay"),
    ])
    s.append(("down", "Taking an environment down", f"""
{chips("Azure DevOps: " + c("lab-down") + " · environment: " + c("both") + " | " + c("dev") + " | " + c("prod"), "the schedule, or you",
       "stops ≈ $1/hour per environment", time=E(UPDOWN_TIME) + " (≈ 1 min if already down)")}
<p class="lead">{E(PIPE['lab-down'][3])}. Trigger: {E(PIPE['lab-down'][2])}.</p>
{table(["Parameter or trigger", "Values", "What it does"], [
    (c("environment"), c("both") + " (default) | " + c("dev") + " | " + c("prod"), "which environments to take down; dev and prod run as independent chains, so a failure in one does not stop the other"),
    (c("force"), c("false") + " (default) | " + c("true"), "“Tear down even if lab-state says down”"),
    ("schedule", c('cron "0 2 * * *"') + " on main, " + c("always: true"), "02:00 UTC every night, both environments, even when main has not changed"),
    ("agent-staff-assistant-down", c('cron "30 1 * * *"') + " on main, " + c("always: true") + "; the same " + c("environment")
     + " and " + c("force"), "01:30 UTC every night in " + c(ADO['agent_project']) + ", half an hour before lab-down: the app's runtime off"),
])}
<h3>The stages, per environment</h3>
<p>Every job is a plain job with the repository's apply connection, not a deployment job, so nothing waits for an approval
({adr(28)}). The prod apply connections are protected instead: only runs of main may use them, and only the pipelines that
need them ({pg('11', 'Security, privacy & guardrails', 'identity')}). lab-down knows no agent ({adr(47)}): each agent project turns its
own runtime off first.</p>
{agent_down_stages}
{down_stages}
<h3>The lab-state tag</h3>
<p>{E(SHARED['lab_state_tag'])}. Every pipeline identity can read it (Reader on that resource group); only the platform apply
identity writes it. A missing or unknown value counts as down. CD gates read it and skip a down environment with a warning
before any approval is asked ({adr(29)}).</p>
{table(["Goes (in this order), per environment", "Stays"], [
    ("01:30 UTC, agent-staff-assistant-down: the agent runtime " + c(_env(DEV['app'])) + ", " + c(_env(DEV['test_job'])) + ", "
     + c(_env(DEV['aca_env'])),
     "the VNets " + c(_env(NET['dev']['hub']['vnet'])) + ", " + c(_env(NET['dev']['app']['vnet'])) + ", with their NSGs and ASGs"),
    ("02:00 UTC, lab-down: 1. gateway-config: the API " + c("azure-openai") + ", its backends and shared fragments; then each "
     "agent's onboarding state (fragment " + c("app-<app>") + ", product and subscription " + c("aiplz-<app>") + ": its "
     "gateway key) and each landing zone's (peerings, DNS links)",
     "the private DNS zones (" + c(DNS['dev'][0][0]) + " and the Foundry zones) in " + c(_env(NET['dev']['hub']['rg']))),
    ("2. platform gateway: " + c(_env(DEV['apim'])) + " and its private endpoint " + c(_env(DEV['pe'][0])),
     "the managed identities: " + c(_env(DEV['app_identity'])) + " keeps its object ID, so the onboarding file stays valid; "
     "the landing zone's Key Vault " + c(KV_ENV) + " with its private endpoint " + c(_env(DEV['key_vault_pe'])) + " and the "
     "agents' secrets"),
    ("3. lab-state = down", "the Foundry account " + c(_env(DEV['foundry'])) + " and its private endpoint " + c(_env(DEV['pe'][1]))),
    ("", "monitoring (" + c(_env(DEV['law'])) + ", " + c(_env(DEV['appi'])) + ", the workbook), the agent's workspace "
         + c(_env(DEV['app_law'])) + ", the Entra app " + c("app-aigw-<env>")),
    ("", "the Terraform state (all four containers), the shared registry " + c(SHARED['acr']) + ", governance and the budget"),
])}
{call(f"Each night both gateways and their private endpoints go. The Foundry accounts and the landing zones' Key Vaults stay, "
      f"with their private endpoints (≈ {_money(RATES['peDay'])}/day each; with the registry, the ≈ "
      f"{_money(RATES['alwaysDay'])}/day always-on line of the {pg('10', 'credit plan', 'cost')}), so models need no "
      f"re-deployment and the gateway finds them again on the next lab-up.")}
{call(f"The gateway keys go dead each night: lab-down removes every agent's product and subscription with its onboarding "
      f"state. The secrets stay in the Key Vault, because the management plane has no secret delete; they open nothing and "
      f"expire on their own, and the next lab-up overwrites them ({adr(53)}). Offboarding an agent leaves its secret the same way.")}
{call(f"A lab-down you run by hand leaves the app's runtime on until 01:30 UTC: with its gateway gone it can reach no model, "
      f"and scaled to zero it costs ≈ $0. To switch it off at once, run {c('agent-staff-assistant-down')} in "
      f"{c(ADO['agent_project'])} too ({adr(47)}).")}
{todos(
    todo("down-run", "Run <b>lab-down</b> for each environment you brought up",
         f"<p>{path(ADO['project'], 'Pipelines', 'lab-down', 'Run pipeline', 'environment: both, dev or prod', 'Run')}. "
         f"Optional, first: {path(ADO['agent_project'], 'Pipelines', 'agent-staff-assistant-down', 'Run pipeline')} with the "
         "same environment.</p>"),
    todo("down-check", "Check no gateway is left",
         cmd("az apim list --query \"[].{name:name, sku:sku.name}\" -o table     # expect nothing when both environments are down")),
    todo("down-night", "Check the nightly runs happened",
         "<p>Next morning, the run history of agent-staff-assistant-down (" + c(ADO['agent_project']) + ") shows the 01:30 "
         "UTC run and lab-down (" + c(ADO['project']) + ") the 02:00 UTC run, each for dev and prod. Both schedules have "
         "<code>always: true</code>, so they run even when main has not changed.</p>"),
)}"""))

    s.append(("teardown", "Full teardown", f"""
<p class="lead">When you are finished with the lab, or before the trial ends. Reverse order of the build: apps first,
the bootstrap last.</p>
{call("The code has no full-teardown pipeline: lab-down removes the gateway layer only. Destroy the remaining stacks one by one, in the order below, each with <code>terraform destroy</code> against its own state, and the bootstrap last from your laptop (aiplz-platform/bootstrap/README.md). The order matters: apps first, then what they depend on.")}
{todos(
    todo("td-down", "Take both environments down",
         f"<p>{c('agent-staff-assistant-down')} for both in {c(ADO['agent_project'])} (or wait for its 01:30 UTC run), then "
         f"{c('lab-down')} for both in {c(ADO['project'])} (section 3). The agents' runtimes, the gateway-config and both gateways "
         "are then gone already.</p>"),
    todo("td-agent", "Destroy what is left of the workload's landing zones",
         f"<p>{c('agent-staff-assistant')} infra, dev and prod: the landing zone VNets {c(NET['dev']['app']['vnet'])}, "
         f"{c(NET['prod']['app']['vnet'])}, their workspaces, the agents' identities {c(DEV['app_identity'])}, "
         f"{c(PROD['app_identity'])} (and the probe identities), the Key Vaults {c(DEV['key_vault'])} and "
         f"{c(PROD['key_vault'])} with their private endpoints and, where one was added, the Foundry resource and its "
         "projects. A destroyed Key Vault stays soft-deleted for 7 days with purge protection on: it cannot be purged, "
         "and a rebuild in those days recovers it under the same name (the agent apply identities hold aiplz Deleted Key "
         "Vault Reader).</p>"),
    todo("td-gwcfg", "Check gateway-config holds nothing",
         "<p>lab-down already destroyed the APIs, every agent's onboarding state and every landing-zone state in both "
         "environments; a plan "
         "should show nothing to destroy. The agents' gateway-key secrets were never deleted (the management plane has no "
         "secret delete): with their subscriptions gone they open nothing, and they go with their Key Vault.</p>"),
    todo("td-platform", "Destroy platform dev and prod, in reverse stack order",
         "<p>gateway (already off) → ai-services → identity → monitoring → network, then the shared governance stack.</p>"),
    todo("td-purge", "Purge soft-deleted APIM and Foundry",
         f"<p>Deleted APIM services and Foundry accounts are kept in a {term('Soft delete / purge', 'soft-deleted')} state for "
         "48 hours, holding their names (and Foundry its model quota). Purge on destroy is off in the code "
         "(<code>purge_soft_deleted_on_destroy = false</code>: it needs a subscription-scoped right the pipeline identities do "
         "not have), so purge by hand. Never purge a landing zone's Key Vault: purge protection is on, and Azure removes it "
         "when its 7 days of soft delete end.</p>"
         + cmd(f"""
az apim deletedservice list -o table
az apim deletedservice purge --service-name "{DEV['apim'].replace(SFX, '$SFX')}" --location {SUB['region_code']}
az cognitiveservices account list-deleted --query "[].{{name:name, location:location, id:id}}" -o table
FOUNDRY_RG=...   # the resource group shown in the id column above
az cognitiveservices account purge --name "{DEV['foundry'].replace(SFX, '$SFX')}" --resource-group "$FOUNDRY_RG" --location {SUB['region_code']}
""", "Terminal · purge (the same for prod names)")),
    todo("td-shared", "Remove the shared registry", f"<p>{c(SHARED['acr'])} in {c(SHARED['rg_app_shared'])}.</p>"),
    todo("td-bootstrap", "Last, from your laptop: the bootstrap",
         f"<p>State storage {c(SHARED['state_sa'])} ({c(SHARED['rg_state'])}), pipeline identities, service connections and the "
         f"Azure DevOps objects of both projects, {c(ADO['project'])} and {c(ADO['agent_project'])}. Three "
         f"{c('prevent_destroy')} blocks guard them: two in {c('bootstrap/state-storage.tf')} (the state account and its "
         f"containers) and one on {c('azuredevops_project.workload')} in {c('bootstrap/devops-project.tf')} "
         f"(each agent workload's project: deleting it deletes the workload's repository and run history, {adr(47)}). Keep a clone of "
         f"every repository, delete the three blocks on purpose, then run {c('terraform destroy')}. After this no Terraform "
         "state remains: do it only when you are done for good.</p>"),
    todo("td-check", "Check nothing is left",
         cmd("az group list --query \"[?starts_with(name, 'rg-aiplz') || starts_with(name, 'rg-agent-sta')].name\" -o tsv   # expect nothing\n"
             "az keyvault list-deleted --query \"[].name\" -o tsv   # the landing zones' Key Vaults, until their 7 days end")
         + "<p>Azure may leave <code>NetworkWatcherRG</code>; it is free. In " + E(ADO['url']) + " neither project, "
           + c(ADO['project']) + " nor " + c(ADO['agent_project']) + ", is listed any more.</p>"),
)}"""))

    s.append(("rebuild", "Rebuild", f"""
<p class="lead">The same steps as the first build ({pg('12')}), in the same order — dev, for example, comes up with
{c('lab-up')} and <b>Platform only</b>, then the gateway-config CD (in {c(ADO['project'])}) and the agent CD (in
{c(ADO['agent_project'])}) run one by one. A rebuild after a full teardown takes minutes per
stack, not hours: APIM Standard v2 is created in {E(DEV['apim_create'])}. After a nightly {c('lab-down')} you do not
rebuild at all — {c('lab-up')} brings the environment back and starts the agent's {c('-up')} (section 2).</p>
{todos(
    todo("rb-names", "Confirm the old names are free", "<p>Nothing left in the purge lists (section 4). The names are "
         "derived from the subscription ID, so a rebuild in the same subscription asks for the same names (" + adr(32) + "). "
         "The landing zones' Key Vaults are the exception: within their 7 days of soft delete the agent's infra apply "
         "recovers each vault under its old name, and its onboarding state writes a new key into it (" + adr(53) + ").</p>"),
    todo("rb-platform", "Platform dev: lab-up dev with Platform only",
         f"<p>Creating APIM Standard v2 takes {E(DEV['apim_create'])}, well inside the 60-minute job limit. Pass 2 closes public "
         f"access ({test_link('T9')}).</p>"),
    todo("rb-ids", "Update the onboarding files with the new object IDs",
         "<p>Recreated identities have new object IDs: each agent's " + c("object_id") + " in its onboarding file (here "
         + c("onboarding/dev/staff-assistant.yaml") + ") must be filled again after the workload's first apply (its Terraform "
         "output " + c("onboarding") + "). The landing-zone file keeps its VNet ID: same name, same ID.</p>"),
    todo("rb-tests", "Run the catalogue in dev, then in prod after lab-up prod (T12 where the workload has a Foundry "
         "agent, T13 where the usage pipeline is on)", f"<p>{pg('13')}.</p>"),
)}"""))

    s.append(("credit", "Credit watch", f"""
{table(["Where", "What you see"], [
    (path("Cost Management + Billing", "Azure credits"), "remaining credit and its end date"),
    (path("Cost Management", "Cost analysis"), "daily cost by resource group; group by resource to find a surprise"),
    (path("Cost Management", "Budgets"), E(SHARED['budget'])),
])}
<ul>
<li><b>When the credit is used up or the 30 days end</b>: the spending limit is on, so Azure disables the subscription —
services stop, nothing is billed. Pipelines then fail to deploy; Azure DevOps itself keeps working.</li>
<li><b>Upgrading to pay-as-you-go</b> keeps the resources and the remaining credit (until the credit's own end date); billing
starts only after the credit.</li>
<li>Try a plan in the {pg('10', 'credit calculator', 'calc')} first.</li>
</ul>
{todos(
    todo("cr-date", "Write down the trial's end date", "<p>Cost Management + Billing → Azure credits (" + pg("12", "setup step 1.7", "s1-7") + ").</p>"),
    todo("cr-week", "Check the remaining credit each week"),
)}"""))

    trouble = [
        ("A CD stage skipped with a warning",
         "Its environment is down (after lab-down or the nightly run): stages skip rather than fail.",
         "Expected. Run " + c("lab-up") + " for that environment when you need it: it applies the latest main."),
        (test_link("T2") + " or " + test_link("T9") + " fails in lab-up's last stage",
         "T9: public access does not match foundry_agents_enabled (with the switch off, pass 2 did not run or failed, so the "
         "gateway is still open). T2: without a key, /openai or /foundry/openai answered something other than 401 "
         "subscription_key_missing.",
         "Read the gateway stage's apply log, then run " + c("lab-up") + " again: the existence probe finds the gateway and, "
         "with the switch off, closes it; for T2 check that gateway-config applied the APIs, which require a gateway key on both "
         "entrances (" + adr(53) + "). Nightly lab-down removes "
         "an open gateway anyway. lab-up does not start the agent's -up while that stage fails."),
        ("agent-staff-assistant-up did not start after lab-up",
         "Platform only was ticked (lab-up then has no lab_prove_&lt;env&gt; stage); lab_prove_&lt;env&gt; failed or was skipped; "
         "the first run across projects waits for a <b>Permit</b>; or " + c(ADO['build_identity']) + " is not a Reader of "
         + c(ADO['project']) + ", so it cannot see lab-up.",
         "Check lab-up's last stage. In " + c(ADO['agent_project']) + ", open the -up pipeline: a waiting run shows a banner, "
         "<b>Permit</b> it. Check " + path(ADO['project'], "Project settings", "Permissions", "Readers", "Members")
         + " lists the build identity; if not, add it by hand (" + c("aiplz-platform/bootstrap/README.md") + "). Meanwhile run "
         "agent-staff-assistant-up by hand (section 2)."),
        ("agent-staff-assistant-up warns: no image tagged env-dev or env-prod yet",
         "The agent CD has never had a green smoke test, so -up built the landing zone with its runtime off.",
         "Run " + c("agent-staff-assistant-cd") + " once (its green dev smoke test tags env-dev), then "
         + c("agent-staff-assistant-up") + " again."),
        ("A stage stops at the 60-minute job limit",
         "A stage normally takes minutes, so something is stuck: often a soft-deleted name or a quota error (below).",
         "Fix the cause, then run the stage again: Terraform may need " + c("terraform import") + " for a half-created resource, and "
         + c("terraform force-unlock") + " if the state lease is still held. Fallback: the free self-hosted job ("
         + E(ADO['self_hosted']) + ") has no 60-minute cap."),
        ("Create fails: the APIM or Foundry name is soft-deleted",
         "A previous destroy (or a portal delete) left it in soft-delete for 48 hours.",
         "APIM: lab-up recovers it by itself (not yet confirmed on a deployment); if that fails, purge it (section 4) and run again. Foundry: lab-down keeps it, so this happens only after a full teardown; purge it (section 4)."),
        ("Quota error on a model deployment",
         "Capacity over the trial's quota, or a soft-deleted Foundry account still holding quota.",
         "Check the split: " + "; ".join(E(f"{m} {q} ({s_})") for m, _, q, s_ in QUOTA[:2]) + ". Purge old accounts."),
        ("The gateway name does not resolve from the app",
         "The environment is down (no gateway, no private endpoint, no record); or the gateway's private zone is not linked to the landing zone VNet, or its A record is missing.",
         "Check the environment is up first; the smoke test's DNS check names the addresses it got. Then the zone " + c(DNS['dev'][0][0]) + " of that environment (dev and prod each have one): "
         "its link to the landing zone VNet, the gateway's A record (made with the private endpoint), and that the peering is Connected (" + pg('04', '04') + ")."),
        ("403 from Foundry or the gateway",
         "The caller is not onboarded (403), content safety blocked the prompt (403 with reason), the call went to Foundry directly, or APIM's identity lacks its role.",
         "Read the error code in the body (" + adr(40) + "): caller_not_onboarded, subscription_mismatch (the gateway key "
         "belongs to another agent), model_not_allowed, token_quota or content_blocked. For Foundry: APIM's identity needs "
         "Cognitive Services OpenAI User; new role assignments can take minutes."),
        ("401 from the gateway",
         "subscription_key_missing: the call carried no gateway key; subscription_key_invalid: a wrong, rotated or other "
         "entrance's key; unauthorized: no token, or one for the wrong audience.",
         "An agent reads its key again after one subscription_key_invalid and retries; if it keeps failing, check that its "
         "onboarding state wrote the secret (a new version in the landing zone's Key Vault after the last lab-up or rotation) "
         "and that the agent can read it (" + pg('12', 'Rotate a gateway key', 'rotate-key') + ", " + adr(53) + ")."),
        ("503 pii_check_unavailable on every chat or embeddings call",
         "The gateway's PII step cannot reach Azure AI Language on the Foundry account: the private endpoint or its DNS, APIM's "
         "Cognitive Services User role, or the service itself. The step fails closed by design (" + adr(48) + ").",
         "Check the Foundry account and " + c("pe-aif-aiplz-<env>") + " first; the gateway's trace with source " + c("aiplz-pii")
         + " names what Language answered. Apps in " + c("pii_mode: off") + " are not affected."),
        ("429 earlier than expected",
         f"The per-app limit ({TPM_LIMIT:,} tokens/minute, {MONTH_LIMIT:,}/month) is shared by every call of the app; or the deployment's own capacity.",
         "Respect Retry-After; check the 429 query (" + pg('10', '10', 'queries') + "); raise the limit by a pull request to the agent's onboarding file."),
        ("The nightly lab-down did not run",
         "Not an unchanged main: the schedule in " + c("lab-down.yml") + " has " + c("always: true") + ". More likely the pipeline does not exist yet, or a schedule set in the Azure DevOps UI overrides the YAML one.",
         "Check the pipeline's triggers in Azure DevOps; run it by hand meanwhile."),
        ("The nightly agent-staff-assistant-down did not run (the app stays on)",
         "The same causes as lab-down's: its schedule (" + c('cron "30 1 * * *"') + ", " + c("always: true") + ") lives in "
         + c("agent-staff-assistant-down.yml") + "; the pipeline may not exist yet in " + c(ADO['agent_project'])
         + ", or a UI schedule overrides it. lab-down does not wait for it: after 02:00 the app has no gateway, costs ≈ $0 "
         "scaled to zero, and is turned off the next night.",
         "Check its triggers in " + c(ADO['agent_project']) + "; run it by hand (environment both) meanwhile."),
        ("Hosted minutes running low", E(ADO['grant']), "Check " + path("Organization settings", "Pipelines", "Parallel jobs") + "; skip prod sessions or use the self-hosted fallback."),
    ]
    s.append(("trouble", "Troubleshooting", f"""
{table(["Symptom", "Likely cause", "What to do"], trouble)}
<p><b>Next:</b> {pg('15')} — every decision behind the lab.</p>"""))

    notes = f"""<p>One environment is drawn; dev and prod each come up on their own, and the nightly runs take both down.
Two Azure DevOps projects take part ({adr(47)}): the platform's lab-up and lab-down, and the agent's own -up and -down.
Grey: pipeline stages in order. Hover a stage for what it does.</p>
<ul><li>Nothing that holds an identity or an address goes at night, so lab-up finds everything again.</li>
<li>The full teardown at the bottom is done once, when you are finished with the lab.</li></ul>
{talk("Switching a costly tier off every night and proving it comes back the same is a cost control a hospital's FinOps team understands.",
      "Teardown without approval, but prod connections usable only from main, keeps the safety net fast and still controlled.",
      "In production the gateways stay up around the clock: lab-up and lab-down exist because the lab runs on a trial credit.")}
<p><b>Next:</b> {pg("15")} — every decision behind the lab.</p>"""
    return page(
        "14-operate-and-teardown.html", "Operate & teardown",
        "Running the lab day to day: both environments on demand with lab-up and lab-down (the agent follows with its own "
        "-up and -down), the nightly safety net, full teardown and rebuild, watching the credit, and what to do when "
        "something goes wrong. Walkthrough: one day and night, then the teardown order.",
        _hero14(), _steps14(), boxes=("zone",), flows=("mgmt",), notes=notes, sections=s, learn=[
            "The daily rhythm: bring dev up for a session, prod only when you need it, and take them down after",
            f"How lab-up and lab-down ({ADO['project']}) and the agent's -up and -down ({ADO['agent_project']}) work together: parameters, "
            "stages in order, the lab-state tag and the image tags",
            "What stays while an environment is down (the landing zone's Key Vault too), and how a soft-deleted gateway comes back",
            "The full teardown order, and why soft-deleted APIM and Foundry must be purged",
            "What happens when the trial's credit or 30 days run out",
            "Fixes for the problems you are most likely to meet",
        ],
        sources="Sources: data.py (RES, PIPELINES, MINUTES, SHARED, QUOTA, DNS, COST, ADO); code: aiplz-platform pipelines/lab-up.yml, "
                "lab-down.yml, stages/, README.md, scripts/lab_state.py, scripts/image_tags.py, stacks/gateway/providers.tf, "
                "bootstrap/README.md and devops-project.tf; aiplz-gateway-config pipelines/stages/deploy.yml and "
                "modules/app-onboarding/gateway-key.tf; agent-staff-assistant pipelines/agent-staff-assistant-up.yml and "
                "agent-staff-assistant-down.yml; ADR-005, 006, 012, 021, 025, 028, 029, 033, 035, 047, 053.")
