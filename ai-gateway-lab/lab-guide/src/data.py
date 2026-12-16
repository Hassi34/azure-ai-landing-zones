"""Every value the AI gateway lab guide shows, in one place. Values match the code of the three repositories
(aiplz-platform, aiplz-gateway-config, agent-staff-assistant), release v1.0.0.

Decisions behind these values: page 15 (ADRS below). What the prerequisite checks should answer: EXPECTED below.
Globally unique names carry SFX: 5 hex characters derived from the subscription ID by the naming module (ADR-032):
"a23d5" for sub-platform (bootstrap prints the same as its output name_suffix).
"""
SFX = "a23d5"   # = substr(sha256("<subscription id>/aiplz"), 0, 5) for sub-platform; bootstrap prints it (name_suffix)

# ----------------------------------------------------------------------------------------------- the lab
LAB = {
    "name": "AI gateway lab",
    "folder": "LandingZones/ai-gateway-lab",
    "guide": "LandingZones/ai-gateway-lab/lab-guide/index.html",
    "goal": "Rehearse the AI platform engineer role of a US hospital: a private AI gateway (APIM) in front of Azure OpenAI "
            "models, with agent landing zones attached privately, everything deployed by Azure DevOps.",
    "rule": "Application → gateway → model traffic is private end to end: it never crosses the internet. One named exception: "
            "Foundry prompt agents reach the gateway's Foundry entrance from Microsoft's managed agent inference plane "
            "(ADR-050), with their identity and their own gateway key (ADR-053).",
    "data": "Synthetic data only (HIPAA-style controls practised, no PHI).",
}
TENANT = {"name": "Zava", "domain": "contoso.com", "id": "11111111-1111-4111-8111-111111111111",
          "licence": "Entra ID Free (Security Defaults)"}
SUB = {"name": "sub-platform", "id": "22222222-2222-4222-8222-222222222222",
       "offer": "Free Trial: $200 credit, usable for 30 days from sign-up; spending limit on (services stop, no bill)",
       "region": "East US 2", "region_code": "eastus2", "short": "eus2"}
# Azure DevOps: one project for the platform team and one per agent workload, each created by the bootstrap (ADR-047,
# ADR-052).
# "project" is the platform team's project (aiplz-platform, aiplz-gateway-config, lab-up, lab-down).
ADO = {"org": "contoso-healthcare", "url": "https://dev.azure.com/contoso-healthcare", "project": "ai-platform",
       "agent_project": "agent-sta",
       "projects": [
           {"name": "ai-platform", "team": "AI platform team", "repos": ["aiplz-platform", "aiplz-gateway-config"],
            "pipelines": 6, "connections": 8, "environments": 4,
            "how": "the platform team's project (bootstrap, setup step 2.2)",
            "people": "platform engineers and gateway operators own its repositories; app developers are Readers (they "
                      "open onboarding pull requests in aiplz-gateway-config); Security reviews"},
           {"name": "agent-sta", "team": "App team of workload sta (the staff assistant workload)", "repos": ["agent-staff-assistant"],
            "pipelines": 4, "connections": 4, "environments": 2,
            "how": "vended by the bootstrap from agent_workloads.sta (ADR-047, ADR-052)",
            "people": "grp-agent-sta-devs are Contributors; platform engineers and Security are Readers"},
       ],
       # The agent project's job identity reads the platform project (templates, scripts, module sources, lab-up).
       "build_identity": "agent-sta Build Service (contoso-healthcare)",
       "agents": "Microsoft-hosted (ubuntu-latest)",
       "grant": "Free tier: 1 parallel job · 60 min per job · 1,800 min per month",
       "self_hosted": "1 free self-hosted parallel job (fallback)"}

# What the prerequisite checks (setup guide, chapter 1 "Before you start") should answer on a fresh trial subscription.
EXPECTED = {
    "model_quota": "gpt-5-mini GlobalStandard 500K TPM · text-embedding-3-small DataZoneStandard 1,000K TPM · gpt-5-nano 0",
    "account_quota": "AIServices.S0.AccountCount 100 (OpenAI.S0 = 1, not used)",
    "apim_skus": "Developer and StandardV2 offered in eastus2, no restrictions",
    "hosted_grant": "1 Microsoft-hosted job, 1,800 min/month",
    "providers": "All 12 registered: Microsoft.CognitiveServices, ApiManagement, App, ContainerRegistry, OperationalInsights, "
                 "Insights, Network, ManagedIdentity, Storage, Web, Consumption, KeyVault",
}
# The persona groups (setup step 1.9). Object IDs are not secret; bootstrap reads them from
# aiplz-platform/bootstrap/bootstrap.auto.tfvars (written in setup step 2.2): the four platform groups in
# persona_group_object_ids, the workload team's group in agent_workloads.sta.developers_group_object_id (ADR-047).
GROUP_IDS = [
    ("platform_engineers", "grp-aiplz-platform-engineers", "44444444-4444-4444-8444-000000000001", "john.doe@contoso.com"),
    ("gateway_operators", "grp-aiplz-gateway-operators", "44444444-4444-4444-8444-000000000002", "john.doe@contoso.com"),
    ("developers_group_object_id", "grp-agent-sta-devs", "44444444-4444-4444-8444-000000000003", "lab-appdev"),
    ("security", "grp-aiplz-security", "44444444-4444-4444-8444-000000000004", "lab-security"),
    ("finops", "grp-aiplz-finops", "44444444-4444-4444-8444-000000000005", "lab-finops"),
]
APIM_PUBLISHER_EMAIL = "john.doe@contoso.com"

# ----------------------------------------------------------------------------------------------- personas and repos
# (persona, Entra group, played by, does, repo rights)
PERSONAS = [
    ("AI platform engineer", "grp-aiplz-platform-engineers", "You",
     "Builds and runs the AI hub: network, models, APIM, monitoring, the agent landing zone template, pipeline templates",
     "Owns aiplz-platform; approves prod deployments; Reader in agent-sta"),
    ("Gateway operator", "grp-aiplz-gateway-operators", "You (AI platform team)",
     "Publishes APIs and policies, onboards apps, sets token limits",
     "Owns aiplz-gateway-config; merges onboarding PRs"),
    ("App team (agent developer)", "grp-agent-sta-devs", "A test user you create",
     "Builds the staff assistant and its landing zone from the template; asks for gateway access by PR",
     "Owns agent-staff-assistant (Contributors in its own project, agent-sta); Reader in ai-platform, may open PRs in "
     "aiplz-gateway-config/onboarding"),
    ("Security & compliance", "grp-aiplz-security", "A test user you create",
     "Reviews network and onboarding changes, approves prod, reads logs",
     "Required reviewer on network/ and onboarding/; Reader in agent-sta; no write access"),
    ("FinOps", "grp-aiplz-finops", "A test user you create",
     "Reads token usage per app and budget alerts", "No repo; Cost Management Reader + the showback workbook"),
]

# The aiplz-platform release the other repositories pin (shared pipeline templates, modules naming and agent-landing-zone).
RELEASE = "v1.0.0"
RELEASE_BRANCH = "release/v1"  # the shared pipeline templates and scripts (ADR-054)
# "project": the Azure DevOps project the repository lives in (ADR-047).
REPOS = [
    {"key": "platform", "name": "aiplz-platform", "project": "ai-platform", "persona": "AI platform engineer",
     "group": "grp-aiplz-platform-engineers",
     "holds": ["bootstrap/ (run from your laptop: once, then to vend or change an agent workload)",
               "stacks/governance · network · monitoring · identity · ai-services · gateway",
               f"modules/ (11, incl. naming and agent-landing-zone, released by the git tag {RELEASE})",
               "functions/usage-ledger (the optional usage pipeline's function, ADR-051)",
               "pipelines/ (shared templates + this repo's pipelines, lab-up / lab-down) · scripts/"],
     "pipelines": ["aiplz-platform-ci", "aiplz-platform-cd", "lab-up", "lab-down"],
     "state": "tfstate-platform", "cadence": "Rarely (monthly)", "blast": "Every app",
     "reviewers": "Platform engineers; Security on network/"},
    {"key": "gwcfg", "name": "aiplz-gateway-config", "project": "ai-platform", "persona": "Gateway operator",
     "group": "grp-aiplz-gateway-operators",
     "holds": ["stacks/apis (the API, backends, shared policy fragments, diagnostics)",
               "onboarding/<env>/landing-zones/<workload>.yaml (one per landing zone: VNet, owner, PHI boundary) + its schema",
               "onboarding/<env>/<agent>.yaml (one per agent: callers, models, token limits, data protection) + schema.json",
               "stacks/landing-zone (one state per landing zone: peering + DNS link) · stacks/onboarding (one state per agent)",
               "policies/ (XML templates, golden-file tested)"],
     "pipelines": ["aiplz-gateway-config-ci", "aiplz-gateway-config-cd"],
     "state": "tfstate-gateway-config", "cadence": "Weekly", "blast": "One landing zone or one agent",
     "reviewers": "Gateway operators; Security on onboarding/"},
    {"key": "agent", "name": "agent-staff-assistant", "project": "agent-sta", "persona": "App team", "group": "grp-agent-sta-devs",
     "holds": [f"infra/ (the workload's landing zone once: template module pinned to {RELEASE}; per container agent its app and test job; agents.tf lists the agents)",
               "agents/<name>/ (one folder per container agent: Python, Microsoft Agent Framework, Dockerfile, unit tests, the in-VNet smoke test package)",
               "tests/test_workload.py (the agents, the infra map and the pipelines' agent lists agree)"],
     "pipelines": ["agent-staff-assistant-ci", "agent-staff-assistant-cd", "agent-staff-assistant-up", "agent-staff-assistant-down"],
     "state": "tfstate-agent-sta", "cadence": "Daily", "blast": "This workload only",
     "reviewers": "App team"},
]

APP = {"name": "staff assistant", "code": "sta", "agent": "staff-assistant", "agent_code": "asst", "repo": "agent-staff-assistant",
       "does": "Answers hospital staff questions about (synthetic) admin policies — leave, IT access, badges, parking — "
               "from 12 short policy snippets it ranks with embeddings; refuses clinical and patient questions.",
       "runtime": "Python container on Azure Container Apps (internal environment), Microsoft Agent Framework",
       "calls": "gpt-5-mini (chat) and text-embedding-3-small (embeddings) through the gateway, with its managed identity token and its gateway key"}

# One landing zone per agent WORKLOAD (ADR-052): one owner, one data and compliance scope, one lifecycle; several agents.
# The staff assistant workload (code sta) has one real agent; the guide's Foundry steps add a Foundry agent in dev.
WORKLOAD = {"code": "sta", "owner": "grp-agent-sta-devs", "boundary": "non-phi", "repo": "agent-staff-assistant",
            "project": "agent-sta"}
# (agent = onboarding file name, kind, code, what it is, its gateway caller per environment)
AGENTS = [
    ("staff-assistant", "container", "asst", "the staff assistant: our Python container (ca-agent-sta-asst-<env>, its smoke job caj-agent-sta-asst-test-<env>)",
     "id-agent-sta-asst-<env>-eus2 (user-assigned)"),
    ("staff-assistant-foundry", "foundry", "fdry", "optional, dev only, none by default: Foundry Agent Service v2 prompt agents in their own project (ADR-050)",
     "proj-agent-sta-fdry-<env> (the project's system-assigned identity)"),
]
# Hard boundaries: what never shares one landing zone (ADR-052).
BOUNDARIES = [
    ("Departments or owners", "one owner group per workload; an agent file's owner_group must equal its landing zone's"),
    ("PHI and non-PHI data", "data_boundary phi | non-phi on the landing zone; highly_confidential agents only in phi landing zones, every other classification only in non-phi ones (Terraform and aiplz-gateway-config refuse the mix)"),
    ("Internet-facing and internal agents", "the lab's agents are internal; an internet-facing agent is another workload with its own ingress design"),
]

