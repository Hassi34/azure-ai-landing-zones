"""06 AI gateway, 07 agent landing zone, 08 end-to-end request."""
from lib import D, page
from data import SFX


def d06():
    d = D(1780, 1200)
    # callers
    d.text(20, 50, "CALLERS", "t-cap")
    callers = [
        ("c-agents", "agent", "Foundry agents (ska)", "BYO gateway connection", [("How", "Foundry 'ApiManagement' connection in the ska project; key as write-only header + project managed identity token"), ("Contract", "ska-assistant"), ("ADR", "ai-platform 0029, 0154")]),
        ("c-portal", "containerapps", "Portal backend", "OBO token · Agent.Invoke", [("How", "user's token exchanged on-behalf-of for api://<client-id>; contract key"), ("Status", "planned"), ("ADR", "portal 0006")]),
        ("c-search", "search", "AI Search (ska)", "embeddings · own contract", [("How", "Azure OpenAI-compatible API, skillset vectoriser"), ("Contract", "ska-search-embeddings · 50k TPM")]),
        ("c-hosted", "agent", "Hosted agents", "code · key + token", [("How", "agent code calls the gateway directly"), ("ADR", "ai-platform 0029")]),
    ]
    for i, (cid, icon, label, val, props) in enumerate(callers):
        d.node(cid, 20, 70 + i * 92, icon, label, val=val, w=205, props=props)
    d.node("entra", 20, 470, "entra", "Entra ID · app-aigw-dev", val="JWT aud api://<client-id>", w=205,
           props=[("App roles", "Model.Invoke, MCP.Invoke, Agent.Invoke"), ("Assignment", "required; granted by identity/assignments"), ("Token", "v2, audience api://<client-id>")])

    d.container("sub", 245, 25, 1190, 1160, "sub", "sub-aigw-dev", icon="sub", cap="Subscription · zava-ai-platform",
                val="budget $100/mo · ≈ $300/mo if left on · prod: StandardV2, ≈ $960/mo, on demand",
                props=[("Management group", "zava-ai-platform"), ("Archetype", "ai_platform: APIM/OpenAI/CogServ/EH/Cosmos/KV/Storage guardrails"), ("State", "sttfaigwdeveus2… keys <stack>.tfstate"), ("Stacks", "network → platform → gateway-config → llm-backend-onboarding → access-contracts")])
    d.container("vnet", 260, 90, 560, 470, "vnet", "vnet-aigw-dev-eus2-001", icon="vnet", val="10.100.64.0/22 · rg-aigw-network-dev-eus2-001",
                props=[("Address space", "10.100.64.0/22 (illustrative)"), ("Route table", "rt-aigw-dev-eus2-001 → 10.100.0.4; APIM: rt-aigw-dev-eus2-001-apim")])
    d.container("s-apim", 270, 140, 540, 170, "snet", "snet-aigw-dev-eus2-001-apim", icon="snet", val="10.100.66.0/24 · 251 usable · nsg-…-apim · rt-…-apim")
    d.node("apim", 285, 190, "apim", "apim-aigw-dev-eus2-" + SFX, val="Developer · internal VNet", sub="private VIP in this subnet", w=240, h=100,
           props=[("SKU", "Developer (dev) / StandardV2 (prod)"), ("Mode", "internal VNet (dev); VNet integration + private endpoint (prod)"), ("Gateway", f"apim-aigw-dev-eus2-{SFX}.azure-api.net (private DNS)"),
                  ("APIs", "universal-llm-api, azure-openai-api (OpenAIV1), MCP and A2A APIs"), ("Identity", "id-aigw-dev-eus2-001-apim"), ("Cost", "≈ $50/mo (dev), ≈ $700/mo (prod)")])
    d.lines(540, 205, ["APIs", "  universal-llm-api", "  azure-openai-api (OpenAIV1)", "  MCP / A2A (agents, tools)", "Products = access contracts", "Subscriptions = contract keys"], "t-val", gap=15)
    d.container("s-pe", 270, 320, 540, 120, "snet", "snet-aigw-dev-eus2-001-pe", icon="snet", val="10.100.67.0/26 · 59 usable · 9 private endpoints")
    peps = ["aif", "kv", "cosmos", "evhns", "logic", "st-blob", "st-file", "st-queue", "st-table"]
    for i, p in enumerate(peps):
        d.node(f"pe-{p}", 280 + i * 58, 372, "pep", p, w=54, props=[("Private endpoint", f"pep-{p}-aigw-dev-eus2-…"), ("DNS", "zone group written by policy")])
    d.container("s-logic", 270, 450, 540, 100, "snet", "snet-aigw-dev-eus2-001-logic", icon="snet", val="10.100.67.64/26 · delegated Microsoft.Web/serverFarms")
    d.lines(285, 520, ["Logic App VNet integration (outbound) · not created: -agent /24, -ase /24, -cicd /27"], "t-small")

    # policy pipeline
    d.container("pipe", 835, 90, 585, 470, "plain", "LLM API policy pipeline (inbound → backend → outbound)", icon="policy",
                props=[("Source", "gateway-config stack policy fragments"), ("ADR", "ai-platform 0011, 0031, 0102, 0103, 0105")])
    steps_p = [
        ("p1", "entra", "validate-jwt", "aud api://<client-id> · role Model.Invoke"),
        ("p2", "keyvault", "subscription key", "access contract = APIM product + key"),
        ("p3", "clock", "llm-token-limit", "10k TPM · 1M tokens/month (dev contract)"),
        ("p4", "language", "PII anonymise", "Azure AI Language: entities → tokens"),
        ("p5", "safety", "content safety", "Prompt Shields + harm categories"),
        ("p6", "openai", "backend", "Foundry deployment · managed identity · DZ US"),
        ("p7", "language", "de-anonymise", "tokens → original values for the caller"),
        ("p8", "eventhub", "usage event", "llm-emit-token-metric + Event Hub → showback"),
        ("p9", "loganalytics", "LLM log", "anonymised only → trace workspace; caller body never logged"),
    ]
    for i, (pid, icon, label, val) in enumerate(steps_p):
        d.row(pid, 880, 132 + i * 46, icon, f"{i + 1}. {label}", val=val, w=525, props=[("Step", label), ("Detail", val)])
    d.flow("pipe-flow", [(864, 140), (864, 520)], "data", speed=60)

    # rg workload
    d.container("rg", 260, 575, 1160, 600, "rg", "rg-aigw-dev-eus2-001", icon="rg", sub="workload resource group (created by vending)")
    d.container("aif", 275, 615, 370, 250, "zone", "aif-aigw-dev-eus2-" + SFX, icon="foundry", val="Foundry (AIServices S0) · East US 2",
                props=[("Kind", "AIServices"), ("Models", "Azure OpenAI only"), ("Network", "public off, private endpoint"), ("ADR", "ai-platform 0006, 0007, 0008, 0104")])
    d.node("m-chat", 288, 665, "openai", "gpt-5-nano", val="DataZoneStandard · 50", sub="v2025-08-07 · 50k TPM", w=170,
           props=[("Model", "gpt-5-nano"), ("Version", "2025-08-07"), ("SKU", "DataZoneStandard (US)"), ("Capacity", "50 (= 50k tokens/min quota)"), ("Billing", "per token")])
    d.node("m-emb", 463, 665, "openai", "text-embedding-3-small", val="DataZoneStandard · 100", sub="v1 · 100k TPM", w=170,
           props=[("Model", "text-embedding-3-small"), ("Version", "1"), ("SKU", "DataZoneStandard (US)"), ("Capacity", "100")])
    d.node("lang", 288, 760, "language", "Language (PII)", val="through the Foundry account", w=170, props=[("Use", "PII detection for anonymisation"), ("Source", "pii_service = { source = foundry }")])
    d.node("cs", 463, 760, "safety", "Content Safety", val="through the Foundry account", w=170, props=[("Use", "Prompt Shields, harm categories"), ("Source", "content_safety_service = { source = foundry }")])

    d.container("usage", 660, 615, 500, 135, "plain", "Usage pipeline (showback)", icon="eventhub", props=[("ADR", "ai-platform 0005, 0016")])
    d.node("eh", 672, 655, "eventhub", "evhns-aigw-dev-…", val="Standard · 1 TU", w=150, props=[("Name", f"evhns-aigw-dev-eus2-{SFX}"), ("SKU", "Standard, 1 TU ≈ $22/mo")])
    d.node("la", 836, 655, "logicapp", "logic-aigw-dev-…", val="Standard WS1", w=150, props=[("Name", f"logic-aigw-dev-eus2-{SFX}"), ("Plan", "asp-aigw-dev-eus2-001-logic WS1 ≈ $150/mo"), ("Note", "storage needs the shared-key waiver once policy is enforced")])
    d.node("cosmos", 1000, 655, "cosmos", "cosmos-aigw-dev-…", val="serverless", w=150, props=[("Name", f"cosmos-aigw-dev-eus2-{SFX}"), ("Mode", "serverless"), ("Holds", "usage records per contract")])
    d.flow("u1", [d.pt("eh", "r"), d.pt("la", "l")], "data", speed=50)
    d.flow("u2", [d.pt("la", "r"), d.pt("cosmos", "l")], "data", speed=50)
    d.node("kv", 660, 765, "keyvault", "kv-aigw-dev-…", val="contract endpoints + keys", w=160, props=[("Name", f"kv-aigw-dev-eus2-{SFX}"), ("Secrets", "SKA-ASSISTANT-LLM-ENDPOINT/-KEY, SKA-SEARCH-EMBEDDINGS-KEY"), ("Access", "public off; purge protection; recovered on rebuild")])
    d.node("apic", 830, 765, "apic", "apic-aigw-dev-…", val="Free · East US", w=160, props=[("Name", f"apic-aigw-dev-eus2-{SFX}"), ("SKU", "Free"), ("Region", "East US (not offered in East US 2)"), ("Holds", "catalogue of LLM, MCP and A2A APIs"), ("ADR", "ai-platform 0106")])
    d.node("uami", 1000, 765, "uami", "id-aigw-dev-…-apim / -usage", val="managed identities", w=160)
    d.container("mon", 1175, 615, 230, 250, "plain", "AI trace (30 days)", icon="loganalytics")
    d.node("trace", 1188, 655, "loganalytics", "log-aigw-trace-dev-eus2-001", val="GatewayLlmLogs · 30 d", w=205, props=[("Holds", "anonymised LLM content, App Insights of gateway + agents"), ("Retention", "30 days (ai-platform ADR-0010)"), ("AMPLS", "joins ampls-hub-eus2-001")])
    d.node("appi", 1188, 750, "appinsights", "App Insights (gateway)", val="backend bodies ≤ 8 KB, anonymised", w=205)

    d.container("contracts", 275, 885, 1130, 275, "note", "Access contracts (zava-ai-gateway-config/<env>/access-contracts)", icon="doc",
                props=[("Rules", "jwt_required always true; required_roles; default 10k TPM / 1M; policy_xml rejected (ai-platform ADR-0105)"), ("Onboarding", "PR to the config repo; PHI contracts need AI-Platform-Ops + Security-Ops (gateway-config ADR-0001, 0003)")])
    rows = [
        ("ska-assistant (dev)", "LLM: universal-llm-api, azure-openai-api · gpt-5-nano · 10k TPM · 1M/month · JWT + Model.Invoke · usage events"),
        ("ska-assistant (prod)", "same APIs · gpt-5-nano · 20k TPM · 2M/month"),
        ("ska-search-embeddings", "azure-openai-api · text-embedding-3-small · 50k TPM · 1M/month · JWT + Model.Invoke"),
        ("portal-backend (example)", "agent APIs (A2A) · Agent.Invoke via OBO · key PORTAL-AGENT-KEY · 60/min, 100k/month"),
        ("secrets", "<UC>-LLM-ENDPOINT / <UC>-LLM-KEY written to kv-aigw-<env>-…; foundry.enabled = false (the LZ owns the connection)"),
        ("state", "access-contracts/<use-case>.tfstate — one state per contract, applied by the gateway pipeline"),
    ]
    for i, (k, v) in enumerate(rows):
        d.text(290, 935 + i * 34, k, "t-label", weight="600")
        d.text(470, 935 + i * 34, v, "t-val")

    # externals
    d.text(1455, 50, "PLATFORM AND OTHERS", "t-cap")
    d.node("x-fw", 1455, 70, "firewall", "afw-hub-eus2-001", val="APIM dependencies · rcg-aigw", w=300, props=[("Rules", "Entra, AzureMonitor, AzureKeyVault, Storage, Sql, ApiManagement tags; 443/1433")])
    d.node("x-law", 1455, 160, "loganalytics", "log-mgmt-eus2-001", val="GatewayLogs → ApiManagementGatewayLogs (6 y)", w=300, props=[("Policy", "Deploy-AIC-Diag-Apim: explicit categories, never GatewayLlmLogs (platform ADR-0124)")])
    d.node("x-dns", 1455, 250, "dnszone", "privatelink.azure-api.net", val="+ openai, cognitiveservices, services.ai", w=300)
    d.node("x-ampls", 1455, 340, "ampls", "ampls-hub-eus2-001", val="trace workspace + App Insights join", w=300, props=[("Right", "vending grants the AMPLS role to id-aigw-apply-dev (ADR-0123)")])
    d.node("x-pbi", 1455, 430, "monitor", "Showback (Power BI)", val="reads cosmos usage · planned", w=300)
    d.node("x-ids", 1455, 520, "app", "identity/assignments", val="Model.Invoke for agent identities", w=300)

    # flows
    ap = d.pt("apim", "l")
    for c in ["c-agents", "c-portal", "c-search", "c-hosted"]:
        d.flow(f"f-{c}", [d.pt(c, "r"), ap], "data", speed=80, curve=True)
    d.flow("f-jwt", [d.pt("entra", "t"), d.pt("c-hosted", "b")], "id", speed=40)
    d.flow("f-into", [d.pt("apim", "r", 0, -30), (850, 165)], "data", speed=70)
    d.flow("f-pii", [d.pt("p4", "l"), (850, 315), (850, 590), (650, 590), (650, 785), d.pt("lang", "r")], "data", speed=70, both=True)
    d.flow("f-cs", [d.pt("p5", "l"), (856, 360), (856, 596), (655, 596), (655, 790), d.pt("cs", "t")], "data", speed=70, both=True)
    d.flow("f-model", [d.pt("p6", "l"), (868, 407), (868, 602), d.pt("m-chat", "t")], "data", speed=70, both=True)
    d.flow("f-usage", [d.pt("p8", "r"), (1414, 499), (1414, 605), (747, 605), d.pt("eh", "t")], "data", speed=70)
    d.flow("f-trace", [d.pt("p9", "r"), (1410, 546), (1410, 600), (1290, 600), d.pt("trace", "t")], "log", speed=60)
    d.flow("f-central", [d.pt("apim", "t"), (405, 115), (1430, 115), (1430, 189), d.pt("x-law", "l")], "log", speed=60)
    d.flow("f-egress", [d.pt("apim", "t", 40, 0), (445, 105), (1440, 105), (1440, 99), d.pt("x-fw", "l")], "egress", speed=60)
    d.flow("f-kv", [d.pt("p2", "l"), (874, 223), (874, 608), (740, 608), d.pt("kv", "t")], "id", speed=50)

    steps = [
        {"title": "Callers", "text": "Agents (via the Foundry BYO gateway connection), the portal backend (OBO), AI Search (embeddings) and hosted agents all call APIM — never the models directly.", "focus": ["c-agents", "c-portal", "c-search", "c-hosted", "apim"], "flows": ["f-c-agents", "f-c-portal", "f-c-search", "f-c-hosted"]},
        {"title": "Identity and key", "text": "Every call needs both: an Entra token with an app role (Model.Invoke) and the contract's subscription key.", "focus": ["entra", "p1", "p2", "kv"], "flows": ["f-jwt", "f-into", "f-kv"]},
        {"title": "Limits", "text": "llm-token-limit enforces the contract's tokens per minute and monthly quota (dev ska-assistant: 10k TPM, 1M/month).", "focus": ["p3", "contracts"], "flows": ["pipe-flow"]},
        {"title": "PII anonymisation", "text": "Azure AI Language replaces PII with tokens before anything reaches the model or the LLM log.", "focus": ["p4", "lang"], "flows": ["f-pii"]},
        {"title": "Content safety", "text": "Prompt Shields and harm categories check the anonymised prompt.", "focus": ["p5", "cs"], "flows": ["f-cs"]},
        {"title": "Model", "text": "APIM calls the Foundry deployment (gpt-5-nano, Data Zone Standard US) with its managed identity, then de-anonymises the response for the caller.", "focus": ["p6", "p7", "m-chat", "aif"], "flows": ["f-model"]},
        {"title": "Usage and logs", "text": "Token usage goes to Event Hub → Logic App → Cosmos DB (showback); anonymised LLM content to the 30-day trace workspace; gateway logs to the central workspace.", "focus": ["p8", "p9", "eh", "la", "cosmos", "trace", "x-law"], "flows": ["f-usage", "u1", "u2", "f-trace", "f-central"]},
        {"title": "Platform dependencies", "text": "APIM reaches its control-plane dependencies through the hub firewall (rcg-aigw); everything else is private endpoints and private DNS.", "focus": ["x-fw", "x-dns", "x-ampls", "s-pe"], "flows": ["f-egress"]},
    ]
    notes = """<ul><li>Fork of the AI Citadel gateway (<code>Azure/terraform-ai-gateway-landing-zone</code>): six stacks, with app-hosting (ASE v3) off in the lab.</li>
<li>Prod differs: APIM StandardV2 with VNet integration + private endpoint (needs the Deny-Apim-Sku-Vnet exemption), 20k TPM / 2M contracts, on demand.</li>
<li>The ADR-0028 test (LLM log holds only anonymised prompts) is a live check still to run in dev.</li></ul>"""
    return page("06-ai-gateway.html", "AI gateway (dev)", "API Management in front of Azure OpenAI in Foundry: who calls it, the policy pipeline every LLM call passes, the model deployments, access contracts, the usage pipeline and PHI-safe logging.",
                d, steps, boxes=("sub", "rg", "vnet", "snet", "zone"), flows=("data", "id", "log", "egress"), notes=notes,
                sources="zava-ai-gateway-config/dev/*.tfvars, zava-ai-platform/gateway (stacks, modules/naming), ai-platform ADR-0100–0107.",
                status="sub-aigw-dev")


