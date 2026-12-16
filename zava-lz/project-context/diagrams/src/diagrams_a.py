"""01 platform overview, 02 management groups and policy."""
from lib import D, page
from data import TENANT, SUBS, SPOKES, HUB, DEVOPS, SFX


def mini_vnet(d, id_, x, y, w, h, name, cidr, nodes, planned=False, props=None, grid=False):
    d.container(id_, x, y, w, h, "vnet", name, val=cidr, icon="vnet", cls="c-planned" if planned else "",
                props=(props or []) + [("Address space", cidr)])
    n = len(nodes)
    one_row = n <= 4 and not grid
    nw = (w - 16 - (n - 1) * 5) / n if one_row else (w - 16 - 5) / 2
    for i, (nid, icon, label, val, nprops) in enumerate(nodes):
        if one_row:
            nx, ny = x + 8 + i * (nw + 5), y + 42
        else:
            nx, ny = x + 8 + (i % 2) * (nw + 5), y + 42 + (i // 2) * 66
        d.node(nid, nx, ny, icon, label, val=val, w=nw, props=nprops, off=planned)


def d01():
    d = D(1660, 1180)
    d.container("tenant", 10, 10, 1640, 1160, "tenant", "Zava — Microsoft Entra tenant", icon="entra",
                val=f"{TENANT['domain']} · {TENANT['id']} · {TENANT['licence']}",
                props=[("Tenant ID", TENANT["id"]), ("Domain", TENANT["domain"]), ("Licence", TENANT["licence"]),
                       ("Operator account", TENANT["account"]), ("Region", "East US 2 primary; Central US designed")])

    # ---- left lane: Entra + Azure DevOps + status
    d.container("entra", 25, 62, 250, 330, "plain", "Microsoft Entra ID", icon="entra", sub="identity/ + identity/assignments/")
    rows = [
        ("groups", "group", "10 persona groups", "Platform-Owners … Auditors",
         [("Groups", "Platform-Owners, Platform-Contributors, Network-Ops, Security-Ops, AI-Platform-Ops, App-ska-Owners, App-ska-Devs, FinOps-Readers, Auditors, Agent-Portal-Users"), ("Type", "security, cloud-only"), ("ADR", "platform 0053, 0105")]),
        ("app-aigw", "app", "app-aigw-dev / -prod", "Model/MCP/Agent.Invoke",
         [("App roles", "Model.Invoke, MCP.Invoke, Agent.Invoke"), ("Scope", "access_as_user"), ("Identifier", "api://<client-id>"), ("Assignment", "required"), ("ADR", "platform 0108")]),
        ("app-portal", "app", "app-portal-dev / -prod", "SPA · OBO to gateway",
         [("Type", "SPA + backend federated credential"), ("Sign-in", "Agent-Portal-Users (direct user assignment — Entra Free)"), ("ADR", "platform 0107, 0109")]),
        ("breakglass", "user", "2 break-glass Global Admins", "FIDO2 · Security Defaults",
         [("Runbook", "identity/RUNBOOK-break-glass.md"), ("Protection", "Security Defaults"), ("ADR", "platform 0111")]),
        ("uamis", "uami", "Pipeline identities", "plan + apply per layer env",
         [("Platform layers", "10 (identity, platform, vending × canary/prod)"), ("Landing zones", "2 per environment, created by vending"), ("Auth", "workload identity federation (OIDC) — no secrets"), ("ADR", "platform 0013, 0115")]),
    ]
    for i, (rid, icon, label, val, props) in enumerate(rows):
        d.row(rid, 35, 112 + i * 52, icon, label, val=val, w=230, props=props)

    d.container("ado", 25, 410, 250, 390, "plain", "Azure DevOps · project zava", icon="devops", sub="org: owner to provide")
    rows = [
        ("repos", "repo", "5 Azure Repos", "platform · ai-platform · +3",
         [("Repositories", "zava-platform, zava-ai-platform, zava-ai-gateway-config, zava-agent-portal, zava-staff-knowledge-assistant"), ("Branching", "GitFlow: develop → dev/canary, main → prod"), ("ADR", "platform 0090, 0017, 0056")]),
        ("pipes", "pipeline", "Pipelines", "7 · plan → approve → apply",
         [("zava-platform", "zava-platform-ci, identity, platform, vending, drift (nightly 05:00 UTC)"), ("zava-ai-platform", "gateway (plan/apply/destroy), ci"), ("Flow", "validate → plan (plan identity) → approval → apply saved plan"), ("ADR", "platform 0113–0121, ai-platform 0180–0184")]),
        ("sc", "uami", "Service connections", "sc-<layer>-<env>-plan|apply",
         [("Type", "Azure Resource Manager · workload identity federation"), ("Variable groups", "vg-<layer>-<env> (BACKEND_*, ARM_*, PLAN_/APPLY_*)"), ("Authorisation", "per pipeline, explicit")]),
        ("envs", "approval", "Environments", "<layer>-<env> · prod approval",
         [("Approver", "john.doe@contoso.com until Platform-Owners exists"), ("Timeout", "3 days"), ("ADR", "platform 0099")]),
        ("mdp", "pool", "Managed DevOps Pool", "D2ads_v5 · max 2 agents",
         [("Name", "mdp-devops-eus2-001"), ("SKU", "Standard_D2ads_v5"), ("Image", "ubuntu-24.04"), ("Concurrency", "2, no standby agents"), ("Network", "phase 1 Microsoft-hosted; phase 2 snet-devops-eus2-001-agents"), ("ADR", "platform 0011, 0066, 0094")]),
    ]
    for i, (rid, icon, label, val, props) in enumerate(rows):
        d.row(rid, 35, 460 + i * 52, icon, label, val=val, w=230, props=props)
    d.lines(37, 740, ["State: one account per layer, container per env;", "plan with the plan identity, apply the", "saved plan after approval."], "t-small")

    d.container("status", 25, 815, 250, 340, "note", "Status · 2026-11-16", icon="clock")
    d.lines(37, 870, [
        "✔ All Terraform written + mock-tested",
        "✔ Pipelines written (platform, AI platform)",
        "✘ Nothing deployed yet",
        "✔ Portal + assistant written (mock-tested)",
        "",
        "Lab lifecycle (platform ADR-0122):",
        "build → learn → tear down same day",
        "≈ $75/day all on · ≈ $36/day dev only",
        "foundations kept ≈ $1.50–2/day",
        "",
        "Hover any box for names and values;",
        "click to pin them in the panel.",
    ], "t-small", gap=15)

    # ---- root MG
    d.container("mg-root", 290, 62, 1345, 895, "mg", "zava (Zava)", icon="mg", cap="Management group · root",
                val="root_custom = ALZ root + Audit-HITRUST-HIPAA + Enforce-HC-Tags (+ Deploy-Diag-LogsCat, Activity log, MDFC…)",
                props=[("ID", "zava"), ("Archetype", "root_custom"), ("Adds", "Audit-HITRUST-HIPAA, Enforce-HC-Tags"),
                       ("Enforcement", "DoNotEnforce until switched before the AI gateway"), ("ADR", "platform 0029, 0031, 0203")])

    # platform MG + sub-platform
    d.container("mg-plat", 305, 125, 772, 820, "mg", "zava-platform", icon="mg", cap="Management group",
                val="platform_custom · lite pattern: management/connectivity/identity policies here",
                props=[("ID", "zava-platform"), ("Adds", "Enable-DDoS-VNET (Audit), Deny-MgmtPorts-Internet, Deny-Subnet-Without-Nsg, Deploy-VM-Backup"), ("ADR", "platform 0120, 0216")])
    sp = SUBS["sub-platform"]
    d.container("sub-plat", 320, 185, 742, 465, "sub", "sub-platform", icon="sub", cap="Subscription",
                val=f"{sp['id']} · Free Trial · budget $420/mo",
                props=[("Subscription ID", sp["id"]), ("Offer", sp["offer"]), ("Budget", sp["budget"]), ("Holds", sp["holds"]), ("ADR", "platform 0120")])

    d.container("rg-hub", 335, 240, 470, 245, "rg", "rg-hub-eus2-001", icon="rg", props=[("Holds", "hub VNet, firewall + policy, resolver, Bastion, jumpbox, AMPLS, AVNM")])
    d.container("hub", 345, 280, 300, 195, "vnet", HUB["vnet"], val=HUB["cidr"], icon="vnet",
                props=[("Address space", HUB["cidr"]), ("Subnets", "8 (see diagram 03)"), ("Peered with", "every spoke, both directions"), ("ADR", "platform 0034, 0084")])
    d.node("fw", 355, 322, "firewall", "afw-hub-eus2-001", val="Basic · 10.100.0.4", w=138,
           props=[("SKU", "Basic (lab) / Premium (production)"), ("Private IP", "10.100.0.4"), ("Cost", "$0.395/h ≈ $288/mo"), ("Toggle", "enable_firewall"), ("ADR", "platform 0036, 0074")])
    d.node("dnspr", 499, 322, "dns", "dnspr-hub-eus2-001", val="inbound 10.100.0.228", w=138,
           props=[("Inbound endpoint", "10.100.0.228 in snet-hub-dns-in"), ("Outbound", "none (reserved subnet)"), ("Cost", "$180/mo per endpoint"), ("Toggle", "enable_dns_resolver"), ("ADR", "platform 0039, 0215")])
    d.node("bas", 355, 398, "bastion", "bas-hub-eus2-001", val="Basic · off", w=138, off=True,
           props=[("SKU", "Basic"), ("Default", "off (enable_bastion)"), ("ADR", "platform 0040")])
    d.node("jump", 499, 398, "vm", "vm-jump-hub-eus2-001", val="B2s · off", w=138, off=True,
           props=[("Size", "B2s Windows Server Azure Edition"), ("Sign-in", "Entra"), ("Auto-shutdown", "19:00"), ("Default", "off (enable_jumpbox)"), ("ADR", "platform 0217")])
    d.node("avnm", 655, 280, "avnm", "vnm-hub-eus2-001", val="IPAM pools", w=140,
           props=[("Scope", "zava + zava-canary"), ("Pools", "ipam-eus2 10.100.0.0/16 → platform /20, nonprod /18, prod /18"), ("Use", "IPAM only (no connectivity configs)"), ("ADR", "platform 0067, 0214")])
    d.node("ampls", 655, 348, "ampls", "ampls-hub-eus2-001", val="ingestion Open", w=140,
           props=[("Access modes", "ingestion Open → PrivateOnly later; query Open"), ("Private endpoint", "pep-ampls-hub-eus2-001 in snet-hub-pep"), ("Joined", "central workspace; gateway + agent LZ App Insights (ADR-0123)"), ("ADR", "platform 0046, 0071, 0219")])
    d.node("afwp", 655, 416, "fwpolicy", "afwp-hub-eus2-001", val="rcg per landing zone", w=140,
           props=[("Rule collection groups", "rcg-platform, rcg-aigw (300), rcg-ska, rcg-portal"), ("Source", "platform/connectivity/firewall-rules/*.yaml"), ("Default", "deny"), ("ADR", "platform 0038, 0213")])

    d.container("rg-dns", 815, 240, 232, 80, "rg", "rg-hub-dns-eus2-001", icon="rg")
    d.row("zones", 825, 275, "dnszone", "Private DNS zones", val="privatelink.* · $0.50 each", w=212,
          props=[("Zones", "ALZ private link set + AI zones (openai, services.ai, cognitiveservices, azure-api.net, Container Apps, DTS, PostgreSQL)"), ("Records", "written by DINE policy (Deploy-Private-DNS-Zones, Deploy-AIC-Pvt-DNS)"), ("ADR", "platform 0039, 0073, 0205")])
    d.container("rg-mgmt", 815, 330, 232, 155, "rg", "rg-mgmt-eus2-001", icon="rg")
    d.row("law", 825, 362, "loganalytics", "log-mgmt-eus2-001", val="90 d · 6 y audit · 1 GB/day", w=212,
          props=[("Retention", "90 days; 6 years for AzureActivity, AuditLogs, AKVAuditLogs, ApiManagementGatewayLogs, AZFW*"), ("Daily cap", "1 GB (lab)"), ("ADR", "platform 0044, 0045, 0072, 0210")])
    d.row("ama", 825, 401, "uami", "AMA identity + 3 DCRs", val="id-mgmt-ama-eus2-001", w=212)
    d.row("ag", 825, 440, "alert", "ag-mgmt-eus2-001", val="AMBA-minimal · svc health", w=212,
          props=[("Short name", "aic-platform"), ("Alerts", "ar-mgmt-eus2-001-*"), ("ADR", "platform 0049, 0212")])

    d.container("rg-state", 335, 497, 470, 140, "rg", "rg-tfstate-<layer>-eus2-001 (bootstrap, identity, platform, vending)", icon="rg")
    d.row("state", 345, 532, "state", "sttf<layer>eus2" + SFX + " × 4", val="ZRS · shared key off · versioning · 30 d soft delete", w=450,
          props=[("Accounts", "sttfbootstrap…, sttfidentity…, sttfplatform…, sttfvending…"), ("Containers", "one per environment (prod, canary)"), ("Keys", "terraform.tfstate; platform: governance/management/connectivity.tfstate"), ("ADR", "platform 0012, 0092")])
    d.row("ids", 345, 575, "uami", "id-<layer>-plan|apply-<env>-eus2-001 × 10", val="federated with sc-<layer>-<env>-plan|apply", w=450)

    d.container("rg-devops", 815, 497, 232, 140, "rg", "rg-devops-eus2-001", icon="rg")
    d.row("devvnet", 825, 530, "vnet", "vnet-devops-eus2-001", val="10.100.4.0/22 · /24 + /26", w=212,
          props=[("Address space", "10.100.4.0/22"), ("Subnets", "snet-devops-eus2-001-agents 10.100.4.0/24, -pe 10.100.5.0/26"), ("Phase", "pool joins it in bootstrap phase 2")])
    d.row("mdp2", 825, 572, "pool", "mdp-devops-eus2-001", val="dc-/dcp-devops-eus2-001", w=212)

    # AI platform MG
    d.container("mg-aip", 320, 665, 742, 270, "mg", "zava-ai-platform", icon="mg", cap="Management group",
                val="ai_platform = corp + APIM/OpenAI/CogServ/EH/Cosmos/KV/Storage guardrails + Defender for AI",
                props=[("Adds", "Deploy-AIC-Pvt-DNS, Deploy-AIC-Diag-Apim, Deploy-MDFC-AI, Enforce-GR-APIM0/OpenAI0/CogServ0/EventHub0/CosmosDb0/KeyVault/Storage0"), ("Exemption", "APIM out of Deploy-Diag-LogsCat (ADR-0124)"), ("ADR", "platform 0076, 0204")])
    for sid, x, env, model in [("aigw-dev", 335, "dev", "APIM Developer"), ("aigw-prod", 703, "prod", "APIM StandardV2")]:
        s = SUBS[f"sub-aigw-{env}"]
        d.container(f"sub-{sid}", x, 725, 350, 200, "sub", f"sub-aigw-{env}", icon="sub", cap="Subscription",
                    val=f"budget {s['budget']}" + (" · on demand" if env == "prod" else ""),
                    props=[("Management group", s["mg"]), ("Budget", s["budget"]), ("Holds", s["holds"])])
        mini_vnet(d, f"v-{sid}", x + 8, 775, 334, 140, f"vnet-aigw-{env}-eus2-001", SPOKES[sid]["cidr"], [
            (f"apim-{env}", "apim", "APIM", model.split()[1], [("Name", f"apim-aigw-{env}-eus2-{SFX}"), ("SKU", model), ("Mode", "internal VNet" if env == "dev" else "VNet integration + private endpoint")]),
            (f"aif-{env}", "foundry", "Foundry", "gpt-5-nano", [("Name", f"aif-aigw-{env}-eus2-{SFX}"), ("Models", "gpt-5-nano, text-embedding-3-small · Data Zone Standard (US)"), ("Also", "Language PII + Content Safety")]),
            (f"use-{env}", "eventhub", "Usage", "EH → Cosmos", [("Event Hub", f"evhns-aigw-{env}-eus2-{SFX}"), ("Logic App", f"logic-aigw-{env}-eus2-{SFX} (WS1)"), ("Cosmos DB", f"cosmos-aigw-{env}-eus2-{SFX} (serverless)")]),
            (f"trace-{env}", "loganalytics", "Traces", "30 days", [("Workspace", f"log-aigw-trace-{env}-eus2-001"), ("Holds", "GatewayLlmLogs (anonymised content), App Insights")]),
        ])

    # Landing zones MG
    d.container("mg-lz", 1090, 125, 530, 700, "mg", "zava-landingzones", icon="mg", cap="Management group",
                val="landing_zones_custom + ALZ private DNS + AI DNS policies",
                props=[("Adds", "Deploy-Private-DNS-Zones, Deploy-AIC-Pvt-DNS"), ("Default for new subscriptions", "yes (ADR-0208)")])
    d.container("mg-corp", 1105, 185, 500, 58, "mg", "zava-corp", icon="mg", val="corp_custom · no subscriptions yet")
    d.container("mg-phi", 1105, 255, 500, 300, "mg", "zava-corp-phi", icon="mg", cap="Management group",
                val="corp_phi = corp + PHI tag + deny Bing grounding + AI/data guardrails",
                props=[("Adds", "Deny-Bing-Grounding, Enforce-PHI-Tag, Deploy-MDFC-AI, Enforce-GR-OpenAI0/CogServ0/MachLearn0/ContApps0/ContReg0/CosmosDb0/Storage0/KeyVault/PostgreSQL0")])
    for sid, x, env in [("ska-dev", 1118, "dev"), ("ska-prod", 1365, "prod")]:
        s = SUBS[f"sub-ska-{env}"]
        d.container(f"sub-{sid}", x, 310, 235, 235, "sub", f"sub-ska-{env}", icon="sub", val=f"budget {s['budget']} · Tier{'2' if env == 'dev' else '1'}",
                    props=[("Management group", s["mg"]), ("Budget", s["budget"]), ("Access (ADR-0123)", "hub AMPLS + aigw trace workspace")])
        mini_vnet(d, f"v-{sid}", x + 6, 352, 223, 185, f"vnet-ska-{env}-eus2-001", SPOKES[sid]["cidr"], [
            (f"agent-{env}", "agent", "Foundry agents", "Agent Service", [("Account", f"aif-ska-{env}-eus2-{SFX}"), ("Project", f"proj-ska-assistant-{env}-eus2-001"), ("Setup", "standard: BYO Storage, Cosmos DB, AI Search")]),
            (f"srch-{env}", "search", "AI Search", "Basic", [("Name", f"srch-ska-{env}-eus2-{SFX}"), ("SKU", "Basic ≈ $74/mo")]),
            (f"cosmos-{env}", "cosmos", "Cosmos DB", "serverless", [("Name", f"cosmos-ska-{env}-eus2-{SFX}"), ("Holds", "agent threads (Agent Service store)")]),
            (f"st-{env}", "storage", "Storage ×2", "agent + docs", [("Accounts", "agent files; knowledge documents"), ("Auth", "Entra only")]),
        ], grid=True)
    d.container("mg-online", 1105, 570, 500, 240, "mg", "zava-online", icon="mg", cap="Management group", val="online_custom")
    d.container("sub-portal", 1118, 625, 475, 175, "sub", "sub-portal", icon="sub", val="budget $50/mo · dev + prod resource groups",
                props=[("Management group", "zava-online"), ("Environments", "dev, prod in separate resource groups and spokes"), ("Status", "written, mock-tested; not deployed")])
    for sid, x, env in [("portal-dev", 1126, "dev"), ("portal-prod", 1360, "prod")]:
        mini_vnet(d, f"v-{sid}", x, 665, 226, 128, f"vnet-portal-{env}-eus2-001", SPOKES[sid]["cidr"], [
            (f"swa-{env}", "swa", "Static Web App", "Standard", [("Name", f"stapp-portal-{env}-eus2-001"), ("Sign-in", "MSAL, Entra, Agent-Portal-Users"), ("Registry", f"crportal{env}eus2{SFX} (Basic)")]),
            (f"api-{env}", "containerapps", "API", "FastAPI", [("Env", f"cae-portal-{env}-eus2-001"), ("App", f"ca-portal-api-{env}-eus2-001"), ("Identity", f"id-portal-backend-{env}-eus2-001"), ("Ingress", "public, restricted to SWA + Entra"), ("Egress", "hub firewall → gateway")]),
        ])
    d.container("mg-sand", 1090, 838, 262, 58, "mg", "zava-sandbox", icon="mg", val="sandbox_custom")
    d.container("mg-decom", 1360, 838, 260, 58, "mg", "zava-decommissioned", icon="mg", val="decommissioned_custom")

    # canary tree
    d.container("mg-canary", 290, 972, 520, 185, "mg", "zava-canary", icon="mg", cap="Management group · canary root",
                val="same tree with -canary suffixes · governance only (develop branch)",
                props=[("Purpose", "test policy and governance changes before prod"), ("Runs", "platform governance canary; vending canary"), ("ADR", "platform 0014, 0068, 0202")])
    d.container("sub-canary", 305, 1030, 490, 115, "sub", "sub-canary", icon="sub", val="zava-corp-phi-canary · mirrors ska")
    d.row("v-canary", 318, 1078, "vnet", "vnet-canary-canary-eus2-001", val=SPOKES["canary"]["cidr"] + " · non-prod pool", w=300,
          props=[("Address space", SPOKES["canary"]["cidr"]), ("Pool", "ipam-nonprod-eus2")])

    d.node("inet", 835, 1000, "internet", "Internet", val="allow-listed FQDNs only", w=150,
           props=[("Path", "spoke → UDR 0.0.0.0/0 → 10.100.0.4 → Firewall Basic → Internet"), ("Policy", "default deny; per-landing-zone rule collection groups")])
    d.container("keyvals", 1000, 972, 635, 185, "note", "Network rules every spoke gets from vending", icon="route")
    d.lines(1012, 1025, [
        "Peered with vnet-hub-eus2-001 (both directions) — spoke-to-spoke traffic goes through the firewall",
        "Route table rt-<wl>-<env>-eus2-001: 0.0.0.0/0 → 10.100.0.4 (afw-hub-eus2-001)",
        "DNS servers: 10.100.0.228 (resolver inbound) → central privatelink zones",
        "Address space: next free /22 from ipam-nonprod-eus2 (10.100.64.0/18) or ipam-prod-eus2 (10.100.128.0/18)",
        "Subnets added by the landing zone itself (subnet-baseline: one NSG per subnet + the vended route table)",
        "Values shown for spokes are illustrative first-fit allocations.",
    ], "t-small", gap=17)

    # ---- flows
    hub_r = d.pt("hub", "r")
    peers = [("pe-aigw-dev", "v-aigw-dev", "t"), ("pe-aigw-prod", "v-aigw-prod", "t"), ("pe-ska-dev", "v-ska-dev", "l"),
             ("pe-ska-prod", "v-ska-prod", "b"), ("pe-portal-dev", "v-portal-dev", "l"), ("pe-portal-prod", "v-portal-prod", "b"),
             ("pe-devops", "devvnet", "l"), ("pe-canary", "v-canary", "t")]
    hx, hy = d.pt("hub", "b")
    for fid, target, side in peers:
        tx, ty = d.pt(target, side)
        if target in ("v-aigw-dev", "v-aigw-prod"):
            pts = [(hx - 60 if target == "v-aigw-dev" else hx + 60, hy), (hx - 60 if target == "v-aigw-dev" else hx + 60, 700), (tx, 700), (tx, ty)]
            d.flow(fid, pts, "peer", both=True, speed=45)
        elif target == "devvnet":
            d.flow(fid, [hub_r, (tx, ty)], "peer", both=True, speed=45, curve=True)
        elif target == "v-canary":
            d.flow(fid, [(hx, hy), (hx, 958), (tx, 958), (tx, ty)], "peer", both=True, speed=45)
        else:
            d.flow(fid, [(hub_r[0], hub_r[1] - 40), (tx, ty)], "peer", both=True, speed=45, curve=True)
    fx, fy = d.pt("fw", "b")
    d.flow("egress", [(fx, fy), (fx, 482), (300, 482), (300, 966), (d.pt("inet", "t")[0], 966), d.pt("inet", "t")], "egress", speed=80)
    d.flow("deploy-1", [d.pt("mdp", "r"), (300, d.pt("mdp", "r")[1]), (300, 650), (d.pt("sub-aigw-dev", "t")[0], 650), (d.pt("sub-aigw-dev", "t")[0], 725)], "mgmt", speed=90)
    d.flow("deploy-2", [d.pt("mdp", "r"), (300, d.pt("mdp", "r")[1]), (300, 172), (1080, 172), (1080, 300), (d.pt("sub-ska-dev", "l")[0], 300)], "mgmt", speed=90)
    d.flow("log-1", [d.pt("trace-dev", "t"), (d.pt("trace-dev", "t")[0], 760), (860, 760), (860, 495), (930, 495), d.pt("law", "b")], "log", speed=60)

    steps = [
        {"title": "Tenant and identity", "text": "One Entra tenant (Free). Persona groups, gateway and portal app registrations, break-glass accounts, and the pipelines' managed identities.", "focus": ["tenant", "entra", "groups", "app-aigw", "app-portal", "breakglass", "uamis"]},
        {"title": "Management group root", "text": "zava carries the ALZ root policies plus HIPAA/HITRUST audit and healthcare tags. Everything inherits from here.", "focus": ["mg-root"]},
        {"title": "One platform subscription", "text": "ALZ lite: sub-platform (the free-trial subscription) holds hub, logging, state and the DevOps spoke.", "focus": ["mg-plat", "sub-plat", "rg-hub", "rg-dns", "rg-mgmt", "rg-state", "rg-devops"]},
        {"title": "Hub network", "text": "vnet-hub-eus2-001 10.100.0.0/22: Firewall Basic 10.100.0.4, DNS resolver 10.100.0.228, AMPLS, AVNM IP pools.", "focus": ["hub", "fw", "dnspr", "avnm", "ampls", "afwp", "zones"], "flows": ["egress"]},
        {"title": "Spokes peer with the hub", "text": "Every landing-zone spoke is a /22 from an AVNM pool, peered both ways, routed through the firewall.", "focus": ["hub"], "flows": ["pe-aigw-dev", "pe-aigw-prod", "pe-ska-dev", "pe-ska-prod", "pe-portal-dev", "pe-portal-prod", "pe-devops", "pe-canary"]},
        {"title": "AI gateway landing zones", "text": "sub-aigw-dev / -prod under zava-ai-platform: APIM, Foundry models, usage pipeline, AI trace workspace.", "focus": ["mg-aip", "sub-aigw-dev", "sub-aigw-prod", "v-aigw-dev", "v-aigw-prod"], "flows": ["log-1"]},
        {"title": "Agent landing zones (Corp-PHI)", "text": "sub-ska-dev / -prod: Foundry Agent Service standard setup with AI Search, Cosmos DB and Storage.", "focus": ["mg-lz", "mg-phi", "sub-ska-dev", "sub-ska-prod", "v-ska-dev", "v-ska-prod"]},
        {"title": "Agent portal (Online)", "text": "sub-portal holds dev and prod portals (Static Web Apps + FastAPI on Container Apps) — written and mock-tested, not deployed.", "focus": ["mg-online", "sub-portal", "v-portal-dev", "v-portal-prod"]},
        {"title": "Delivery", "text": "Azure DevOps pipelines on the Managed DevOps Pool deploy each layer with its own plan/apply identity.", "focus": ["ado", "repos", "pipes", "sc", "envs", "mdp", "mdp2", "state", "ids"], "flows": ["deploy-1", "deploy-2"]},
        {"title": "Canary tree", "text": "zava-canary mirrors the tree to test governance changes first (develop branch).", "focus": ["mg-canary", "sub-canary", "v-canary"], "flows": ["pe-canary"]},
    ]
    notes = """<ul>
<li><b>ALZ "lite"</b>: no Management / Connectivity / Identity child groups; one platform subscription (platform ADR-0120).</li>
<li>Landing-zone subscriptions are created by hand (Customer Agreement) and adopted by <b>vending</b>: MG, tags, budget, spoke, state, identities, Azure DevOps wiring.</li>
<li>Prod gateway and the jumpbox/Bastion are <b>on demand</b>; the whole cost layer is torn down after a lab session.</li>
</ul>"""
    return page("01-platform-overview.html", "Platform overview", "The whole Zava estate in the style of the Cloud Adoption Framework conceptual architecture: tenant, management groups, subscriptions, the hub and every spoke, with their names, ranges and budgets.",
                d, steps, boxes=("mg", "sub", "rg", "vnet", "zone"), flows=("peer", "egress", "mgmt", "log"), notes=notes,
                sources="zava-platform/docs/architecture.md, platform/names, platform/connectivity, vending/environments/*/landing-zones.",
                status="code ✔ · deployed ✘")


# =====================================================================================================
def mg_box(d, id_, x, y, w, h, mgid, arche, adds, subs=(), extra=None, props=None):
    d.container(id_, x, y, w, h, "mg", mgid, icon="mg", cap=f"archetype · {arche}",
                props=[("Management group ID", mgid), ("Archetype", arche), ("Policy assignments added", ", ".join(adds) or "—")] + (props or []))
    yy = y + 50
    for a in adds[:7]:
        d.text(x + 12, yy, a if a[:1] in "−(" else "＋ " + a, "t-val")
        yy += 13
    if len(adds) > 7:
        d.text(x + 12, yy, f"＋ {len(adds) - 7} more (hover)", "t-small")
        yy += 13
    for s in subs:
        d.badge(x + 12, y + h - 22, s, "amber", w=None)
        x += len(s) * 5.8 + 18


def d02():
    d = D(1660, 1060)
    d.container("trg", 640, 20, 380, 50, "plain", "Tenant Root Group", icon="mg", val="11111111-… · custom roles defined here",
                props=[("Custom roles", "Zava Platform Management Group Contributor, Platform Subscription Owner, Platform Reader (bootstrap); Landing Zone Owner, Landing Zone Plan Reader (governance); AMPLS Scoped Resource Contributor (connectivity)"), ("Elevated access", "needed once for bootstrap")])
    mg_box(d, "mg-root", 560, 105, 540, 165, "zava", "root_custom",
           ["Audit-HITRUST-HIPAA", "Enforce-HC-Tags", "Deploy-Diag-LogsCat (ALZ)", "Deploy-AzActivity-Log (ALZ)", "Deploy-MDFC-Config (ALZ)", "Deploy-SvcHealth-BuiltIn (ALZ)", "Enforce-ACSB (ALZ)"],
           props=[("Persona roles", "Platform-Owners Owner; Network-Ops Reader; Security-Ops alz:Security-Operations; FinOps-Readers Cost Management Reader; Auditors Reader")])
    mg_box(d, "mg-plat", 40, 330, 480, 150, "zava-platform", "platform_custom",
           ["Enable-DDoS-VNET (Audit — no plan)", "Deny-MgmtPorts-Internet", "Deny-Subnet-Without-Nsg (hub exceptions)", "Deploy-VM-Backup (jumpbox excluded)"], subs=["sub-platform"],
           props=[("Persona roles", "Platform-Contributors Contributor; Network-Ops alz:Network-Management")])
    mg_box(d, "mg-aip", 40, 545, 480, 205, "zava-ai-platform", "ai_platform (base corp)",
           ["Deploy-AIC-Pvt-DNS", "Deploy-AIC-Diag-Apim (no LLM logs)", "Deploy-MDFC-AI", "Enforce-GR-APIM0", "Enforce-GR-OpenAI0", "Enforce-GR-CogServ0", "Enforce-GR-EventHub0", "Enforce-GR-CosmosDb0", "Enforce-GR-KeyVault", "Enforce-GR-Storage0"],
           subs=["sub-aigw-dev", "sub-aigw-prod"], props=[("Persona roles", "AI-Platform-Ops Contributor"), ("Exemptions", "apim-diag-without-llm-logs (platform-owned); APIM SKU + Logic App storage shared key (after vending)")])
    mg_box(d, "mg-lz", 580, 330, 500, 150, "zava-landingzones", "landing_zones_custom",
           ["Deploy-Private-DNS-Zones", "Deploy-AIC-Pvt-DNS", "(ALZ baseline: NSG, IP forwarding, https storage, VM backup…)"],
           props=[("Default MG for new subscriptions", "yes (ADR-0208)")])
    mg_box(d, "mg-corp", 560, 545, 230, 150, "zava-corp", "corp_custom",
           ["− Deploy-Private-DNS-Zones", "(inherited from landingzones)", "(ALZ corp: deny public", " endpoints, hybrid networking)"])
    mg_box(d, "mg-phi", 805, 545, 300, 245, "zava-corp-phi", "corp_phi (base corp)",
           ["Deny-Bing-Grounding", "Enforce-PHI-Tag", "Deploy-MDFC-AI", "Enforce-GR-OpenAI0", "Enforce-GR-CogServ0", "Enforce-GR-MachLearn0", "Enforce-GR-ContApps0", "Enforce-GR-ContReg0", "Enforce-GR-CosmosDb0", "Enforce-GR-Storage0", "Enforce-GR-KeyVault", "Enforce-GR-PostgreSQL0"],
           subs=["sub-ska-dev", "sub-ska-prod"])
    mg_box(d, "mg-online", 1120, 545, 220, 150, "zava-online", "online_custom", ["(ALZ online baseline)"], subs=["sub-portal"])
    mg_box(d, "mg-sand", 1100, 330, 225, 110, "zava-sandbox", "sandbox_custom", ["(ALZ sandbox baseline)"])
    mg_box(d, "mg-decom", 1340, 330, 290, 110, "zava-decommissioned", "decommissioned_custom", ["(ALZ decommissioned)"])
    d.container("mg-canary", 1180, 105, 450, 165, "mg", "zava-canary", icon="mg", cap="canary tree",
                val="same archetypes, -canary suffixes · sub-canary in corp-phi-canary",
                props=[("Purpose", "test governance before prod; develop branch applies"), ("Roles", "own Landing Zone Owner / Plan Reader (canary) role GUIDs")])
    d.lines(1192, 165, ["zava-canary", "├─ zava-platform-canary", "│  └─ zava-ai-platform-canary", "├─ zava-landingzones-canary", "│  └─ corp / corp-phi / online -canary", "└─ sandbox / decommissioned -canary"], "t-val", gap=14)

    # inheritance wires
    rx, ry = d.pt("mg-root", "b")
    d.flow("inh-trg", [d.pt("trg", "b"), d.pt("mg-root", "t")], "mgmt", speed=50)
    for fid, t in [("inh-plat", "mg-plat"), ("inh-lz", "mg-lz"), ("inh-sand", "mg-sand"), ("inh-decom", "mg-decom")]:
        tx, ty = d.pt(t, "t")
        d.flow(fid, [(rx, ry), (rx, 305), (tx, 305), (tx, ty)], "mgmt", speed=60)
    d.flow("inh-aip", [d.pt("mg-plat", "b"), d.pt("mg-aip", "t")], "mgmt", speed=60)
    lx, ly = d.pt("mg-lz", "b")
    for fid, t in [("inh-corp", "mg-corp"), ("inh-phi", "mg-phi"), ("inh-online", "mg-online")]:
        tx, ty = d.pt(t, "t")
        d.flow(fid, [(lx, ly), (lx, 515), (tx, 515), (tx, ty)], "mgmt", speed=60)
    d.flow("inh-canary", [d.pt("trg", "r"), (1405, 45), d.pt("mg-canary", "t")], "mgmt", speed=50)

    # rollout / roles / exemptions panels
    d.container("rollout", 40, 815, 520, 225, "note", "Policy rollout switch (platform ADR-0030, ADR-0203)", icon="policy")
    stages = [("1", "DoNotEnforce", "every library assignment audits only (now)"), ("2", "Default · canary", "switch policy_enforcement_mode in canary, review"),
              ("3", "Default · prod", "switch prod before the AI gateway is built"), ("4", "Exemptions", "added by PR once vending created the gateway RGs")]
    for i, (n, t, s) in enumerate(stages):
        y = 862 + i * 42
        d.pin(62, y, n)
        d.text(80, y - 2, t, "t-label", weight="600")
        d.text(80, y + 12, s, "t-small")
    d.container("roles", 580, 815, 525, 225, "note", "Custom roles and who holds them", icon="uami")
    d.lines(592, 860, [
        "Zava Platform Management Group Contributor — platform apply (tenant root)",
        "  MG / policy / role / diagnostics writes + Microsoft.Network/register/action",
        "Zava Platform Subscription Owner — platform apply on sub-platform, sub-canary",
        "Zava Platform Reader — platform + vending plan (tenant root)",
        "Zava Landing Zone Owner — vending apply on landingzones + ai-platform",
        "  '*' minus policy, MG, role definition and hybrid-network writes",
        "Zava Landing Zone Plan Reader — every landing-zone plan identity",
        "  */read + list-keys actions Terraform's refresh needs (ADR-0123)",
        "Zava AMPLS Scoped Resource Contributor — gateway + agent LZ apply",
    ], "t-small", gap=15)
    d.container("exempt", 1125, 815, 505, 225, "warn", "Exemptions as code (platform ADR-0032, ADR-0075, ADR-0124)", icon="exemption")
    d.lines(1137, 860, [
        "apim-diag-without-llm-logs — Mitigated · platform-owned · active",
        "  root Deploy-Diag-LogsCat / apimanagement-service at ai-platform",
        "aigw-prod-apim-sku — Mitigated (Deny-Apim-Sku-Vnet)",
        "  StandardV2 + VNet integration + PE (ai-platform ADR-0004)",
        "aigw-<env>-usage-storage-shared-key — Waiver, 90 days",
        "  Deny-Storage-Shared-Key for the Logic App storage",
        "Gateway entries are committed commented-out until vending",
        "has created rg-aigw-<env>-eus2-001 (scope must exist).",
    ], "t-small", gap=15)

    steps = [
        {"title": "Root and custom roles", "text": "Custom roles live at the Tenant Root Group; zava is the ALZ root with HIPAA/HITRUST audit and healthcare tags.", "focus": ["trg", "mg-root", "roles"], "flows": ["inh-trg"]},
        {"title": "Platform", "text": "Lite pattern: management, connectivity and identity policies sit at zava-platform with sub-platform.", "focus": ["mg-plat"], "flows": ["inh-plat"]},
        {"title": "AI platform", "text": "ai_platform archetype: corp rules + AI guardrails + Defender for AI + APIM logs without LLM content.", "focus": ["mg-aip", "exempt"], "flows": ["inh-aip"]},
        {"title": "Landing zones", "text": "Private DNS policies at landingzones; corp-phi adds the PHI tag, denies Bing grounding and enforces AI/data guardrails.", "focus": ["mg-lz", "mg-corp", "mg-phi", "mg-online"], "flows": ["inh-lz", "inh-corp", "inh-phi", "inh-online"]},
        {"title": "Rollout", "text": "Everything audits first (DoNotEnforce); canary switches to Default first, prod before the gateway.", "focus": ["rollout"]},
        {"title": "Canary tree", "text": "A full mirror tree with -canary suffixes tests governance changes from the develop branch.", "focus": ["mg-canary"], "flows": ["inh-canary"]},
    ]
    notes = """<ul><li>Policy content comes from the <b>ALZ Library</b> (platform/alz 2026.11.0) through <code>avm-ptn-alz</code>; Zava adds archetype overrides and custom definitions in <code>platform/governance/lib</code>.</li>
<li>ALZ baseline assignments are summarised; the lines marked ＋ are Zava's additions.</li>
<li>Persona roles come from <code>persona_role_assignments</code> once group object IDs are in tfvars.</li></ul>"""
    return page("02-management-groups-policy.html", "Management groups, policy and RBAC", "The management group hierarchy with each group's archetype, Zava's policy additions, subscriptions, custom roles, the enforcement rollout and the exemptions.",
                d, steps, boxes=("mg",), flows=("mgmt",), notes=notes,
                sources="platform/governance/lib (archetype overrides, architecture definitions), variables.tf, main.vending.tf, platform/connectivity/main.rights.tf.",
                status="DoNotEnforce")