# ----------------------------------------------------------------------------------------------- network
SUPERNET = "10.60.0.0/16"
NET = {
    "dev": {
        "block": "10.60.0.0/20",
        "hub": {"vnet": "vnet-aiplz-hub-dev-eus2", "rg": "rg-aiplz-net-dev-eus2", "cidr": "10.60.0.0/22",
                "subnets": [("snet-apim-out", "10.60.0.0/26", "APIM Standard v2 outbound VNet integration · delegated Microsoft.Web/serverFarms · nsg-apim-out"),
                            ("snet-pe", "10.60.0.64/26", "private endpoints: APIM gateway (inbound), Foundry; optional: de-identification (deid_enabled), Event Hubs (usage_pipeline_enabled) · nsg-pe"),
                            ("snet-func", "10.60.0.128/27", "only with usage_pipeline_enabled (off in the lab, ADR-051): the usage ledger function's VNet integration · delegated Microsoft.App/environments · nsg-func"),
                            ("(free)", "10.60.1.0/24", "reserved: a second gateway, or a /24 integration subnet for scale-out")]},
        "app": {"vnet": "vnet-agent-sta-dev-eus2", "rg": "rg-agent-sta-dev-eus2", "cidr": "10.60.4.0/22",
                "subnets": [("snet-aca", "10.60.4.0/26", "Container Apps environment (internal) · delegated Microsoft.App/environments · app + test job"),
                            ("snet-pe", "10.60.4.64/27", "the landing zone's own private endpoints: its Key Vault (pe-kv-agent-sta-dev, ADR-053) · nsg-agent-sta-pe")]},
        "next_app": "10.60.8.0/22",
    },
    "prod": {
        "block": "10.60.16.0/20",
        "hub": {"vnet": "vnet-aiplz-hub-prod-eus2", "rg": "rg-aiplz-net-prod-eus2", "cidr": "10.60.16.0/22",
                "subnets": [("snet-apim-out", "10.60.16.0/26", "APIM Standard v2 outbound VNet integration · delegated Microsoft.Web/serverFarms · nsg-apim-out"),
                            ("snet-pe", "10.60.16.64/26", "private endpoints: APIM gateway (inbound), Foundry; optional: de-identification (deid_enabled), Event Hubs (usage_pipeline_enabled) · nsg-pe"),
                            ("snet-func", "10.60.16.128/27", "only with usage_pipeline_enabled (off in the lab, ADR-051): the usage ledger function's VNet integration · delegated Microsoft.App/environments · nsg-func"),
                            ("(free)", "10.60.17.0/24", "reserved: a second gateway, or a /24 integration subnet for scale-out")]},
        "app": {"vnet": "vnet-agent-sta-prod-eus2", "rg": "rg-agent-sta-prod-eus2", "cidr": "10.60.20.0/22",
                "subnets": [("snet-aca", "10.60.20.0/26", "Container Apps environment (internal) · app + test job"),
                            ("snet-pe", "10.60.20.64/27", "the landing zone's own private endpoints: its Key Vault (pe-kv-agent-sta-prod, ADR-053)")]},
        "next_app": "10.60.24.0/22",
    },
}

# Private DNS. (zone, linked to, records, why)
DNS = {
    "dev": [
        ("privatelink.azure-api.net", "dev hub + landing zone VNets", "A <apim> → APIM private endpoint", "Standard v2 inbound private endpoint"),
        ("privatelink.cognitiveservices.azure.com", "dev hub VNet only", "A <foundry> → Foundry private endpoint", "APIM reaches Foundry privately"),
        ("privatelink.openai.azure.com", "dev hub VNet only", "A <foundry>", "Azure OpenAI endpoint of the same account"),
        ("privatelink.vaultcore.azure.net", "dev hub + landing zone VNets", "A kvagentstadev<sfx> → the landing zone's Key Vault private endpoint",
         "the agents read their gateway key privately; the record is written by the landing zone's attachment (ADR-053)"),
        ("privatelink.services.ai.azure.com", "dev hub VNet only", "A <foundry>", "Foundry project endpoint"),
    ],
    "prod": [
        ("privatelink.azure-api.net", "prod hub + landing zone VNets", "A <apim> → APIM private endpoint", "Standard v2 inbound private endpoint"),
        ("privatelink.cognitiveservices.azure.com", "prod hub VNet only", "A <foundry>", "APIM reaches Foundry privately"),
        ("privatelink.openai.azure.com", "prod hub VNet only", "A <foundry>", ""),
        ("privatelink.vaultcore.azure.net", "prod hub + landing zone VNets", "A kvagentstaprod<sfx> → the landing zone's Key Vault private endpoint",
         "the agents read their gateway key privately; the record is written by the landing zone's attachment (ADR-053)"),
        ("privatelink.services.ai.azure.com", "prod hub VNet only", "A <foundry>", ""),
    ],
}

# NSG rules, as in the code (aiplz-platform modules/network-hub and modules/agent-landing-zone).
# (nsg, direction, priority, source → destination, port, action, why). <env> = dev | prod.
NSG = [
    ("nsg-aiplz-apim-out-<env>-eus2", "Out", 100, "snet-apim-out → hub snet-pe (Foundry private endpoint)", "443", "Allow", "APIM → models and Content Safety, through VNet integration"),
    ("nsg-aiplz-apim-out-<env>-eus2", "Out", 110, "snet-apim-out → AzureKeyVault", "443", "Allow", "required by Microsoft for APIM v2 VNet integration"),
    ("nsg-aiplz-apim-out-<env>-eus2", "Out", 120, "snet-apim-out → AzureActiveDirectory", "443", "Allow", "token validation metadata, managed identity (not yet confirmed on a deployment)"),
    ("nsg-aiplz-apim-out-<env>-eus2", "Out", 130, "snet-apim-out → AzureMonitor", "443", "Allow", "App Insights telemetry (lab compromise: public ingestion)"),
    ("nsg-aiplz-apim-out-<env>-eus2", "Out", 140, "snet-apim-out → Event Hubs private endpoint (ASG asg-aiplz-evh-pe); only with usage_pipeline_enabled", "443, 5671–5672", "Allow", "the optional usage pipeline (off in the lab): usage events to Event Hubs (ADR-051)"),
    ("nsg-aiplz-apim-out-<env>-eus2", "Out", 4000, "Any → Internet", "*", "Deny", "nothing else leaves through the integration subnet"),
    ("nsg-aiplz-pe-<env>-eus2", "In", 100, "env app range (/20) → APIM private endpoint (ASG asg-aiplz-apim-pe)", "443", "Allow", "apps call the gateway; the ASG follows the endpoint's IP at every lab-up"),
    ("nsg-aiplz-pe-<env>-eus2", "In", 110, "snet-apim-out → Foundry private endpoint (ASG asg-aiplz-aif-pe)", "443", "Allow", "only the gateway reaches the models"),
    ("nsg-aiplz-pe-<env>-eus2", "In", 120, "snet-apim-out → de-identification private endpoint (ASG asg-aiplz-deid-pe); only with deid_enabled", "443", "Allow", "the optional PII detector (off in the lab): only the gateway reaches it"),
    ("nsg-aiplz-pe-<env>-eus2", "In", 130, "snet-apim-out → Event Hubs private endpoint (ASG asg-aiplz-evh-pe); only with usage_pipeline_enabled", "443, 5671–5672", "Allow", "the optional usage pipeline (off in the lab): only the gateway sends usage events"),
    ("nsg-aiplz-pe-<env>-eus2", "In", 140, "snet-func → Event Hubs private endpoint (ASG asg-aiplz-evh-pe); only with usage_pipeline_enabled", "443, 5671–5672", "Allow", "only the usage ledger function reads them"),
    ("nsg-aiplz-pe-<env>-eus2", "In", 4000, "Any → Any", "*", "Deny", "nothing else reaches the private endpoints, even by IP"),
    ("nsg-aiplz-func-<env>-eus2", "Out", 100, "snet-func → Event Hubs private endpoint (ASG asg-aiplz-evh-pe)", "443, 5671–5672", "Allow", "only with usage_pipeline_enabled: the function's Event Hubs trigger"),
    ("nsg-aiplz-func-<env>-eus2", "Out", "110–130", "snet-func → Storage, AzureMonitor, AzureActiveDirectory", "443", "Allow", "its storage (service endpoint), the Logs Ingestion API and telemetry, tokens (lab compromise: public endpoints)"),
    ("nsg-aiplz-func-<env>-eus2", "Out", 4000, "Any → Internet", "*", "Deny", "nothing else leaves snet-func"),
    ("nsg-aiplz-func-<env>-eus2", "In", 4000, "Any → Any", "*", "Deny", "no inbound through the integration subnet"),
    ("nsg-agent-sta-aca-<env>-eus2", "Out", 100, "snet-aca → hub snet-pe (the gateway's private endpoint)", "443", "Allow", "the model path: app → gateway"),
    ("nsg-agent-sta-aca-<env>-eus2", "Out", 101, "snet-aca → snet-pe (the landing zone's own private endpoints)", "443", "Allow", "the agents read their gateway keys from the Key Vault (ADR-053)"),
    ("nsg-agent-sta-aca-<env>-eus2", "Out", "110–115", "snet-aca → AzureActiveDirectory, AzureContainerRegistry, Storage.EastUS2, MicrosoftContainerRegistry, AzureFrontDoor.FirstParty, AzureMonitor", "443", "Allow",
     "token, image pull, platform images, telemetry: what Microsoft requires for Container Apps (service tags — a lab compromise)"),
    ("nsg-agent-sta-aca-<env>-eus2", "Out", 120, "snet-aca → 168.63.129.16 (Azure DNS)", "53", "Allow", "name resolution"),
    ("nsg-agent-sta-aca-<env>-eus2", "Out", 130, "snet-aca → snet-aca", "*", "Allow", "Container Apps infrastructure inside the subnet"),
    ("nsg-agent-sta-aca-<env>-eus2", "Out", 4000, "Any → Internet", "*", "Deny", "no internet"),
    ("nsg-agent-sta-aca-<env>-eus2", "In", 100, "AzureLoadBalancer → snet-aca", "30000–32767", "Allow", "Container Apps health probes"),
    ("nsg-agent-sta-pe-<env>-eus2", "In", 100, "snet-aca → snet-pe", "443", "Allow", "only the agents reach the Key Vault's private endpoint"),
    ("nsg-agent-sta-pe-<env>-eus2", "In", 4000, "Any → Any", "*", "Deny", "nothing else"),
]
# Application security groups on the hub's private endpoints (network stack creates them; the endpoints join them).
ASGS = [("asg-aiplz-apim-pe-<env>-eus2", "APIM private endpoint pe-apim-aiplz-<env> (gateway stack)"),
        ("asg-aiplz-aif-pe-<env>-eus2", "Foundry private endpoint pe-aif-aiplz-<env> (ai-services stack)"),
        ("asg-aiplz-deid-pe-<env>-eus2", "only with deid_enabled (off in the lab): de-identification private endpoint pe-deid-aiplz-<env> (ai-services stack)"),
        ("asg-aiplz-evh-pe-<env>-eus2", "only with usage_pipeline_enabled (off in the lab): Event Hubs private endpoint pe-evhns-aiplz-<env> (monitoring stack, ADR-051)")]