def d07():
    d = D(1780, 1180)
    d.container("sub", 20, 25, 1300, 1140, "sub", "sub-ska-dev", icon="sub", cap="Subscription · zava-corp-phi",
                val="budget $75/mo · ≈ $190/mo if left on · Tier2 (prod Tier1: RPO 1 h, RTO 4 h)",
                props=[("Management group", "zava-corp-phi (PHI tag required, Bing grounding denied)"), ("Template", "zava-ai-platform/agent-landing-zone, pinned by tag"), ("Instance", "zava-staff-knowledge-assistant/infra (written)")])
    d.container("vnet", 35, 90, 600, 600, "vnet", "vnet-ska-dev-eus2-001", icon="vnet", val="10.100.68.0/22 · rg-ska-network-dev-eus2-001")
    d.container("s-agent", 45, 140, 580, 140, "snet", "snet-ska-dev-eus2-001-agent", icon="snet", val="10.100.68.0/24 · delegated Microsoft.App/environments")
    d.node("runtime", 60, 185, "agent", "Agent Service runtime", val="network-injected · caph-agents", w=260,
           props=[("Setup", "standard: BYO Storage, Cosmos DB, AI Search"), ("Capability host", "caph-agents"), ("Agents", "Foundry managed (prompt) agents and Hosted Agents")])
    d.lines(340, 196, ["Agent egress follows the spoke's", "route: 0.0.0.0/0 → 10.100.0.4", "DNS 10.100.0.228"], "t-small", gap=13)
    d.container("s-aca", 45, 290, 580, 85, "snet", "snet-ska-dev-eus2-001-aca", icon="snet", val="10.100.69.0/24 · optional: Container Apps (hosted agents, DTS workers)", cls="c-off")
    d.container("s-pe", 45, 385, 580, 175, "snet", "snet-ska-dev-eus2-001-pe", icon="snet", val="10.100.70.0/25 · 123 usable · 8 private endpoints")
    peps = [("aif", "Foundry"), ("blob-agent", "agent storage"), ("blob-docs", "documents"), ("cosmos", "Cosmos DB"), ("srch", "AI Search"), ("kv", "Key Vault"), ("acr", "ACR"), ("appcs", "App Config")]
    for i, (p, w) in enumerate(peps):
        d.node(f"pe-{p}", 58 + (i % 4) * 140, 430 + (i // 4) * 62, "pep", p, val=w, w=135, props=[("Private endpoint", f"pep-{p}-ska-dev-eus2-…"), ("DNS", "zone group by policy (no zone groups in the template, ai-platform ADR-0155)")])
    d.container("s-acr", 45, 570, 580, 105, "snet", "snet-ska-dev-eus2-001-acr", icon="snet", val="10.100.70.128/27 · ACR Tasks agent pool")
    d.node("pool", 60, 610, "pool", "pool-dev-eus2", val="S1 · 0 instances", w=200, props=[("Pool", "ACR Tasks agent pool"), ("Instances", "0 until a build needs it (ai-platform ADR-0161)")])

    d.container("rg", 650, 90, 655, 1060, "rg", "rg-ska-dev-eus2-001", icon="rg", sub="workload resource group (vending) · apply: Contributor + constrained RBAC Admin")
    d.container("aif", 665, 135, 625, 320, "zone", "aif-ska-dev-eus2-" + SFX, icon="foundry", val="Foundry account (AIServices S0) · no model deployments",
                props=[("Kind", "AIServices"), ("Models", "none — models are billed in the gateway"), ("Network injection", "snet-…-agent"), ("ADR", "ai-platform 0153")])
    d.node("proj", 680, 185, "project", "proj-ska-assistant-dev-eus2-001", val="Foundry project", w=230, props=[("Identity", "system-assigned (Model.Invoke via identity/assignments)"), ("Holds", "agents and connections; the data lives in the three BYO stores"), ("Its identity", "what the runtime signs in as: the roles on Cosmos DB, Storage and AI Search are on it")])
    d.node("caph", 925, 185, "agent", "caph-agents", val="capability host", w=170,
           props=[("What it is", "settings only, sends no data"), ("Conversations, runs", "cosmos-ska-dev-…"), ("Files", "agent storage"), ("Vector stores", "srch-ska-dev-…")])
    d.node("ag1", 1110, 185, "agent", "ska-staff-knowledge-assistant", val="prompt agent", w=165, props=[("Agent", "ska-staff-knowledge-assistant (agent/agent.yaml)"), ("Tools", "AI Search (knowledge), no web grounding")])
    d.row("cn-gw", 680, 270, "apim", "connection: AI gateway", val="category ApiManagement · key = write-only secret header", w=595,
          props=[("Target", f"apim-aigw-dev-eus2-{SFX} azure-openai-api"), ("Auth", "contract key + project managed identity token (Model.Invoke)"), ("Owner", "the landing zone (ai-platform ADR-0154)")])
    d.row("cn-srch", 680, 312, "search", "connection: AI Search", val="srch-ska-dev-… · Entra auth", w=595)
    d.row("cn-st", 680, 354, "storage", "connection: Storage + Cosmos DB", val="Agent Service standard setup (BYO)", w=595)
    d.row("cn-ai", 680, 396, "appinsights", "connection: Application Insights", val="tracing to the AI trace workspace", w=595)

    d.container("byo", 665, 470, 625, 165, "plain", "Agent Service standard setup — bring your own resources", icon="cosmos")
    d.node("cosmos", 680, 510, "cosmos", "cosmos-ska-dev-…", val="serverless · conversations", w=190, props=[("Name", f"cosmos-ska-dev-eus2-{SFX}"), ("Mode", "NoSQL serverless, continuous 7-day backup"), ("Holds", "conversations and runs (agent-definitions-v1, run-state-v1; ai-platform ADR-0033)"), ("Cost", "< $2/mo at lab volume")])
    d.node("st-agent", 885, 510, "storage", "agent storage", val="files · Entra only", w=190, props=[("Account", "st…ska…dev (naming module)"), ("Holds", "files uploaded to agents, working data (chunks, embeddings)")])
    d.node("srch", 1090, 510, "search", "srch-ska-dev-…", val="knowledge + vector stores", w=190, props=[("Name", f"srch-ska-dev-eus2-{SFX}"), ("SKU", "Basic, 1 × 1, semantic ranker free; keyword + semantic"), ("Holds", "the knowledge index the agent searches, and Agent Service vector stores"), ("Cost", "≈ $74/mo")])

    d.container("know", 665, 650, 300, 215, "plain", "Knowledge (ska ADR-0002, 0003)", icon="search")
    d.node("st-docs", 680, 690, "storage", "documents storage", val="synthetic policies, SOPs", w=270, props=[("Content", "synthetic policies, SOPs, formulary"), ("Separate account", "ai-platform ADR-0160")])
    d.node("sp", 680, 775, "sharepoint", "SharePoint Online", val="indexed with permissions · planned", w=270, off=True)
    d.container("supp", 980, 650, 310, 215, "plain", "Supporting services", icon="appconfig")
    d.row("kv", 992, 690, "keyvault", "kv-ska-dev-…", val="Standard · purge protection", w=286)
    d.row("appcs", 992, 730, "appconfig", "appcs-ska-dev-…", val="Developer (1 PE)", w=286)
    d.row("acr", 992, 770, "acr", "crskadeveus2" + SFX, val="Premium · ≈ $50/mo", w=286)
    d.row("appi", 992, 810, "appinsights", "appi-ska-dev-eus2-001", val="→ log-aigw-trace-dev", w=286)

    d.container("rbac", 665, 880, 625, 255, "note", "Role assignments made by the template (ai-platform ADR-0159)", icon="uami")
    d.lines(677, 928, [
        "project MI   Storage Blob Data Contributor (only its own containers — ABAC condition)",
        "project MI   Cosmos DB Built-in Data Contributor · Search Index Data Contributor",
        "Search MI    Storage Blob Data Reader (documents) · gateway Model.Invoke (embeddings)",
        "agents       Foundry-provisioned agent identities (ai-platform ADR-0032)",
        "apply id     Contributor + RBAC Admin (no Owner/UAA) · Network Contributor on spoke RG",
        "plan id      Landing Zone Plan Reader (list keys for refresh) — platform ADR-0123",
        "cross-sub    AMPLS scoped-resource role · Log Analytics Reader on rg-aigw-dev",
        "groups       App-ska-Owners, App-ska-Devs: Contributor (dev); Owners Reader (prod)",
    ], "t-val", gap=19)

    # externals
    d.text(1345, 50, "OUTSIDE THIS SUBSCRIPTION", "t-cap")
    d.node("x-apim", 1345, 70, "apim", "AI gateway (sub-aigw-dev)", val="contracts ska-assistant + ska-search-embeddings", w=410)
    d.node("x-trace", 1345, 160, "loganalytics", "log-aigw-trace-dev-eus2-001", val="App Insights workspace · 30 d", w=410)
    d.node("x-ampls", 1345, 250, "ampls", "ampls-hub-eus2-001 (sub-platform)", val="App Insights joins", w=410)
    d.node("x-fw", 1345, 340, "firewall", "afw-hub-eus2-001 · rcg-ska", val="Agent Service + ACR Tasks dependencies", w=410)
    d.node("x-dns", 1345, 430, "dns", "resolver 10.100.0.228", val="privatelink zones", w=410)
    d.node("x-portal", 1345, 520, "swa", "Agent portal (sub-portal)", val="calls the agent through the gateway (A2A)", w=410)
    d.node("x-sp", 1345, 610, "sharepoint", "Microsoft 365 / SharePoint", val="indexer app registration (planned)", w=410, off=True)
    d.container("cost", 1345, 720, 410, 230, "note", "Expected cost per environment (ai-platform ADR-0156)", icon="cost")
    d.lines(1357, 768, ["AI Search Basic            ≈ $74", "ACR Premium                ≈ $50", "8 private endpoints        ≈ $58", "App Configuration Dev      low", "Cosmos DB serverless       < $2",
                        "Storage ×2, Key Vault      < $3", "Foundry, App Insights      usage", "─────────────────────────────────", "≈ $185–200 a month before usage"], "t-val", gap=19)

    # flows
    rt = d.pt("runtime", "c")
    d.flow("f-model", [d.pt("cn-gw", "r"), (1300, 284), (1300, 104), d.pt("x-apim", "l")], "data", speed=80)
    rx = d.box["runtime"][0] + d.box["runtime"][2]
    gw_y = d.pt("cn-gw", "l")[1]
    d.flow("f-rt-gw", [(rx, 236), (646, 236), (646, gw_y), d.pt("cn-gw", "l")], "data", speed=80)
    # Standard setup: the runtime does every read and write, as the project's identity, where caph-agents says.
    bus_y = d.box["byo"][1] + 30                     # under the container title, just above the three stores
    for fid, store, what in (("f-threads", "cosmos", "conversations and runs"), ("f-files", "st-agent", "files"), ("f-search", "srch", "knowledge search + vector stores")):
        sx = d.pt(store, "t")[0]
        d.flow(fid, [(rx, 244), (640, 244), (640, bus_y), (sx, bus_y), d.pt(store, "t")], "data", speed=70, both=True,
               props=[("From", "Agent Service runtime (snet-…-agent)"), ("As", "the project's managed identity"), ("To", store), ("Carries", what), ("Path", "private endpoint in snet-…-pe")])
    d.callout("c-rt", 335, 182, 280, 1, ["The runtime does every read and write", "over private endpoints, as the project"], kind="data")
    d.callout("c-proj", 680, 262, 248, 2, ["Project identity = the badge", "it holds the roles on all three stores"], kind="data")
    d.callout("c-caph", 934, 262, 350, 3, ["caph-agents only says where things go:", "chats → Cosmos DB · files → Storage · vectors → AI Search"], kind="data")
    # Knowledge: AI Search pulls the documents (indexer); the runtime searches the index per question (f-search);
    # embeddings through the gateway are designed but blocked today (ska hand-over items 1-2, ska ADR-0107).
    dr = d.pt("st-docs", "r")
    gap_y = d.box["byo"][1] + d.box["byo"][3] + 7          # between the BYO box and the knowledge / supporting boxes
    sx = d.box["srch"][0] + 30
    d.flow("f-index", [dr, (dr[0] + 7, dr[1]), (dr[0] + 7, gap_y), (sx, gap_y), (sx, d.box["srch"][1] + d.box["srch"][3])], "data", speed=50,
           props=[("Who starts it", "the AI Search indexer (pulls)"), ("As", "the Search service's managed identity (Storage Blob Data Reader)"), ("Path", "storage firewall trusted-service exception (bypass AzureServices)"), ("Then", "chunks of 2,000 characters → index")])
    d.flow("f-emb", [d.pt("srch", "r"), (1310, 539), (1310, 115), (1345, 115)], "blocked", static=True, label="Embeddings via the gateway adapter (blocked by the network)",
           props=[("Auth", "solved: custom Web API skill + vectorizer send the contract key and a token for the gateway app (ska ADR-0121)"), ("To", "gateway /search-embeddings adapter → Azure OpenAI API (ai-platform ADR-0188)"), ("Blocked by", "no network entry from AI Search to the internal APIM yet (hand-over item 2, Security-Ops)"), ("When", "at indexing and for every question"), ("Fallback now", "vectorisation: none (keyword + semantic)")])
    d.callout("c-k1", 988, 662, 285, 1, ["AI Search's indexer pulls the documents,", "chunks them and writes the index"], kind="data")
    d.callout("c-k2", 680, 582, 248, 2, ["Each staff question: the runtime", "searches this index (private endpoint)"], kind="data")
    d.callout("c-k3", 1345, 145, 415, 3, ["Embeddings via the gateway: blocked by the network only",
                                           "Auth solved: custom Web API sends key + token (ska ADR-0121);",
                                           "no network entry to the internal APIM yet. Now: keyword + semantic."], kind="warn")
    d.flow("f-trace", [d.pt("appi", "r"), (1330, 824), (1330, 190), d.pt("x-trace", "l")], "log", speed=60)
    d.flow("f-ampls", [d.pt("appi", "r", 0, 6), (1336, 830), (1336, 280), d.pt("x-ampls", "l")], "mgmt", speed=40)
    d.flow("f-egress", [d.pt("runtime", "t"), (190, 130), (1325, 130), (1325, 370), d.pt("x-fw", "l")], "egress", speed=60)
    d.flow("f-portal", [d.pt("x-portal", "t"), (1550, 500), (1550, 140)], "data", speed=60)

    steps = [
        {"title": "Vended spoke", "text": "A /22 from the non-prod pool: Agent Service /24 (network injection), Container Apps /24 (optional), private endpoints /25, ACR Tasks /27.", "focus": ["vnet", "s-agent", "s-aca", "s-pe", "s-acr"]},
        {"title": "Foundry account and project", "text": "aif-ska-dev with project proj-ska-assistant-dev and capability host caph-agents. No model deployments: models live behind the gateway.", "focus": ["aif", "proj", "caph", "ag1"]},
        {"title": "Standard setup", "text": "One worker, three stores. ① The Agent Service runtime, inside the agent subnet, does every read and write over private endpoints. "
                 "② It signs in as the project's identity, which holds the roles on all three. ③ caph-agents only says where: conversations and runs → Cosmos DB, files → agent storage, "
                 "vector stores and the knowledge index → AI Search. The agent itself sends nothing; its knowledge tool is the runtime searching AI Search.",
         "focus": ["byo", "cosmos", "st-agent", "srch", "runtime", "proj", "caph", "ag1", "c-rt", "c-proj", "c-caph"], "flows": ["f-threads", "f-files", "f-search"]},
        {"title": "Model calls go to the gateway", "text": "The landing zone owns the Foundry → gateway connection: contract key (write-only header) + project identity token with Model.Invoke.", "focus": ["cn-gw", "x-apim", "runtime"], "flows": ["f-rt-gw", "f-model"]},
        {"title": "Knowledge", "text": "① AI Search's indexer pulls the synthetic documents with its own identity (through the storage firewall's trusted-service exception), splits them into chunks and writes the index. "
                 "② For each staff question the runtime searches that index. "
                 "③ Vector search needs embeddings from the gateway, at indexing and for every question. Auth is solved: Search's custom Web API skill and vectorizer "
                 "send the contract key and a token for the gateway app to its search-embeddings adapter (ska ADR-0121). Still blocked: Search can't reach the internal "
                 "APIM until a narrow network entry is approved (hand-over item 2). Until then: vectorisation: none, keyword + semantic search. "
                 "SharePoint (planned) will be indexed with permissions, without vectors.",
         "focus": ["know", "st-docs", "sp", "srch", "x-apim", "runtime", "c-k1", "c-k2", "c-k3"], "flows": ["f-index", "f-search", "f-emb"]},
        {"title": "Observability", "text": "App Insights writes to the gateway's AI trace workspace and joins the hub AMPLS — rights granted by vending's access key (ADR-0123).", "focus": ["appi", "x-trace", "x-ampls"], "flows": ["f-trace", "f-ampls"]},
        {"title": "Egress", "text": "Agent Service and ACR Tasks dependencies leave through the hub firewall (rcg-ska).", "focus": ["x-fw", "runtime"], "flows": ["f-egress"]},
    ]
    notes = """<ul><li>Template: <code>zava-ai-platform/agent-landing-zone</code> (23 tests) and <code>examples/ska</code>. The ska repository will instantiate it pinned by tag.</li>
<li>Unverified until the first dev apply: Foundry managed agents reaching the internal APIM through the BYO connection (risk R16).</li>
<li>Blocked today: AI Search embeddings through the gateway (red dashes). Auth is solved in code (custom Web API skill + vectorizer → <code>/search-embeddings</code> adapter, ska ADR-0121, ai-platform ADR-0188); the network entry waits for Security-Ops (item 2 of <code>zava-staff-knowledge-assistant/docs/handover-to-platform.md</code>).</li></ul>"""
    return page("07-agent-landing-zone.html", "Agent landing zone (staff knowledge assistant, dev)", "Foundry Agent Service in standard setup inside a vended Corp-PHI spoke: subnets, private endpoints, the bring-your-own resources, knowledge, connections to the AI gateway and the trace workspace, and the roles the template assigns.",
                d, steps, boxes=("sub", "rg", "vnet", "snet", "zone"), flows=("data", "log", "mgmt", "egress", "blocked"), notes=notes,
                sources="zava-ai-platform/agent-landing-zone (main.*.tf, variables.tf), ai-platform ADR-0150–0161, ska ADR-0001–0005.",
                status="sub-ska-dev")


def d08():
    d = D(1780, 1060)
    d.container("z-user", 20, 60, 190, 360, "plain", "Staff member", icon="user", sub="browser · Agent-Portal-Users")
    d.node("user", 40, 120, "user", "nurse@contoso.com", val="(synthetic user)", w=150)
    d.container("z-entra", 230, 20, 1530, 120, "zone", "Microsoft Entra ID (Zava tenant)", icon="entra")
    d.node("e-portal", 250, 60, "app", "app-portal-dev", val="SPA sign-in · access_as_user", w=230)
    d.node("e-gw", 900, 60, "app", "app-aigw-dev", val="Agent.Invoke · Model.Invoke", w=230)
    d.node("e-mi", 1420, 60, "uami", "project managed identity", val="token for api://<gateway>", w=230)

    d.container("z-portal", 230, 170, 470, 520, "sub", "sub-portal · portal dev", icon="sub", val="vnet-portal-dev-eus2-001 · 10.100.72.0/22")
    d.node("swa", 250, 230, "swa", "stapp-portal-dev-eus2-001", val="Static Web Apps Standard · React + MSAL", w=430)
    d.node("api", 250, 340, "containerapps", "FastAPI backend (Container Apps)", val="cae-portal-dev-eus2-001 · public ingress: SWA + Entra only", w=430)
    d.node("pcos", 250, 450, "cosmos", "cosmos-portal-dev-…", val="serverless · conversation index per user", w=210)
    d.node("papic", 470, 450, "apic", "API Center catalogue", val="agents filtered by app role", w=210)

    d.container("z-hub", 230, 720, 470, 320, "sub", "sub-platform · hub", icon="sub", val="vnet-hub-eus2-001 · 10.100.0.0/22")
    d.node("fw", 250, 780, "firewall", "afw-hub-eus2-001", val="10.100.0.4 · rcg-portal → rcg-aigw", w=210)
    d.node("dns", 470, 780, "dns", "dnspr-hub-eus2-001", val="10.100.0.228", w=210)
    d.node("law", 250, 900, "loganalytics", "log-mgmt-eus2-001", val="gateway + firewall logs (6 y)", w=430)

    d.container("z-gw", 720, 170, 520, 870, "sub", "sub-aigw-dev · AI gateway", icon="sub", val="vnet-aigw-dev-eus2-001 · 10.100.64.0/22")
    d.node("apim-a2a", 740, 230, "apim", "APIM · agent API (A2A)", val="validate-jwt Agent.Invoke + key", w=480)
    d.node("apim-llm", 740, 560, "apim", "APIM · LLM API (azure-openai-api)", val="JWT Model.Invoke + key · 10k TPM · 1M/month", w=480)
    d.node("pii", 740, 680, "language", "Language PII", val="anonymise / de-anonymise", w=150)
    d.node("cs", 905, 680, "safety", "Content Safety", val="Prompt Shields", w=150)
    d.node("gpt", 1070, 680, "openai", "gpt-5-nano", val="Data Zone Standard US", w=150)
    d.node("eh", 740, 800, "eventhub", "usage → Event Hub", val="tokens per contract", w=230)
    d.node("trace", 990, 800, "loganalytics", "log-aigw-trace-dev", val="anonymised LLM log · 30 d", w=230)
    d.node("kvg", 740, 920, "keyvault", "kv-aigw-dev-…", val="contract keys (write-only to the LZ)", w=480)

    d.container("z-ska", 1260, 170, 500, 870, "sub", "sub-ska-dev · agent landing zone", icon="sub", val="vnet-ska-dev-eus2-001 · 10.100.68.0/22")
    d.node("agent", 1280, 230, "agent", "ska-staff-knowledge-assistant (Agent Service)", val="proj-ska-assistant-dev · caph-agents", w=460)
    d.node("thread", 1280, 340, "cosmos", "cosmos-ska-dev-…", val="thread + messages", w=220)
    d.node("srch", 1520, 340, "search", "srch-ska-dev-…", val="hybrid + vector search", w=220)
    d.node("docs", 1520, 450, "storage", "documents", val="synthetic policies, SOPs", w=220)
    d.node("conn", 1280, 450, "apim", "gateway connection", val="key header + MI token", w=220)
    d.node("appi", 1280, 800, "appinsights", "appi-ska-dev-eus2-001", val="agent traces → trace workspace", w=460)

    d.container("z-legend", 20, 450, 190, 590, "note", "Values on the wire", icon="lock")
    d.lines(30, 498, ["Tokens", "  user → portal: ID + access", "  portal → APIM: OBO", "    aud api://app-aigw-dev", "    roles Agent.Invoke", "  agent → APIM: MI token", "    roles Model.Invoke",
                      "Keys", "  Ocp-Apim-Subscription-Key", "  per access contract", "Limits (dev)", "  ska-assistant 10k TPM,", "  1M tokens / month", "  embeddings 50k TPM",
                      "PHI handling", "  PII replaced before the", "  model and before logging;", "  caller body never logged", "Network", "  everything private;", "  east-west via firewall"], "t-val", gap=24)

    # numbered path
    F = [
        ("f1", [d.pt("user", "r"), (300, 150), d.pt("e-portal", "b")], "id", "Sign in with MSAL (Entra, Agent-Portal-Users only)"),
        ("f2", [d.pt("user", "r", 0, 20), d.pt("swa", "l")], "data", "Open the portal (SWA)"),
        ("f3", [d.pt("swa", "b"), d.pt("api", "t")], "data", "Ask a question"),
        ("f4", [d.pt("api", "r"), (690, 369), (690, 155), (900, 115)], "id", "OBO exchange for the gateway"),
        ("f5", [d.pt("api", "b", -100, 0), d.pt("fw", "t", 0, 0)], "data", "Egress via the hub firewall"),
        ("f6", [d.pt("fw", "r", 0, -10), (710, 800), (710, 259), d.pt("apim-a2a", "l")], "data", "Through the firewall to APIM"),
        ("f7", [d.pt("apim-a2a", "r"), d.pt("agent", "l")], "data", "A2A call to the agent"),
        ("f8", [d.pt("agent", "b", -120, 0), d.pt("thread", "t")], "data", "Thread stored"),
        ("f9", [d.pt("agent", "b", 120, 0), d.pt("srch", "t")], "data", "Retrieve knowledge"),
        ("f10", [d.pt("agent", "b", -200, 0), (1300, 420), d.pt("conn", "t")], "data", "Model call via the connection"),
        ("f11", [d.pt("conn", "l"), (1250, 479), (1250, 589), d.pt("apim-llm", "r")], "data", "LLM API with MI token + key"),
        ("f12", [d.pt("apim-llm", "b", -165, 0), d.pt("pii", "t")], "data", "Anonymise PII"),
        ("f13", [d.pt("pii", "r"), d.pt("cs", "l")], "data", "Content safety"),
        ("f14", [d.pt("cs", "r"), d.pt("gpt", "l")], "data", "Model"),
        ("f15", [d.pt("apim-llm", "b", -50, 0), (930, 640), (855, 640), d.pt("eh", "t")], "log", "Usage event"),
        ("f16", [d.pt("apim-llm", "b", 140, 0), (1100, 760), d.pt("trace", "t")], "log", "Anonymised LLM log"),
        ("f17", [d.pt("appi", "l"), (1240, 829), (1240, 860), d.pt("trace", "r")], "log", "Agent traces"),
        ("f18", [d.pt("api", "b", 0, 0), (465, 440), d.pt("pcos", "t")], "data", "Conversation indexed"),
    ]
    for fid, pts, kind, label in F:
        d.flow(fid, pts, kind, speed=85, props=[("Step", label)])
    pins = [("1", 300, 150), ("2", 222, 250), ("3", 465, 320), ("4", 690, 300), ("5", 365, 700), ("6", 710, 520), ("7", 1250, 255), ("8", 1390, 320),
            ("9", 1630, 318), ("10", 1300, 430), ("11", 1250, 535), ("12", 815, 668), ("13", 897, 715), ("14", 1062, 715), ("15", 900, 640), ("16", 1125, 650), ("17", 1250, 845), ("18", 465, 440)]
    for n, x, y in pins:
        d.pin(x, y, n)

    steps = [
        {"title": "Sign in", "text": "MSAL in the SPA signs the user in to app-portal-dev; only members of Agent-Portal-Users are assigned (Entra Free: direct user assignments).", "flows": ["f1", "f2"], "focus": ["user", "e-portal", "swa"]},
        {"title": "Ask", "text": "The SPA sends the question to the FastAPI backend; the backend lists the agents the user's app roles allow (API Center).", "flows": ["f3"], "focus": ["swa", "api", "papic"]},
        {"title": "On-behalf-of", "text": "The backend exchanges the user's token for one with audience api://<app-aigw-dev> and role Agent.Invoke.", "flows": ["f4"], "focus": ["api", "e-gw"]},
        {"title": "Through the hub", "text": "Portal spoke → firewall (10.100.0.4, rcg-portal/rcg-aigw) → gateway spoke; DNS from the resolver.", "flows": ["f5", "f6"], "focus": ["fw", "dns", "apim-a2a"]},
        {"title": "Gateway → agent", "text": "APIM validates the token and the contract key, then calls the ska agent over A2A.", "flows": ["f7"], "focus": ["apim-a2a", "agent"]},
        {"title": "Agent works", "text": "The Agent Service stores the thread in Cosmos DB and retrieves knowledge from AI Search (permission-trimmed for SharePoint content).", "flows": ["f8", "f9"], "focus": ["agent", "thread", "srch", "docs"]},
        {"title": "Model call", "text": "The agent calls the model through its gateway connection: contract key + project identity token with Model.Invoke.", "flows": ["f10", "f11"], "focus": ["conn", "apim-llm", "e-mi"]},
        {"title": "PHI-safe inference", "text": "APIM anonymises PII, checks content safety, calls gpt-5-nano (Data Zone US), de-anonymises the answer.", "flows": ["f12", "f13", "f14"], "focus": ["pii", "cs", "gpt", "apim-llm"]},
        {"title": "Record", "text": "Token usage to Event Hub (showback), anonymised LLM log and agent traces to the 30-day trace workspace.", "flows": ["f15", "f16", "f17"], "focus": ["eh", "trace", "appi"]},
        {"title": "Answer", "text": "The answer returns along the same path; the backend indexes the conversation for the user in Cosmos DB.", "flows": ["f18"], "focus": ["pcos", "api", "swa", "user"]},
    ]
    notes = """<ul><li>Target flow: every hop is written and mock-tested; nothing is deployed. Live checks pending: Foundry agents → internal APIM (R16) and AI Search vectorisation (off by the owner's decision OD-51, ska ADR-0120).</li>
<li>Pins mark the order of the walk-through; play it to see each hop animated with its values.</li></ul>"""
    return page("08-end-to-end-request.html", "End-to-end request", "A staff member asks the knowledge assistant a question: every hop from the browser to the model and back, with the tokens, roles, keys, limits and network path on the way.",
                d, steps, boxes=("sub", "zone"), flows=("data", "id", "log"), notes=notes,
                sources="architecture.md §11, portal ADR-0001–0011, ai-platform ADR-0029, 0154, gateway-config contracts.",
                status="target flow")