# ----------------------------------------------------------------------------------------------- resources
RES = {
    "dev": {
        "rg_gw": "rg-aiplz-gw-dev-eus2", "rg_net": "rg-aiplz-net-dev-eus2", "rg_mon": "rg-aiplz-mon-dev-eus2",
        "rg_ai": "rg-aiplz-ai-dev-eus2",
        "apim": f"apim-aiplz-dev-eus2-{SFX}", "apim_sku": "Standard v2 (1 unit, 99.95% SLA)",
        "apim_mode": "inbound private endpoint + outbound VNet integration; the 2nd apply of the gateway stack keeps public access on for "
                     "the Foundry entrance (foundry_agents_enabled, ADR-035, ADR-050), and /openai answers only the "
                     "private network",
        "apim_cost": "≈ $0.96/hour (≈ $23/day if left on)",
        "apim_host": f"apim-aiplz-dev-eus2-{SFX}.azure-api.net", "apim_create": "minutes",
        "foundry": f"aif-aiplz-dev-eus2-{SFX}",
        "models": [("gpt-5-mini", "GlobalStandard", 100, "chat"), ("text-embedding-3-small", "DataZoneStandard", 100, "embeddings")],
        "law": "log-aiplz-dev-eus2", "appi": "appi-aiplz-dev-eus2",
        "aca_env": "cae-agent-sta-dev-eus2", "app": "ca-agent-sta-asst-dev", "test_job": "caj-agent-sta-asst-test-dev",
        "app_identity": "id-agent-sta-asst-dev-eus2", "probe_identity": "id-agent-sta-probe-dev-eus2", "entra_app": "app-aigw-dev",
        "foundry_project": "proj-agent-sta-fdry-dev", "vnet": "vnet-agent-sta-dev-eus2",
        "key_vault": f"kvagentstadev{SFX}", "key_vault_pe": "pe-kv-agent-sta-dev",
        "app_law": "log-agent-sta-dev-eus2", "cae_infra_rg": "rg-agent-sta-cae-dev-eus2",
        "pe": ["pe-apim-aiplz-dev", "pe-aif-aiplz-dev"],
        "uptime": "On demand (lab-up / lab-down, nightly down)", "cost_day": "≈ $1/hour while up",
    },
    "prod": {
        "rg_gw": "rg-aiplz-gw-prod-eus2", "rg_net": "rg-aiplz-net-prod-eus2", "rg_mon": "rg-aiplz-mon-prod-eus2",
        "rg_ai": "rg-aiplz-ai-prod-eus2",
        "apim": f"apim-aiplz-prod-eus2-{SFX}", "apim_sku": "Standard v2 (1 unit, 99.95% SLA)",
        "apim_mode": "inbound private endpoint + outbound VNet integration; the 2nd apply of the gateway stack keeps public access on for "
                     "the Foundry entrance (foundry_agents_enabled, ADR-035, ADR-050), and /openai answers only the "
                     "private network",
        "apim_cost": "≈ $0.96/hour (≈ $23/day if left on)",
        "apim_host": f"apim-aiplz-prod-eus2-{SFX}.azure-api.net", "apim_create": "minutes",
        "foundry": f"aif-aiplz-prod-eus2-{SFX}",
        "models": [("gpt-5-mini", "GlobalStandard", 300, "chat"), ("text-embedding-3-small", "DataZoneStandard", 300, "embeddings")],
        "law": "log-aiplz-prod-eus2", "appi": "appi-aiplz-prod-eus2",
        "aca_env": "cae-agent-sta-prod-eus2", "app": "ca-agent-sta-asst-prod", "test_job": "caj-agent-sta-asst-test-prod",
        "app_identity": "id-agent-sta-asst-prod-eus2", "probe_identity": "id-agent-sta-probe-prod-eus2", "entra_app": "app-aigw-prod",
        "foundry_project": "proj-agent-sta-fdry-prod", "vnet": "vnet-agent-sta-prod-eus2",
        "key_vault": f"kvagentstaprod{SFX}", "key_vault_pe": "pe-kv-agent-sta-prod",
        "app_law": "log-agent-sta-prod-eus2", "cae_infra_rg": "rg-agent-sta-cae-prod-eus2",
        "pe": ["pe-apim-aiplz-prod", "pe-aif-aiplz-prod"],
        "uptime": "On demand (lab-up / lab-down, nightly down)", "cost_day": "≈ $1/hour while up",
    },
}
SHARED = {
    "rg_state": "rg-aiplz-tfstate-eus2", "state_sa": f"staiplztf{SFX}",
    "state_containers": ["tfstate-bootstrap", "tfstate-platform", "tfstate-gateway-config", "tfstate-agent-sta"],
    "state_key": "<env>/<stack>.tfstate (governance: shared/governance.tfstate; landing-zone attachments: <env>/landing-zones/<workload>.tfstate; onboarding: <env>/onboarding/<agent>.tfstate; bootstrap: bootstrap/bootstrap.tfstate)",
    "rg_cicd": "rg-aiplz-cicd-eus2",
    "suffix": "5 hex characters derived from the subscription ID (ADR-032); bootstrap prints it",
    "lab_state_tag": "lab-state (up | down) on rg-aiplz-net-<env>-eus2 (ADR-029)",
    "release_tag": f"{RELEASE} (aiplz-platform: the Terraform modules; the shared pipeline templates and scripts are on the "
                   f"protected branch {RELEASE_BRANCH}, ADR-054; both made with the first push, setup step 2.4)",
    "rg_app_shared": "rg-agent-sta-shared-eus2", "acr": f"cragentsta{SFX}", "acr_sku": "Basic (public endpoint, Entra-only, admin user off)",
    "budget": "Subscription budget $150 · alerts at 50 / 80 / 100 % (actual) and 100 % (forecast)",
}

# Quota on the trial (East US 2) and how the lab splits it between environments.
QUOTA = [
    ("gpt-5-mini", "GlobalStandard", "500K TPM", "dev 100K · prod 300K · 100K spare"),
    ("text-embedding-3-small", "DataZoneStandard", "1,000K TPM", "dev 100K · prod 300K"),
    ("gpt-5-nano", "any", "0", "not usable on this trial"),
    ("Data Zone chat models", "DataZoneStandard", "0", "why chat uses Global Standard (see ADR-009)"),
]

# ----------------------------------------------------------------------------------------------- identity
ENTRA_APPS = [
    ("app-aigw-dev", "Resource app of every dev gateway call: callers ask for api://app-aigw-dev/.default; v2 tokens carry its client ID as audience", "No secrets; owned by the platform pipeline"),
    ("app-aigw-prod", "Resource app of every prod gateway call (api://app-aigw-prod/.default)", "Same, prod"),
]
# Pipeline identities: user-assigned managed identities with federated credentials for Azure DevOps service connections.
# (identity pattern, used by, rights)
PIPELINE_IDS = [
    ("id-aiplz-platform-plan-<env>", "sc-aiplz-platform-<env>-plan",
     "Reader on the subscription · aiplz Terraform Plan Reader (custom: read + list-secret actions) on the 4 platform RGs · Storage Blob Data Reader on tfstate-platform · Graph Application.Read.All"),
    ("id-aiplz-platform-apply-<env>", "sc-aiplz-platform-<env>-apply",
     "Contributor + RBAC Administrator (conditioned to 10 roles) on the 4 platform RGs · Blob Data Contributor on tfstate-platform · Graph Application.ReadWrite.OwnedBy + Application.Read.All · prod only: Resource Policy Contributor + Cost Management Contributor on the subscription (governance)"),
    ("id-aiplz-gwcfg-plan-<env>", "sc-aiplz-gateway-config-<env>-plan",
     "Reader on the subscription · aiplz Terraform Plan Reader on rg-aiplz-gw-<env>-eus2 · Blob Data Reader on tfstate-gateway-config"),
    ("id-aiplz-gwcfg-apply-<env>", "sc-aiplz-gateway-config-<env>-apply",
     "Reader on the subscription · Blob Data Contributor on tfstate-gateway-config · API Management Service Contributor on the APIM (products, subscriptions, their keys), Network Contributor on the hub VNet, Private DNS Zone Contributor on the gateway zone and on privatelink.vaultcore.azure.net (granted by the platform stacks) and Network Contributor on each landing zone's VNet (granted by the template) · on each workload's RG (bootstrap): aiplz Gateway Key Writer (custom: Key Vault secrets read/write, Foundry project connections) and RBAC Administrator conditioned to Key Vault Secrets User (ADR-053)"),
    ("id-agent-sta-plan-<env>", "sc-agent-staff-assistant-<env>-plan",
     "Reader on rg-agent-sta-<env>-eus2, the shared registry RG and rg-aiplz-mon-<env>-eus2 · aiplz Terraform Plan Reader on rg-agent-sta-<env>-eus2 · Blob Data Reader on tfstate-agent-sta"),
    ("id-agent-sta-apply-<env>", "sc-agent-staff-assistant-<env>-apply",
     "Contributor on rg-agent-sta-<env>-eus2 (created by bootstrap) · RBAC Administrator there and on the registry, conditioned to AcrPull and Network Contributor (plus the Foundry standard setup's store roles, never a Cognitive Services role: ADR-050), and on rg-aiplz-mon-<env>-eus2 conditioned to Monitoring Metrics Publisher · AcrPush on the workload's registry · Reader on the shared registry RG and rg-aiplz-mon-<env>-eus2 · Blob Data Contributor on tfstate-agent-sta · aiplz Deleted Key Vault Reader (custom) on the subscription: recovers the landing zone's soft-deleted Key Vault on a rebuild (ADR-053)"),
    ("(all twelve)", "—", "Reader on rg-aiplz-net-<env>-eus2: every pipeline reads the lab-state tag (ADR-029)"),
]
RUNTIME_IDS = [
    (f"APIM system identity (apim-aiplz-<env>-…)", "Cognitive Services OpenAI User + Cognitive Services User on the Foundry account · Monitoring Metrics Publisher on App Insights · only where switched on: DeID Realtime Data User on the de-identification service, Azure Event Hubs Data Sender on the usage event hub", "calls models, content safety and PII detection (Azure AI Language); sends telemetry with Entra auth"),
    ("id-agent-sta-asst-<env>-eus2 (user-assigned, one per container agent)", "AcrPull on the registry · Monitoring Metrics Publisher on App Insights (both granted by the template) · its object ID is in its agent's onboarding file · Key Vault Secrets User on its own secret aiplz-gateway-key-<agent> only (granted by its onboarding state, ADR-053)", "pulls the agent's image, reads its gateway key, calls the gateway with its token and key, sends telemetry"),
    ("id-agent-sta-probe-<env>-eus2 (user-assigned, one per landing zone)", "none; never onboarded", "the test jobs' second identity: proves a non-onboarded caller gets 403 (T4)"),
    ("proj-agent-sta-fdry-<env> (system-assigned, one per Foundry agent, optional)", "its object ID in an onboarding file of kind foundry-project (Foundry entrance only), whose state also creates the project's gateway connection with its gateway key (ADR-053); in the standard setup Cosmos DB Operator, Storage Blob Data Contributor, Search Index Data Contributor and Search Service Contributor on the landing zone's stores, plus Cosmos DB's own Built-in Data Contributor (data plane); no Cognitive Services role", "the prompt agents' token for api://app-aigw-<env>, sent by Foundry from the managed agent inference plane (ADR-050)"),
    ("id-aiplz-usage-<env>-eus2 (user-assigned, only with usage_pipeline_enabled)", "Azure Event Hubs Data Receiver on the event hub aiplz-usage · Storage Blob Data Owner on its storage account · Monitoring Metrics Publisher on the usage DCR and on App Insights", "the usage ledger function: reads the usage events, keeps its state, writes AiplzUsage_CL (ADR-051)"),
]

# ----------------------------------------------------------------------------------------------- gateway
GATEWAY_APIS = [
    ("azure-openai", "/openai", "chat/completions, embeddings (Azure OpenAI API shape)",
     "private entrance: container agents in agent landing zones (onboarding kind app), each with its token and its own gateway key (header api-key, ADR-053); only the private endpoint or the environment's address block, else 403 private_access_only; backend: Foundry account via private endpoint"),
    ("azure-openai-foundry", "/foundry/openai", "the same two operations, template and fragments",
     "Foundry entrance (foundry_agents_enabled, dev and prod): Foundry projects' prompt agents (kind foundry-project) from Microsoft's managed agent inference plane; the project's identity and its gateway key, sent by its connection (ADR-050, ADR-053); the same backend"),
]
# Policy pipeline in order. (step, policy, what it does). The PII step and its restore carry names, not numbers, as in the
# code (aiplz-gateway-config/policies/api-azure-openai.xml.tftpl, ADR-048): the token limit (3) runs inside each app's
# fragment, so it comes just before the PII step; content safety (4) runs on the masked text.
POLICY = [
    ("Key", "APIM's own key check", "before any policy: a gateway key (APIM subscription key, header or query api-key) of a product linked to this API; none → 401 subscription_key_missing, a wrong one or another entrance's → 401 subscription_key_invalid (reshaped in on-error); the API policy records the key's subscription and product (ADR-053)"),
    ("0", "private sources only (/openai)", "the private API admits a call that came through the private endpoint or from the environment's address block (dev 10.60.0.0/20, prod 10.60.16.0/20); anything else → 403 private_access_only before the token is read; the Foundry entrance has no source rule (ADR-050)"),
    ("1", "validate-azure-ad-token", "Entra token from our tenant for app-aigw-<env> (aud = its client ID or api://app-aigw-<env>); else 401; then the caller's token and any api-key header are deleted"),
    ("2", "caller allow-list", "one fragment app-<app> per onboarded app of the entrance's kind, included in the API policy (ADR-037, ADR-038): token oid must match an onboarded identity, on its own entrance only (app → /openai, foundry-project → /foundry/openai), else 403 caller_not_onboarded; then the gateway key must be that app's own (else 403 subscription_mismatch, ADR-053); sets the app name and its data protection settings"),
    ("3", "llm-token-limit", "inside the app's fragment, counter key = app: over tokens per minute → 429 with Retry-After; monthly quota used up → 403; a model not in the app's list → 403"),
    ("PII", "aiplz-pii-anonymize", "chat completions and embeddings: Azure AI Language PII detection (on the Foundry account, APIM's identity) plus an MRN pattern; each value becomes [[LABEL_n]] inside the message text (an agent's tool results and the string values of its tool-call arguments included), the map stays in this request only; the masked prompt is traced (aiplz-content); fails closed (503); per app, the mode its data classification allows: anonymize, block, detect or off (ADR-048)"),
    ("4", "llm-content-safety", "Prompt Shields + harm categories via the Foundry account's Content Safety, for chat completions, on the masked text; blocked → 403"),
    ("5", "backend credentials (managed identity)", "the caller's gateway key is removed (header and query); the backend object carries APIM's own identity: APIM sends its token for Cognitive Services, never a key"),
    ("6", "backend", "forwards the masked request to the Foundry deployment over its private endpoint (circuit breaker on the backend)"),
    ("7", "llm-emit-token-metric", "prompt/completion/total tokens with dimensions app, model, env, entrance → App Insights (showback)"),
    ("Restore", "aiplz-pii-restore", "outbound, chat answers 200: the completion as the model wrote it (placeholders included) is traced first, then each [[LABEL_n]] in choices[].message.content and in the string values of tool-call arguments becomes the app's own value again, so tools run with real values"),
    ("8", "headers + errors", "strip backend headers; one error shape for every refusal (ADR-040); raw bodies are never logged (body_bytes = 0), only the masked text through the trace policy"),
]
# The landing zone's attachment file: once per landing zone, whatever the number of agents (ADR-052, ADR-037).
LANDING_ZONE_YAML = """\
# aiplz-gateway-config/onboarding/dev/landing-zones/sta.yaml
landing_zone: sta              # the workload code = the file name
env: dev
owner_group: grp-agent-sta-devs
data_boundary: non-phi         # phi | non-phi: its agents' data classifications must be on this side
network:                       # one peering pair, two DNS links (gateway, Key Vault) and the vault's record for all its agents
  vnet_id: /subscriptions/<sub>/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2
"""
# One agent's onboarding file: references its landing zone, has no network block.
ONBOARDING_YAML = """\
# aiplz-gateway-config/onboarding/dev/staff-assistant.yaml
app: staff-assistant
kind: app                      # app (a container agent, /openai) | foundry-project (a Foundry agent, /foundry/openai)
env: dev
owner_group: grp-agent-sta-devs  # = its landing zone's owner
data_origin: synthetic         # made-up data only in the lab, whatever the classification below
landing_zone: sta              # onboarding/dev/landing-zones/sta.yaml must exist
callers:                       # object IDs of the agent's own managed identities
  - name: id-agent-sta-asst-dev-eus2
    object_id: <object id, filled after the workload's first apply>
models: [gpt-5-mini, text-embedding-3-small]
limits:
  tokens_per_minute: 5000
  tokens_per_month: 500000
content_safety:
  prompt_shields: true
data_protection:                     # required (ADR-048)
  data_classification: confidential  # public | general | confidential | highly_confidential: decides the PII mode;
                                     # on the landing zone's side of the PHI boundary (here non-phi)
  pii_mode: anonymize                # optional: confidential's default (also allowed: block; detect in dev only)
  detector: language                 # optional: language (default) | deid where the platform runs de-identification
  extra_categories: []               # opt-in: Age, Date; with deid also Hospital, Organization, Profession
  log_content: true                  # masked prompt and completion in the traces; false = sizes and counts only
# key_generation: 2                # optional (ADR-053): raise it to roll the gateway key now (keys also roll every 60 days)
"""

# ----------------------------------------------------------------------------------------------- delivery
PIPELINES = [
    ("aiplz-platform-ci", "aiplz-platform", "PR (branch policy)", "fmt · validate · tflint · checkov · terraform test · script tests · pipeline checks · plan governance, and dev + prod while each is up"),
    ("aiplz-platform-cd", "aiplz-platform", "merge to main", "governance (prod approval only if its plan changes) → per env: gate → plan (read-only identity) → apply the saved plan; the gateway stack's apply job applies up to twice when the gateway is new (pass 2 closes it, or keeps public access on where foundry_agents_enabled, ADR-050); a down environment is skipped before any approval — lab-up applies the latest main; where usage_pipeline_enabled, the usage ledger function's code is deployed after the monitoring stack, only when its package changed (ADR-051)"),
    ("lab-up", "aiplz-platform", "manual · environment: dev or prod", "one pipeline, the platform project's two repos checked out, for the chosen environment: lab-state = up → platform (the gateway's two passes) → gateway-config (landing-zone attachments, agent onboarding, then APIs) → T2 + T9 from outside (stage lab_prove_<env>); that stage's success triggers each workload project's -up, which brings its agents up (ADR-047); option Platform only for the first build (no agent is triggered)"),
    ("lab-down", "aiplz-platform", "nightly 02:00 UTC (both environments) + manual (both | dev | prod, force)", "reverse order, per environment, plain jobs without approval (ADR-028): gate → gateway-config destroyed (APIs first, then each agent's onboarding state with its product and gateway key, then each landing zone's; the dead key's secret stays until the next lab-up overwrites it) → platform gateway stack destroyed (APIM Standard v2 and its private endpoint) → lab-state = down last; the agents' runtimes are already off (each workload's -down runs at 01:30 UTC); kept: VNets, DNS zones, managed identities (the allow-list keeps working), the Foundry account and its private endpoint, state; exits in a minute if the environment is already down"),
    ("aiplz-gateway-config-ci", "aiplz-gateway-config", "PR", "schema-check onboarding YAML · fmt · validate · terraform test (golden policy XML) · tflint · checkov · plan dev + prod"),
    ("aiplz-gateway-config-cd", "aiplz-gateway-config", "merge to main", "every landing-zone file (one state each: peering + DNS link) → every agent's onboarding file (one state each) → apis → destroy agent states whose file is gone → destroy landing-zone states whose file is gone: apply dev → approval → apply prod (a down environment is skipped before any approval)"),
    ("agent-staff-assistant-ci", "agent-staff-assistant", "PR", "per container agent ruff · unit tests · container build (no push) · the workload's layout check · fmt · validate · terraform test · tflint · checkov · plan dev + prod"),
    ("agent-staff-assistant-cd", "agent-staff-assistant", "merge to main", "per container agent build once → push → landing zone + agents in dev by digest → each agent's smoke test job → its tag env-dev → approval → prod with the same digests → smoke tests → env-prod (a down environment is skipped before any approval)"),
    ("agent-staff-assistant-up", "agent-staff-assistant", "lab-up's stage lab_prove_dev or lab_prove_prod (pipeline completion trigger, across projects) + manual (environment: auto | dev | prod)", "brings the workload's agents up in the environment lab-up proved: gate (lab-state must be up) → each agent's image digest behind env-<env> (prod falls back to env-dev) → landing zone + agents by those digests (prod waits for its approval) → each agent's smoke test in the landing zone's VNet; auto (the default) picks the environment from the lab-up stage that triggered it, dev when run by hand"),
    ("agent-staff-assistant-down", "agent-staff-assistant", "nightly 01:30 UTC (both environments, before lab-down) + manual (both | dev | prod, force)", "per environment, plain jobs without approval (ADR-028): gate → runtime off (runtime_enabled = false: every agent's app and job and the Container Apps environment removed); kept: the VNet, identities, Foundry projects and workspace, so the landing-zone and onboarding files stay valid; exits in a minute if the environment is already down"),
]
# The Azure DevOps project of each repository, pipeline and environment (ADR-047), derived from REPOS.
PROJECT_OF = {}
for _r in REPOS:
    for _n in [_r["name"], *_r["pipelines"], f"{_r['name']}-dev", f"{_r['name']}-prod"]:
        PROJECT_OF[_n] = _r["project"]
del _r, _n
ADO_ENVS = [
    ("aiplz-platform-dev", "none"), ("aiplz-platform-prod", "Platform engineers + Security"),
    ("aiplz-gateway-config-dev", "none"), ("aiplz-gateway-config-prod", "Gateway operators + Security"),
    ("agent-staff-assistant-dev", "none"), ("agent-staff-assistant-prod", "App team (grp-agent-sta-devs) + Platform engineers"),
]
MINUTES = [
    ("Normal plan/apply run", "5–10 min"),
    ("lab-up / lab-down, one environment", "10–15 min (each stage is its own job; limit 60 min per job)"),
    ("Nightly lab-down when both environments are already down", "≈ 1 min"),
    ("Budget", "1,800 min/month: ≈ 100 busy runs uses well under half"),
]

# ----------------------------------------------------------------------------------------------- cost
COST = [
    ("APIM Standard v2 (dev)", "≈ $0.96/hour", "Only while dev is up (lab-up dev)"),
    ("APIM Standard v2 (prod)", "≈ $0.96/hour", "Only while prod is up (lab-up prod)"),
    ("Private endpoints", "≈ $0.24/day each", "per env: Foundry and the landing zone's Key Vault (always) + APIM (only while the gateway is up)"),
    ("Key Vault Standard (one per landing zone)", "cents/month", "per 10,000 operations: the agents read their key at start and after a rotation (ADR-053)"),
    ("Foundry account + deployments", "$0 idle · pay per token", "gpt-5-mini: cents for lab volumes"),
    ("Container Apps (Consumption)", "≈ $0 idle", "scale to zero; monthly free grant covers lab use"),
    ("Container Registry Basic", "≈ $0.17/day", "shared by dev and prod"),
    ("Log Analytics + App Insights", "cents/day", "pay per GB; diagnostics without bodies"),
    ("Terraform state storage", "cents/month", ""),
    ("Azure DevOps", "$0", "free tier"),
    ("Usage pipeline (optional, off in the lab)", "≈ $30/month per environment while on",
     "Event Hubs Standard 1 TU ≈ $21.90 + its private endpoint ≈ $7.30; ingestion $2.76/GB after 5 GB free; the function within its free grant (ADR-051)"),
]
CREDIT_PLAN = [
    ("Dev gateway, 12 sessions × 5 hours", "≈ $58"),
    ("Prod gateway, 6 sessions × 6 hours", "≈ $35"),
    ("Always-on bits for 30 days (Foundry and Key Vault private endpoints, registry)", "≈ $34"),
    ("Tokens, logs, storage", "≈ $5"),
    ("Total of the $200 credit", "≈ $132"),
]

# ----------------------------------------------------------------------------------------------- tests (page 13)
# (id, name, how, expected, proves)
TESTS = [
    ("T1", "Private path works", "Start each container agent's test job inside the landing zone's VNet (az containerapp job start) — it reads the agent's gateway key from the landing zone's Key Vault and calls the gateway with the agent's token and key; the gateway calls the model",
     "Job succeeds: HTTP 200 with a completion and token counts", "app → gateway → model works privately"),
    ("T2", "No public path to the private API", "From the Microsoft-hosted agent (internet): scripts/t2_public_refused.py calls /openai and /foundry/openai without a token or key (where foundry_agents_enabled; else the gateway hostname); run by hand with --key-env and an agent's key, it proves /openai's source check too",
     "without a key: 401 subscription_key_missing on both entrances; with an agent's key: /openai 403 private_access_only, /foundry/openai 401 subscription_key_invalid (dev and prod)", "the internet gets nothing without a key, and the private API refuses the internet even with one"),
    ("T3", "No token, no entry", "Test job calls the gateway with the agent's gateway key but without an Entra token", "401 unauthorized", "a key alone is not enough: authentication is enforced"),
    ("T4", "Not onboarded, no entry", "The test job's second identity id-agent-sta-probe-<env>-eus2 (never onboarded) calls the gateway with the agent's key", "403 caller_not_onboarded", "authorisation is per onboarded app; a key lends nothing to another identity"),
    ("T5", "Token limit", "Test job sends requests above the app's tokens-per-minute", "429 Too Many Requests with Retry-After", "per-app limits work"),
    ("T6", "Content safety", "Test job sends a prompt-injection sample", "403 with the content-safety reason", "harmful prompts are blocked before the model"),
    ("T7", "Showback", "scripts/t7_showback.py queries App Insights customMetrics for the app after T1", "Token totals per app, model and env within ≈ 5 min", "usage is measurable per app"),
    ("T8", "Apps can't skip the gateway", "From the landing zone's VNet, resolve and call the Foundry endpoint directly", "No private DNS record; public access disabled → 403", "the gateway is the only way to the models"),
    ("T9", "Public access matches the switch", "scripts/t9_gateway_public_access.py (az apim show) for dev and prod after the second apply, against foundry_agents_enabled in gateway.tfvars", "publicNetworkAccess = Enabled with the Foundry entrance (dev and prod), Disabled without it", "the two-pass apply finished as the switch says"),
    ("T10", "Guardrails", "scripts/t10_policy_denies.py tries to create an AI Services account with public network access and a model deployment in the agent landing zone's resource group (and deletes either if it was created)", "Both denied by Azure Policy", "policy keeps Foundry private and models only behind the gateway"),
    ("T11", "Personal data masked and restored", "Test job sends a synthetic prompt with a name, a record number and a phone number (\"Repeat exactly: Jordan Avery, MRN 4471923, phone 555-0142\") with its own traceparent; then scripts/t11_pii_logs.py reads that operation's gateway traces in App Insights",
     "200 with the three values restored and no placeholder left; the traces hold [[PERSON_n]], [[MRN_n]] and [[PHONE_n]] and none of the values",
     "personal data is masked before the model and in the logs, and restored for the app"),
    ("T12", "Foundry prompt agent through the gateway", "With your az login (Foundry User on the project): scripts/t12_foundry_agent.py creates a prompt agent in the Foundry agent's project proj-agent-sta-fdry-<env> with model aiplz-gateway/gpt-5-mini, asks it to repeat T11's synthetic values, deletes it, then reads the gateway's traces of that call",
     "the real values in the answer; its gateway traces (entrance foundry) hold placeholders only",
     "Foundry prompt agents pass the same gateway pipeline (ADR-050)"),
    ("T13", "Usage event recorded", "Only with the usage pipeline on: after the smoke job, scripts/t13_usage_events.py reads AiplzUsage_CL for the operation ID of T1's chat call (its own traceparent)",
     "one row for T1's chat call: staff-assistant, gpt-5-mini, its tokens; no text",
     "every call leaves one durable, text-free usage record (ADR-051)"),
    ("T14", "No key, no entry", "Test job calls the gateway with the agent's token but without its gateway key", "401 subscription_key_missing",
     "a token alone is not enough: the gateway key is enforced on top of identity (ADR-053)"),
]
# T11's synthetic values (agent-staff-assistant agents/staff-assistant/smoke/checks.py T11_PROMPT) and what the model and the logs see.
PII_EXAMPLE = {
    "prompt": "Repeat exactly: Jordan Avery, MRN 4471923, phone 555-0142",
    "masked": "Repeat exactly: [[PERSON_1]], MRN [[MRN_1]], phone [[PHONE_1]]",
    "answer_masked": "[[PERSON_1]], MRN [[MRN_1]], phone [[PHONE_1]]",
    "answer": "Jordan Avery, MRN 4471923, phone 555-0142",
    "map": [("PERSON_1", "Jordan Avery", "Person (Azure AI Language)"), ("MRN_1", "4471923", "the MRN pattern"),
            ("PHONE_1", "555-0142", "PhoneNumber (Azure AI Language)")],
}
# The PII step's settings (aiplz-gateway-config stacks/apis/locals.tf, ADR-048).
PII = {
    "default_categories": ["Person", "PhoneNumber", "Email", "Address", "USSocialSecurityNumber", "USMedicareBeneficiaryId", "IPAddress"],
    "opt_in": ["Age", "Date"],
    "labels": [("Person", "PERSON"), ("PhoneNumber", "PHONE"), ("Email", "EMAIL"), ("Address", "ADDRESS"),
               ("USSocialSecurityNumber", "SSN"), ("USMedicareBeneficiaryId", "MBI"), ("IPAddress", "IP"), ("the MRN pattern", "MRN"),
               ("Age", "AGE"), ("Date", "DATE")],
    "mrn_pattern": r"\bMRN[:#\s-]*(\d{6,10})\b",
    "confidence": "0.80",
    "documents": "5 documents of 5,000 characters per call (about 25,000 characters)",
    "log_max": "30,000 characters",
    "api": "language/:analyze-text?api-version=2026-05-01 (kind PiiEntityRecognition, domain none, loggingOptOut true)",
    "system_note": "Text in [[double brackets]] stands for private data removed by the gateway. Keep every placeholder exactly as written and never guess its value.",
    "modes": [("anonymize", "mask before the model, restore the answer; \"stream\": true is refused (400 streaming_not_supported)"),
              ("block", "any entity refuses the request: 403 pii_blocked"),
              ("detect", "count and trace masked, forward the original text unchanged (the completion is traced as sizes only)"),
              ("off", "no detection; the traces hold sizes only")],
    # The data classification decides the mode (onboarding/schema.json, modules/app-onboarding local.pii_modes):
    # (data_classification values, meant for, default pii_mode, also allowed). Names: Microsoft Purview's default labels.
    "classes": [("public, general", "data that must never hold PHI (demos, analytics, public content)", "block", "anonymize"),
                ("confidential", "business data where PHI may arrive by accident (admin and HR assistants, such as the staff assistant)",
                 "anonymize", "block"),
                ("highly_confidential", "apps that need real patient data (clinical assistants)", "off", "anonymize, block")],
    "detect_rule": "detect forwards the original text: allowed in dev for any classification, in prod for highly_confidential only",
    "trace_metadata": "direction, app, entrance, model, deployment, operation, data_classification, pii_mode, detector, entity_counts, content",
    # The two detectors (ADR-048): (key, service, call, finds, identity, cost, in the lab).
    "detectors": [("language", "Azure AI Language PII on the Foundry account", "analyze-text, 5 documents of 5,000 characters",
                   "common personal data: person, phone, e-mail, address, SSN, MBI, IP (Age, Date opt-in)",
                   "Cognitive Services User on the account", "Language text records", "always on (the default)"),
                  ("deid", "Azure Health Data Services de-identification", "real-time Tag, one text of up to 48,000 characters",
                   "27 PHI categories incl. the 18 HIPAA identifiers: patients, doctors, record and health plan numbers, IDs, "
                   "devices, URLs, locations (Age, Date, Hospital, Organization, Profession opt-in)",
                   "DeID Realtime Data User (a preview role)", "per MB processed, 50 MB a month free",
                   "off (deid_enabled = false); built when switched on")],
    "deid_limits": "en-US generally available, other locales in preview; 100 requests or 1 MB per 5 seconds; 48,000 characters per call",
    "metric_dimensions": "app, env, label, mode, classification (five: the most emit-metric allows)",
}
# Every refusal the gateway can give (ADR-040, ADR-048; aiplz-gateway-config/policies). (status, code, message, raised by, test)
ERRORS = [
    ("401", "subscription_key_missing", "A gateway key (header api-key) is required, with an Entra token of the same app.",
     "Key · APIM's own key check, before any policy (aiplz-errors)", "T14"),
    ("401", "subscription_key_invalid", "The gateway key is not valid for this API. If it was just rotated, read it again.",
     "Key · APIM's own key check: a wrong, rotated or other entrance's key", ""),
    ("403", "private_access_only", "This API accepts calls from the platform's private network only.", "0 · /openai from a source outside the platform's network (ADR-050)", "T2"),
    ("401", "unauthorized", "A valid Entra token for this gateway is required.", "1 · validate-azure-ad-token (aiplz-errors)", "T3"),
    ("403", "caller_not_onboarded", "This identity is not allowed to call the gateway.", "2 · API policy, after the caller registry", "T4"),
    ("403", "subscription_mismatch", "This gateway key belongs to another app.", "2 · the app's fragment app-<app>, after its caller match (ADR-053)", ""),
    ("403", "model_not_allowed", "This app may not call this model deployment.", "3 · the app's fragment app-<app>", ""),
    ("429", "token_limit", "Token limit for this app reached. Retry after <seconds> seconds.", "3 · llm-token-limit, with Retry-After", "T5"),
    ("403", "token_quota", "The monthly token quota for this app is used up.", "3 · llm-token-limit, monthly quota", ""),
    ("400", "streaming_not_supported", "Streaming is not available for this app: its answers pass through personal data restoration.",
     "PII step · \"stream\": true in anonymize mode", ""),
    ("403", "pii_blocked", "The request contains personal data, which this app may not send.", "PII step · block mode, any entity found", ""),
    ("413", "pii_check_too_large", "The message text is too long for the personal data check (about 25000 characters); it was not forwarded.",
     "PII step · more text than one Language call carries", ""),
    ("503", "pii_check_unavailable", "The gateway could not check the request for personal data; it was not forwarded.",
     "PII step · Language unreachable, in error or partial; any other failure in the step (aiplz-errors): fail closed", ""),
    ("403", "content_blocked", "The request was blocked by content safety.", "4 · llm-content-safety", "T6"),
    ("503", "content_safety_unavailable", "Content safety could not check the request; it was not forwarded.", "4 · llm-content-safety failed", ""),
    ("5xx", "gateway_error", "The gateway could not complete the request.", "anything else (aiplz-errors), no detail", ""),
]

# ----------------------------------------------------------------------------------------------- lab compromises
# (topic, lab, production)
COMPROMISES = [
    ("Build agents", "Microsoft-hosted; deploy through the public Azure Resource Manager API", "Managed DevOps Pool inside the VNet; private endpoints everywhere"),
    ("Terraform state", "Storage account with a public endpoint, Entra-only (shared keys off)", "Private endpoint, reached from in-VNet agents"),
    ("Container images", "ACR Basic, public endpoint, Entra-only", "ACR Premium with private endpoint, in-VNet build"),
    ("Telemetry", "App Insights over public ingestion (AzureMonitor service tag)", "Azure Monitor Private Link Scope (AMPLS)"),
    ("Egress control", "NSG deny-Internet + private subnets; no firewall", "Azure Firewall (or NVA) in an enterprise hub, FQDN rules"),
    ("Tokens, image pulls", "Microsoft public endpoints via service tags", "Same, through the firewall with FQDN allow-lists"),
    ("Gateway tier", "APIM Standard v2, 1 unit, no zone redundancy, switched off when not in use", "Standard v2 with 2+ units across zones, or Premium (classic or v2) with VNet injection for full network control"),
    ("Subscriptions", "One trial subscription; resource groups stand in for landing zones", "One subscription per landing zone, management groups, vending"),
    ("Model data processing", "Global Standard for chat (trial quota)", "Data Zone (US) or regional Standard"),
    ("Caller authorisation", "Allow-list of app identities in the gateway", "Entra app roles assigned through access packages / PIM"),
    ("Secrets", "One per container agent: its gateway key, in its landing zone's private Key Vault, written by gateway-config over the management plane; the identities themselves stay keyless (ADR-053)",
     "The same, written by in-VNet build agents over the private data plane; alerts on near-expiry secrets; Key Vault also for certificates and third-party keys"),
    ("Content traces", "Masked prompts and completions in the shared platform workspace; Security, platform engineers and the pipeline identities with Reader can query them",
     "A dedicated table or workspace with table-level RBAC (Security only); pipeline identities with custom roles that cannot query data; ingestion through AMPLS"),
    ("PII detector", "Azure AI Language for every app; the Health Data Services de-identification service is in the code but off (deid_enabled = false)",
     "De-identification (the 18 HIPAA identifiers) for clinical, highly_confidential apps; Language for the rest"),
    ("Public Foundry entrance", "/foundry/openai is public and guarded by Entra ID, the project's own gateway key (ADR-053), the caller registry and the onboarding kind only: no WAF or DDoS layer (Application Gateway WAF v2 or Front Door Premium cost about $300 a month or more)",
     "Application Gateway WAF v2 or Front Door Premium in front of the Foundry entrance; APIM IP restrictions for the managed agent inference plane if Microsoft publishes its ranges (ADR-050)"),
    ("Foundry agent state", "foundry_setup basic: Foundry Agent Service keeps conversations, files and vector stores in Microsoft-managed storage for 60 days",
     "foundry_setup standard for confidential and highly_confidential apps: Cosmos DB, Storage and AI Search in the landing zone, with private networking"),
    ("Usage ledger", "Optional and off by default; when on, the ledger function and its DCE use public Azure Monitor and Entra endpoints (no AMPLS, no NAT gateway), its storage a service endpoint, its deployment site public with Entra sign-in",
     "AMPLS with the DCE, a firewall or NAT gateway for snet-func, private endpoints for the function's storage and site, deployment from an in-VNet agent; or AI Citadel's Logic App and Cosmos DB with Fabric downstream (ADR-051)"),
    ("PHI apps on Global deployments", "A highly_confidential app may list gpt-5-mini, a Global Standard deployment: CI and the onboarding stack warn, they do not refuse (no Data Zone chat quota on the trial)",
     "highly_confidential apps call Data Zone or regional deployments only, so patient data is processed in its geography; the warning becomes a refusal"),
]

# ----------------------------------------------------------------------------------------------- decisions (page 15)
# (n, title, status, decision in one line)
ADRS = [
    (1, "Scope: AI platform landing zone + one agent landing zone", "Accepted",
     "Build only the AI hub (gateway, models, network) and one attached agent landing zone; the enterprise platform landing zone is assumed."),
    (2, "Three repositories by persona", "Accepted",
     "aiplz-platform (AI platform engineer), aiplz-gateway-config (gateway operator), agent-staff-assistant (workload team)."),
    (3, "One subscription: the free trial", "Accepted",
     "Everything in sub-platform; resource groups, VNets, state files and scoped identities stand in for landing-zone subscriptions."),
    (4, "Two environments: dev and prod", "Accepted",
     "Same code, different values; both run APIM Standard v2 and both are on demand (ADR-005, ADR-025)."),
    (5, "Gateway tier: APIM Standard v2 in both environments", "Accepted",
     "Dev runs exactly what prod runs (not APIM Developer in internal VNet mode); ≈ $0.96/hour each while up."),
    (6, "Private gateway: inbound private endpoint + outbound VNet integration", "Accepted",
     "Both environments; the gateway stack is applied twice: Azure creates it open, the second apply closes it (made concrete by ADR-035); "
     "with foundry_agents_enabled public access stays on for the Foundry entrance (ADR-050)."),
    (7, "Agent runtime: our own code on Container Apps", "Accepted",
     "Our own container on Container Apps calls the gateway privately; Foundry prompt agents, which call it from Microsoft's managed agent inference plane, use the separate Foundry entrance (ADR-050)."),
    (8, "Keyless calls: Entra token + caller allow-list", "Accepted",
     "Apps send their managed identity token; the gateway checks audience and the caller's object ID. Amended by ADR-053: each caller also sends its own gateway key, bound to its token; the identities stay keyless towards Azure."),
    (9, "Models: gpt-5-mini (Global Standard) + text-embedding-3-small (Data Zone Standard)", "Accepted",
     "Fits the trial's quota; gpt-5-nano and Data Zone chat models have 0 quota."),
    (10, "Microsoft-hosted Azure DevOps agents", "Accepted",
     "Pipelines deploy through the public management plane; the workload stays private."),
    (11, "Terraform state: one storage account, Entra-only", "Accepted",
     "Public endpoint (hosted agents), shared keys off, one container per repo plus tfstate-bootstrap, keys <env>/<stack>.tfstate."),
    (12, "Images: ACR Basic, build once, promote the digest", "Accepted",
     "Shared registry; prod runs the exact image dev tested."),
    (13, "Lab compromises are explicit", "Accepted",
     "Public state, public registry, hosted agents, no AMPLS, no firewall, a public Foundry entrance (identity and key) without a WAF — "
     "each listed with its production alternative."),
    (14, "Private DNS per environment", "Accepted",
     "privatelink.azure-api.net for the gateway (hub + every landing zone VNet) in each environment; Foundry zones linked to hub VNets only, "
     "as are the optional de-identification and Event Hubs zones."),
    (15, "Hub and spoke per environment, peering through onboarding", "Accepted",
     "Each env has an AI hub VNet; each landing zone's VNet peers to it once, when its landing-zone file merges (ADR-052); landing zones never see each other."),
    (16, "Trunk-based promotion", "Accepted",
     "One main branch; merge applies dev, prod waits for approval; no develop branch."),
    (17, "Showback with llm-emit-token-metric", "Accepted",
     "Token metrics per app, model, env and entrance in App Insights; workbook for FinOps; the per-call ledger through Event Hub is optional (ADR-051)."),
    (18, "Content safety through the Foundry account", "Accepted",
     "llm-content-safety uses the Content Safety API of the same AIServices account, with managed identity."),
    (19, "Address plan 10.60.0.0/16", "Accepted",
     "dev 10.60.0.0/20, prod 10.60.16.0/20; hub /22 and one /22 per landing zone (one per agent workload); no overlap with the Zava 10.100 plan."),
    (20, "Naming convention", "Accepted",
     "<type>-<workload>-<env>-<region>[-<suffix>] (CAF abbreviations); suffix only for globally unique names, derived from the subscription ID (ADR-032)."),
    (21, "Cost guardrails", "Accepted",
     "Subscription budget $150 with alerts, starting in the month Azure creates it (Azure refuses a past month, so no fixed date in code); nightly lab-down of both environments; gateways run only while you study."),
    (22, "Pipeline identities: plan and apply per repo per environment", "Accepted",
     "User-assigned managed identities with workload identity federation; plan identities are read-only."),
    (23, "Privacy is proven by tests", "Accepted",
     "An in-VNet Container Apps job, started through ARM by the pipeline, runs the in-VNet tests; scripts run the rest of the catalogue (T1–T14)."),
    (24, "Docs first, as HTML", "Accepted",
     "The design is written down first, as this generated, self-contained HTML guide that works offline; the code follows it and links back to it."),
    (25, "Both environments on demand: what goes down, and in which order", "Accepted",
     "lab-up <env>: platform → gateway-config → T2 + T9, then the agent's own -up (smoke test); lab-down (nightly, both): the agent's -down turns the app off at 01:30 UTC, then gateway-config → platform gateway off at 02:00; VNets, DNS zones, identities, the Foundry account and state stay."),
    (26, "Constrained role delegation for the agent pipeline", "Accepted",
     "The agent's apply identity may assign only AcrPull and Network Contributor (RBAC Administrator with a condition; the Foundry standard setup adds its store roles, never a Cognitive Services role, ADR-050), and on the monitoring resource group "
     "only Monitoring Metrics Publisher (ADR-049); bootstrap creates each app's resource groups."),
    (27, "Token audience and limit responses", "Accepted",
     "The gateway accepts tokens whose audience is app-aigw-<env>'s client ID (v2) or App ID URI (v1); over the per-minute limit → 429, monthly quota used up → 403."),
    (28, "Teardown runs without approval", "Accepted",
     "lab-down uses plain jobs, not deployment jobs: switching off never waits for an approval; prod connections work only from main (branch control) and only in the pipelines authorised for them."),
    (29, "Environment state is a tag", "Accepted",
     "lab-state (up | down) on rg-aiplz-net-<env>-eus2 says whether an environment is up; CD gates read it and skip a down environment before any approval is asked."),
    (30, "Pipeline identity rights", "Accepted",
     "The exact rights of the 12 identities: plan identities read (plus a custom plan-reader role for list-secret actions), apply identities write in their own resource groups, delegation only through conditioned RBAC Administrator."),
    (31, "Each agent landing zone keeps its own Log Analytics workspace", "Accepted",
     "Container Apps logs go to log-agent-<code>-<env>-eus2 in the app's resource group; app telemetry goes to the platform's App Insights through the template's telemetry contract (ADR-049)."),
    (32, "Deterministic suffix from the subscription ID", "Accepted",
     "The naming module derives the 5-character suffix from the subscription ID (AI Citadel's pattern), so every stack computes the same names without reading another stack's state."),
    (33, "Saved-plan promotion", "Accepted",
     "The read-only identity plans and saves the plan; a deployment job applies exactly that plan; no changes means no apply and no approval."),
    (34, "Platform stacks", "Accepted",
     "governance (shared), network, monitoring, identity, ai-services, gateway — each its own state; identity keeps the gateway's Entra app alive through lab-down."),
    (35, "Two-pass apply, the AI Citadel way", "Accepted",
     "A data lookup checks whether the gateway exists: new → created open (Azure refuses closed); exists → closed, or kept open where foundry_agents_enabled (ADR-050). The apply job re-plans and applies again while changes remain; T9 checks the switch."),
    (36, "Governance guardrails", "Accepted",
     "Azure Policy at the subscription: deny public AI Services accounts (T10) and AI Services keys, allow only East US 2, audit APIM private link; models only through the gateway: no model deployment and no AI account but a Foundry resource outside rg-aiplz-ai-<env>, no Azure Machine Learning workspace (new Foundry only, T10); no built-in policy can deny a public APIM gateway, so T9 checks its public access against foundry_agents_enabled and /openai's source rule (T2) keeps the private API private."),
    (37, "Keyless onboarding, one Terraform state per app", "Accepted",
     "Each agent's onboarding file has its own state holding the policy fragment app-<app> (allow-list on its kind's entrance, token limits, data protection); each landing zone's attachment file has its own state with the peerings and DNS link (ADR-052). Amended by ADR-053: the agent's state also creates its product and gateway key, rotates the key and delivers it (its landing zone's Key Vault, or its Foundry project's connection), never into state."),
    (38, "The caller registry lives in the API policy", "Accepted",
     "The API policy includes one app-<app> fragment per onboarded app, because APIM cannot include a fragment inside a fragment; the fragment also binds the app to its own gateway key (403 subscription_mismatch, ADR-053)."),
    (39, "Publish only chat completions and embeddings", "Accepted",
     "Both APIs, /openai and (where foundry_agents_enabled) /foundry/openai, import one vendored subset of the Azure OpenAI 2024-10-21 contract: two operations, the smallest surface that serves the app and the prompt agents."),
    (40, "One error shape, no message bodies in gateway logs", "Accepted",
     "Every refusal answers {\"error\": {\"code\", \"message\"}} (subscription_key_missing, subscription_key_invalid, private_access_only, unauthorized, caller_not_onboarded, subscription_mismatch, model_not_allowed, token_limit, content_blocked, the PII step's codes); raw bodies are never logged, only the masked prompt and completion through the trace policy; GatewayLlmLogs stays off."),
    (41, "Policy XML is generated, golden-file tested and updated by hash", "Accepted",
     "Terraform renders the policy XML from templates, offline tests compare it with committed golden files, and a hash change triggers the update (APIM reformats stored XML)."),
    (42, "Agent Framework chat client with a token for the gateway", "Accepted",
     "The app passes a callable token provider for api://app-aigw-<env>/.default (checked in the library's source; a credential object would ask for the wrong audience). Amended by ADR-053: it builds that client itself and hands it to Agent Framework (async_client=), so one transport adds the gateway key it reads from Key Vault at run time."),
    (43, "Refuse clinical and patient questions in code", "Accepted",
     "A guard refuses clinical and patient questions before any model call; the agent's instructions repeat the rule."),
    (44, "One image for the app and the smoke-test job", "Accepted",
     "The job runs the app's image with the command python -m smoke, so the test always matches the code it tests."),
    (45, "Scale to zero; probes don't depend on the gateway", "Accepted",
     "The app scales to zero; its probes use /healthz only, because a new landing zone is deployed before its onboarding file can merge."),
    (46, "Retrieval in code, no vector store", "Accepted",
     "The 12 snippets are embedded at start-up and ranked by cosine similarity in code; the top ones go into the prompt."),
    (47, "One Azure DevOps project per agent workload (workload vending)", "Accepted",
     "The bootstrap gives each agent workload its own project agent-<code> (repository, 4 pipelines, connections, environments, "
     "variable groups) from one agent_workloads entry; the platform project knows no agent: lab-up's lab_prove_<env> stage "
     "triggers each workload's -up."),
    (48, "PII/PHI anonymisation at the gateway", "Accepted",
     "Azure AI Language PII detection plus an MRN pattern replaces personal values with [[LABEL_n]] before content safety and the model; "
     "the masked prompt and completion are traced, the answer is restored for the app; each app's data classification decides its mode "
     "(public and general block, confidential anonymize, highly_confidential off; protected unless declared otherwise); the detector is "
     "Language, or, where the platform switches it on, the Health Data Services de-identification service; it fails closed."),
    (49, "Tracing by default, masked content in the central workspace", "Accepted",
     "The agent landing zone template grants every container agent's identity Monitoring Metrics Publisher and outputs telemetry_env, so every container agent "
     "is traced to the platform App Insights without message text in its spans (a Foundry project's prompt agents are recorded by the "
     "gateway's masked traces, ADR-050); the only message text in the central workspace is the "
     "gateway's masked copy, for Security and platform engineers, 30 days."),
    (50, "Foundry prompt agents through a public, identity-only gateway entrance", "Accepted",
     "foundry_agents_enabled (dev and prod) keeps the gateway's public access next to its private endpoint; /foundry/openai admits "
     "onboarded Foundry projects (kind foundry-project) by identity, and since ADR-053 by the project's gateway key too, sent by the "
     "connection its onboarding state creates; /openai refuses every source outside the platform's "
     "network (403 private_access_only); the same pipeline, tool calls masked and restored; the template's optional Foundry agents "
     "(new Microsoft Foundry: one Foundry resource per landing zone, a project per Foundry agent, Agent Service v2 prompt agents; "
     "basic or standard setup); production adds "
     "a WAF, the standard setup for confidential data and Foundry tracing only into a protected table."),
    (51, "Per-request usage events through Event Hub (optional)", "Accepted",
     "Where usage_pipeline_enabled (off in the lab), the gateway sends one usage event per authenticated call, counts and metadata only, "
     "through a private Event Hub to a Flex Consumption function that writes AiplzUsage_CL in the central workspace (365 days): a "
     "per-call ledger for chargeback next to the token metrics."),
    (52, "One landing zone per agent workload; several agents per landing zone", "Accepted",
     "A landing zone belongs to a workload (one owner, one data and compliance scope, one lifecycle), not to an agent (CAF: one "
     "workload landing zone per workload; Foundry: one resource per workload, a project per use case): one agent_workloads entry, "
     "one repository with agents/<name>/ folders and an agents map, one VNet, peering and Container Apps environment; each agent "
     "keeps its own gateway identity and onboarding file; never mixed: departments, PHI and non-PHI (data_boundary), internet-facing "
     "and internal agents."),
    (53, "Products and subscription keys on top of Entra identity", "Accepted",
     "Every call needs two credentials of the same onboarded caller: its Entra token and its own gateway key (an APIM subscription key of "
     "its product aiplz-<app>, header api-key; the app's fragment binds the two, 403 subscription_mismatch). Onboarding creates the key, "
     "regenerates it every 60 days (or on key_generation) and delivers it without Terraform state: to the secret aiplz-gateway-key-<app> "
     "in the landing zone's private Key Vault over the management plane, or to the Foundry project's connection; agents read it at run "
     "time and re-read it after a rotation (AI Citadel's access contracts, with identity kept as the real test)."),
    (54, "Shared pipeline templates on a protected release branch", "Accepted",
     "The other repositories take aiplz-platform's templates and scripts from the protected branch release/v1, not a tag: a prod "
     "connection's branch check verifies every repository a run uses, and a tag can never be protected. Every policy of main "
     "also covers release/* in aiplz-platform; the gateway-config and agent prod connections accept main and release/*, the "
     "platform's stays main-only. The Terraform modules keep the tag v1.0.0."),
]
# ----------------------------------------------------------------------------------------------- glossary (page 16)
GLOSSARY = [
    ("AI gateway", "A proxy in front of AI models that authenticates callers, applies limits and safety, and records usage. Here: Azure API Management."),
    ("AI platform landing zone", "The part of the estate the AI platform team owns: the gateway, the models, the hub network and the templates workload teams use."),
    ("Agent landing zone", "One agent workload's isolated slice (here a resource group + VNet) built from the platform's template and attached to the gateway once; it hosts all of the workload's agents (ADR-052)."),
    ("Agent workload", "What a landing zone belongs to: one owner, one data and compliance scope and one lifecycle, holding one or more agents; here the staff assistant workload, code sta (ADR-052)."),
    ("Agent", "One gateway caller of a workload: a container agent (our code in a Container App, with its own user-assigned identity) or a Foundry agent (a Foundry project of prompt agents, with the project's identity); each has its own onboarding file."),
    ("Landing-zone attachment", "The file onboarding/<env>/landing-zones/<workload>.yaml in aiplz-gateway-config and its own Terraform state: the landing zone's peerings with the hub and its link to the gateway's DNS zone, once per landing zone, with its owner and PHI boundary (ADR-052)."),
    ("PHI boundary", "A landing zone's data_boundary, phi or non-phi: highly_confidential agents only in phi landing zones, every other classification only in non-phi ones, so patient data and other data never share a network (ADR-052)."),
    ("APIM Developer tier", "Classic API Management tier for non-production: 1 unit, no SLA, supports internal VNet mode. Not used in this lab (ADR-005)."),
    ("APIM Standard v2", "v2 API Management tier: SLA, scale units, inbound private endpoint and outbound VNet integration."),
    ("Internal VNet mode", "Classic APIM (Developer, Premium) injected into a subnet with only a private IP: inbound and outbound stay inside the VNet. Not used in this lab."),
    ("VNet integration", "v2 APIM's outbound connection into a delegated subnet, so it can reach private backends."),
    ("Private endpoint", "A private IP in your subnet that maps to one PaaS resource, so traffic to it stays on Microsoft's network."),
    ("Private DNS zone", "DNS records visible only to the VNets linked to it; makes service names resolve to private IPs. It answers for every name that ends in its name, and a name it holds no record for comes back \"not found\"."),
    ("CNAME", "A DNS redirect: \"this name is really that other name, look that one up instead\". A private endpoint relies on it: Azure's public DNS redirects the service's name to its privatelink name."),
    ("VNet peering", "Direct, non-transitive link between two VNets over the Microsoft backbone."),
    ("Hub and spoke", "A central (hub) VNet with shared services; workloads live in spokes peered to it."),
    ("NSG", "Network security group: allow/deny rules on a subnet by address, service tag, port."),
    ("Service tag", "A named set of Microsoft IP ranges (e.g. AzureMonitor) usable in NSG rules."),
    ("Managed identity", "An Entra identity Azure manages for a resource; gets tokens without secrets."),
    ("Workload identity federation", "Azure DevOps exchanges its own signed token for an Entra token: service connections with no secrets."),
    ("Service connection", "Azure DevOps' link to Azure, here backed by a managed identity through federation."),
    ("Audience", "The 'aud' claim: which API a token is for — for app-aigw-<env>, its client ID (v2 tokens) or App ID URI (v1)."),
    ("Object ID (oid)", "The unique ID of the identity in a token; the gateway's allow-list uses it."),
    ("Tokens per minute (TPM)", "Model throughput quota, and the unit of the gateway's token limit."),
    ("Global Standard", "Deployment type that may process requests in any Azure region; data at rest stays in the geography."),
    ("Data Zone Standard", "Deployment type that processes requests within a data zone (here the US)."),
    ("Foundry account", "Microsoft Foundry (AIServices) resource holding model deployments and Content Safety."),
    ("Foundry resource", "A Microsoft Foundry resource (Microsoft.CognitiveServices/accounts, kind AIServices, project management on): "
                         "the new Foundry's top-level resource; projects are its children. No Azure Machine Learning hub or workspace "
                         "is involved, and Azure Policy denies those here (ADR-036, ADR-050)."),
    ("Foundry project", "A child of a Foundry resource (accounts/projects) that groups agents, connections and access, with its own "
                        "managed identity. A landing zone's optional project is onboarded at the gateway with that identity."),
    ("Prompt agent", "A Foundry Agent Service v2 agent defined by instructions, a model and tools, run by the service (no container "
                     "to build). Only prompt agents can use connected models, so they are the Foundry agents that call our gateway."),
    ("Connected model", "A model a Foundry project reaches through a connection to a gateway instead of a deployment of its own; "
                        "agents name it <connection>/<deployment>, here aiplz-gateway/gpt-5-mini."),
    ("Project connection", "A Foundry project's stored link to another service. Here category ApiManagement: the gateway's "
                           "/foundry/openai URL, the project identity's token for api://app-aigw-<env> (ProjectManagedIdentity), "
                           "the deployment in the path and a static model list."),
    ("Managed agent inference plane", "The Microsoft-run part of Foundry Agent Service that makes an agent's model calls to a "
                                      "connected model. It calls from Microsoft's network, not from any VNet of ours, so the gateway "
                                      "must be reachable from the internet for it: the Foundry entrance (ADR-050)."),
    ("Foundry entrance", "The gateway's second API, /foundry/openai: the same policies as /openai, for onboarding files of kind "
                         "foundry-project, guarded by identity (token, caller registry, kind) and the project's own gateway key instead of by the network "
                         "(ADR-050, ADR-053)."),
    ("Capability settings", "The Foundry project property that names where Agent Service keeps agent state in the standard setup: "
                            "documentStore (Cosmos DB), blobStore (Storage), vectorStore (AI Search). It replaces capability hosts."),
    ("Basic / standard setup", "Foundry Agent Service's two ways to keep agent state: basic in Microsoft-managed storage (60 days), "
                               "standard in your own Cosmos DB, Storage and AI Search, so data stays in your tenant."),
    ("Prompt Shields", "Content Safety feature that detects prompt-injection and jailbreak attempts."),
    ("APIM product", "A bundle of APIs in API Management that callers subscribe to. Here one per onboarded agent, aiplz-<app>, holding only the API of its kind (ADR-053)."),
    ("Subscription key", "API Management's key of one subscription to a product, sent in the api-key header. On its own it says which product a call is for, not who calls."),
    ("Gateway key", "An agent's own subscription key (subscription aiplz-<app>): kept in its landing zone's Key Vault as aiplz-gateway-key-<app>, read at run time, regenerated every 60 days (ADR-053)."),
    ("Key binding", "The gateway's check that the key and the token of one call belong to the same onboarded caller; otherwise 403 subscription_mismatch (ADR-053)."),
    ("Key Vault", "Azure's store for secrets, keys and certificates. Here one per agent landing zone, private and RBAC-only, holding its agents' gateway keys."),
    ("Container Apps internal environment", "Container Apps whose ingress has only a private IP in your VNet."),
    ("Container Apps job", "A container that runs to completion on demand or on a schedule; used here as the in-VNet test runner."),
    ("Terraform state", "Terraform's record of what it created; one file per stack and environment, kept in Blob storage."),
    ("Plan / apply", "Terraform's preview of changes, then the change itself; separated by an approval for prod."),
    ("Two-pass apply", "Creating APIM v2 with public access on, then setting it in a second apply: closed, or kept on for the "
                       "Foundry entrance where foundry_agents_enabled (dev and prod here)."),
    ("Trunk-based development", "One main branch; short-lived feature branches merge into it; environments are promoted from it."),
    ("Branch policy", "Azure Repos rule on main: required reviewers, build validation (the CI pipeline), linked work items."),
    ("Environment approval", "Azure DevOps check that pauses a stage until named approvers agree."),
    ("Parallel job", "How many Azure DevOps jobs can run at once; the free tier gives one Microsoft-hosted job."),
    ("Showback", "Reporting usage and cost per team without charging them."),
    ("Soft delete / purge", "Deleted APIM and Foundry resources linger for days; purge frees the name for a rebuild."),
    ("Lab compromise", "A deliberate shortcut for cost or simplicity, recorded with its production alternative."),
    ("ADR", "Architecture decision record: context, decision, consequences."),
    ("Policy fragment", "A reusable piece of APIM policy XML, included by name; here one per onboarded app plus a few shared ones."),
    ("Application security group", "A named group of network interfaces (here private endpoints) that NSG rules can target instead of IP addresses."),
    ("ABAC condition", "A condition on a role assignment that narrows it, e.g. RBAC Administrator may assign only AcrPull and Network Contributor."),
    ("Saved plan", "A Terraform plan written to a file and applied later exactly as reviewed; a stale plan is refused."),
    ("Variable group", "Azure DevOps library of pipeline variables; here non-secret IDs written by bootstrap (vg-aiplz-common, vg-aiplz-<env>)."),
    ("Smoke test", "A short test of the deployed system's main paths; here each container agent's Container Apps job, which for the staff assistant runs T1, T3–T6, T8 and T11 inside the landing zone's VNet."),
    ("Mocked test", "terraform test with mock providers: checks names, counts and conditions offline, with no Azure call."),
    ("Golden file", "A committed copy of an expected output (here rendered policy XML) that a test compares against."),
    ("Workload vending", "Giving each agent workload its own ready-made space from one request: here the bootstrap creates an Azure DevOps "
                         "project, repository, pipelines, connections and environments plus the workload's Azure resource groups, "
                         "registry and identities from one entry in agent_workloads (ADR-047, ADR-052)."),
    ("Project build identity", "The identity a pipeline job runs as when its job scope is limited to its project: "
                               "\"<project> Build Service (<organisation>)\". Here agent-sta's is a Reader of ai-platform, so its "
                               "jobs can read the shared templates and module sources and see lab-up."),
    ("Pipeline completion trigger", "A pipeline resource that starts a pipeline when another pipeline (or one of its stages) "
                                    "finishes; it works across projects of one organisation. Here lab-up's lab_prove_<env> stage "
                                    "starts agent-staff-assistant-up."),
    ("PII", "Personally identifiable information: anything that identifies a person, such as a name, phone number, e-mail, address "
            "or social security number. Here the gateway masks it before the model sees the text (ADR-048)."),
    ("PHI", "Protected health information (HIPAA): health data tied to a person, such as a medical record number next to a name. "
            "The lab uses synthetic data only, but masks it as if it were real."),
    ("MRN", "Medical record number: a hospital's identifier for a patient. Azure AI Language has no category for it, so the gateway "
            "finds the number after \"MRN\" with its own pattern and masks it as [[MRN_n]]."),
    ("Anonymisation", "Replacing personal values with stand-ins before the text goes further. The gateway swaps each value for a "
                      "placeholder for the length of one request and swaps it back in the answer, so strictly it is "
                      "pseudonymisation: the link exists, but only inside that request."),
    ("Placeholder", "The stand-in for one masked value, written [[LABEL_n]]: [[PERSON_1]] for the first name found, [[MRN_1]] for "
                    "the first record number. Numbering restarts with every request; the map from placeholder to value is never "
                    "logged or stored."),
    ("Restore", "Putting the original values back in place of the placeholders in the model's answer, on the gateway's way out, "
                "so the app sees real values and no log ever does."),
    ("Content trace", "A trace the gateway writes with the trace policy (source aiplz-content): the masked prompt or the masked "
                      "completion, with the app, model, operation, data classification and entity counts, in the central workspace."),
    ("De-identification service", "Azure Health Data Services' service for clinical text (Microsoft.HealthDataAIServices/deidServices): "
                                 "it finds protected health information, including the 18 HIPAA identifiers, and can tag, redact or "
                                 "replace it. Here an optional second PII detector of the gateway (detector: deid): off in the lab, "
                                 "private when on (ADR-048)."),
    ("Data classification", "How sensitive the data an app handles is, named after Microsoft Purview's default sensitivity labels: "
                            "public, general, confidential, highly_confidential. Every onboarding file declares it, and it decides "
                            "the gateway's personal data mode: public and general block, confidential anonymize, highly_confidential "
                            "off unless the app chooses another allowed mode (ADR-048). Controls follow the data, not the app's wish."),
    ("Trace context", "The W3C traceparent header that carries one operation ID from service to service, so App Insights shows "
                      "the app's request, its gateway call and the gateway's traces as one end-to-end transaction."),
    ("Event Hub", "Azure Event Hubs: a managed stream that takes in events and keeps them for a few days until a reader takes "
                  "them. Here the optional usage pipeline's buffer between the gateway and the usage ledger (ADR-051)."),
    ("Usage event", "One JSON record per gateway call: app, model, tokens, outcome, error code, timings, personal data counts per "
                    "label. Counts and metadata only, never message text (ADR-051)."),
    ("Usage ledger", "The table AiplzUsage_CL: one row per call, kept 365 days, for charging departments call by call; the token "
                     "metrics stay the showback (ADR-051)."),
    ("Telemetry contract", "What the agent landing zone template gives every agent: the role to send telemetry to the platform "
                           "App Insights and telemetry_env, the variables every container sets, so each agent is traced by "
                           "default (ADR-049)."),
]

# ----------------------------------------------------------------------------------------------- references (page 16)
# Reference repositories the design draws on (commit, commit date, where it was read, what it is used for).
REF_REPOS = [
    ("Azure/Enterprise-Scale", "dc86ee6", "2026-11-26", "workspace", "ALZ reference; policy ideas only"),
    ("Azure/terraform-ai-gateway-landing-zone (AI Citadel)", "dabecf2 · v1.0.3", "2026-11-17", "workspace",
     "APIM module: Developer internal, Standard v2 + private endpoint (two-pass), per-hostname DNS zones"),
    ("Azure/agent-landing-zone", "9ff118f4 · v7.5.24", "2026-11-28", "workspace", "Container Apps app pattern, network isolation toggles"),
    ("Azure-Samples/AI-Gateway", "98c2425", "2026-11-05", "read, not kept in the workspace", "policy labs: token limit, token metrics, content safety, managed identity"),
    ("microsoft-foundry/foundry-samples", "9ed5e7c", "2026-11-27", "read, not kept in the workspace", "private agent + APIM sample; BYO gateway calls come from the managed plane"),
    ("Azure/terraform-azurerm-avm-ptn-aiml-landing-zone", "dd8603f · v0.5.3", "2026-11-27", "read, not kept in the workspace", "AVM AI landing zone pattern"),
]
DOCS = [
    ("APIM with a virtual network", "https://learn.microsoft.com/en-us/azure/api-management/virtual-network-concepts"),
    ("APIM inbound private endpoint", "https://learn.microsoft.com/en-us/azure/api-management/private-endpoint"),
    ("APIM v2 tiers", "https://learn.microsoft.com/en-us/azure/api-management/v2-service-tiers-overview"),
    ("APIM tier feature comparison", "https://learn.microsoft.com/en-us/azure/api-management/api-management-features"),
    ("llm-token-limit policy", "https://learn.microsoft.com/en-us/azure/api-management/llm-token-limit-policy"),
    ("llm-emit-token-metric policy", "https://learn.microsoft.com/en-us/azure/api-management/llm-emit-token-metric-policy"),
    ("llm-content-safety policy", "https://learn.microsoft.com/en-us/azure/api-management/llm-content-safety-policy"),
    ("trace policy (the masked content traces, ADR-048)", "https://learn.microsoft.com/en-us/azure/api-management/trace-policy"),
    ("Azure AI Language: PII detection (ADR-048)", "https://learn.microsoft.com/en-us/azure/ai-services/language-service/personally-identifiable-information/overview"),
    ("Health Data Services de-identification: real-time Deidentify Text API (ADR-048)", "https://learn.microsoft.com/en-us/rest/api/health-dataplane/deidentify-text/deidentify-text"),
    ("De-identification service: private endpoints (ADR-048)", "https://learn.microsoft.com/en-us/azure/healthcare-apis/deidentification/configure-private-endpoints"),
    ("Cloud Adoption Framework: govern AI data by its sensitivity (ADR-048)", "https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/ai/platform/governance"),
    ("emit-metric policy: at most five custom dimensions", "https://learn.microsoft.com/en-us/azure/api-management/emit-metric-policy"),
    ("Foundry: bring your own gateway", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/ai-gateway"),
    ("Foundry Agent Service: basic and standard setup (ADR-050)", "https://learn.microsoft.com/en-us/azure/foundry/agents/environment-setup"),
    ("Foundry Agent Service: use your own resources (ADR-050)", "https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/use-your-own-resources"),
    ("Foundry Agent Service: capability hosts, kept for reference; capability settings replace them (ADR-050)", "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/capability-hosts"),
    ("Built-in policy definitions for Foundry Tools (ADR-036)", "https://learn.microsoft.com/en-us/azure/ai-services/policy-reference"),
    ("APIM policy expressions: allowed types and context.Request (ADR-050)", "https://learn.microsoft.com/en-us/azure/api-management/api-management-policy-expressions"),
    ("log-to-eventhub policy (the usage event, ADR-051)", "https://learn.microsoft.com/en-us/azure/api-management/log-to-eventhub-policy"),
    ("APIM: log events to Event Hubs with a managed identity (ADR-051)", "https://learn.microsoft.com/en-us/azure/api-management/api-management-howto-log-event-hubs"),
    ("Azure Monitor: Event Hubs ingestion, preview, needs a commitment tier (why ADR-051 uses a function)", "https://learn.microsoft.com/en-us/azure/azure-monitor/logs/ingest-logs-event-hub"),
    ("Logs Ingestion API (ADR-051)", "https://learn.microsoft.com/en-us/azure/azure-monitor/logs/logs-ingestion-api-overview"),
    ("Azure Functions Flex Consumption plan (ADR-051)", "https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-plan"),
    ("Event Hubs tiers: Basic has no private endpoint (ADR-051)", "https://learn.microsoft.com/en-us/azure/event-hubs/compare-tiers"),
    ("Default outbound access (private subnets)", "https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/default-outbound-access"),
    ("Microsoft-hosted agents", "https://learn.microsoft.com/en-us/azure/devops/pipelines/agents/hosted?view=azure-devops"),
    ("Parallel jobs", "https://learn.microsoft.com/en-us/azure/devops/pipelines/licensing/concurrent-jobs?view=azure-devops"),
    ("Container Apps jobs as CI agents", "https://learn.microsoft.com/en-us/azure/container-apps/tutorial-ci-cd-runners-jobs"),
    ("Job access tokens: one project reading another (ADR-047)", "https://learn.microsoft.com/en-us/azure/devops/pipelines/process/access-tokens?view=azure-devops"),
    ("Pipeline completion triggers (ADR-047)", "https://learn.microsoft.com/en-us/azure/devops/pipelines/process/pipeline-triggers?view=azure-devops"),
    ("Cloud Adoption Framework: landing zones, one workload landing zone per workload (ADR-052)", "https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/ready/landing-zone/"),
    ("CAF AI agents: architecture and governance, agents in workload landing zones (ADR-052)", "https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/ai-agents/architecture-governance"),
    ("CAF subscription vending product lines: shared application portfolio (ADR-052)", "https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/ready/landing-zone/design-area/subscription-vending-product-lines"),
    ("Foundry planning: one project per use case (ADR-052)", "https://learn.microsoft.com/en-us/azure/foundry/concepts/planning"),
]

# ----------------------------------------------------------------------------------------------- the code
# What `make all` runs in each repository at release v1.0.0 (offline: no Azure, Entra or Azure DevOps call; the
# terraform test runs include the 11 tfvars plans of aiplz-platform). (repo, terraform test runs, pytest tests, notes)
CODE_CHECKS = [
    ("aiplz-platform", 166, 230, "18 configurations validate · tflint clean · checkov 0 failed · 28 pipeline files, 97 template references, 0 errors · pytest includes the usage ledger function's 42"),
    ("aiplz-gateway-config", 163, 184, "golden policy XML for both entrances, with and without the usage event · onboarding and landing-zone schema checks · tflint clean · checkov 0 failed"),
    ("agent-staff-assistant", 28, 198, "the workload layout test (folders, agents map, pipeline lists) · ruff clean · tflint clean · checkov 0 failed"),
]
# Tool and provider versions the code pins.
VERSIONS = [
    ("Terraform", "1.14.5 (.terraform-version; required >= 1.11, < 2.0)"),
    ("hashicorp/azurerm", "~> 5.15 (major v5)"), ("azure/azapi", "~> 2.14"), ("hashicorp/azuread", "~> 3.10"), ("hashicorp/time", "~> 0.14"),
    ("microsoft/azuredevops", "~> 1.16"), ("tflint azurerm ruleset", "0.33.0"),
    ("Python (app)", "3.12 · agent-framework-core 1.26.0 · agent-framework-openai 1.18.2 · Azure OpenAI API 2024-10-21"),
]
