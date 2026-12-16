"""Every value the diagrams show, in one place. Update here, then run build.py.

Sources (as of 2026-11-16): zava-platform/platform/names, platform/connectivity/main.tf (hub layout),
bootstrap/variables.tf (DevOps spoke), zava-ai-platform/gateway/stacks/network/locals.tf and
modules/naming, agent-landing-zone/main.network.tf and main.naming.tf, vending definitions, ADRs.
Spoke /22s are allocated by AVNM IPAM in creation order: the addresses below are illustrative (first-fit).
"""

TENANT = {"name": "Zava", "domain": "contoso.com", "id": "11111111-1111-4111-8111-111111111111",
          "licence": "Entra ID Free (Security Defaults)", "account": "john.doe@contoso.com"}
REGION = {"primary": "East US 2 (eastus2 · eus2)", "secondary": "Central US (centralus · cus) — designed, not deployed"}
SFX = "{sfx}"  # 4 hex characters: sha256(seed | workload | env | region)[:4] — only for globally unique names

# ----------------------------------------------------------------------------------- subscriptions
SUBS = {
    "sub-platform": {"id": "22222222-2222-4222-8222-222222222222", "mg": "zava-platform", "offer": "Free Trial ($200 credit) → upgrade to PAYG",
                     "budget": "$420/mo", "holds": "hub, logging, state, pipeline identities, DevOps spoke + pool"},
    "sub-aigw-dev": {"mg": "zava-ai-platform", "budget": "$100/mo", "holds": "AI gateway dev"},
    "sub-aigw-prod": {"mg": "zava-ai-platform", "budget": "$200/mo", "holds": "AI gateway prod (on demand)"},
    "sub-ska-dev": {"mg": "zava-corp-phi", "budget": "$75/mo", "holds": "staff knowledge assistant dev"},
    "sub-ska-prod": {"mg": "zava-corp-phi", "budget": "$75/mo", "holds": "staff knowledge assistant prod"},
    "sub-portal": {"mg": "zava-online", "budget": "$50/mo", "holds": "agent portal dev + prod (shared subscription)"},
    "sub-canary": {"mg": "zava-corp-phi-canary", "budget": "—", "holds": "canary landing zone (mirrors ska)"},
}

# ----------------------------------------------------------------------------------- address plan
SUPERNET = "10.100.0.0/14"
REGIONS = {"eastus2": "10.100.0.0/16", "centralus": "10.101.0.0/16"}
POOLS = {  # AVNM IPAM pools (vnm-hub-eus2-001)
    "ipam-eus2": ("10.100.0.0/16", "root pool, East US 2"),
    "ipam-platform-eus2": ("10.100.0.0/20", "hub + DevOps spoke"),
    "ipam-nonprod-eus2": ("10.100.64.0/18", "dev + canary spokes, /22 each"),
    "ipam-prod-eus2": ("10.100.128.0/18", "prod spokes, /22 each"),
}

HUB = {
    "vnet": "vnet-hub-eus2-001", "rg": "rg-hub-eus2-001", "cidr": "10.100.0.0/22",
    "subnets": [  # name, cidr, note, off
        ("AzureFirewallSubnet", "10.100.0.0/26", "afw-hub-eus2-001 · private IP 10.100.0.4", False),
        ("AzureFirewallManagementSubnet", "10.100.0.64/26", "required by Firewall Basic", False),
        ("AzureBastionSubnet", "10.100.0.128/26", "bas-hub-eus2-001 · Basic · toggle (off)", True),
        ("GatewaySubnet", "10.100.0.192/27", "reserved — no VPN/ER gateway", True),
        ("snet-hub-dns-in", "10.100.0.224/28", "resolver inbound endpoint 10.100.0.228", False),
        ("snet-hub-dns-out", "10.100.0.240/28", "reserved — no outbound endpoint", True),
        ("snet-hub-jumpbox", "10.100.1.0/28", "vm-jump-hub-eus2-001 · B2s · toggle (off)", True),
        ("snet-hub-pep", "10.100.1.32/27", "pep-ampls-hub-eus2-001", False),
    ],
    "free": "10.100.1.64 – 10.100.3.255 unallocated",
}
DEVOPS = {
    "vnet": "vnet-devops-eus2-001", "rg": "rg-devops-eus2-001", "cidr": "10.100.4.0/22",
    "subnets": [
        ("snet-devops-eus2-001-agents", "10.100.4.0/24", "delegated Microsoft.DevOpsInfrastructure/pools", False),
        ("snet-devops-eus2-001-pe", "10.100.5.0/26", "state account private endpoints (phase 2)", False),
    ],
}

# Spokes (illustrative first-fit order from the pools)
SPOKES = {
    "aigw-dev": {"cidr": "10.100.64.0/22", "pool": "nonprod", "sub": "sub-aigw-dev"},
    "ska-dev": {"cidr": "10.100.68.0/22", "pool": "nonprod", "sub": "sub-ska-dev"},
    "portal-dev": {"cidr": "10.100.72.0/22", "pool": "nonprod", "sub": "sub-portal"},
    "canary": {"cidr": "10.100.76.0/22", "pool": "nonprod", "sub": "sub-canary"},
    "aigw-prod": {"cidr": "10.100.128.0/22", "pool": "prod", "sub": "sub-aigw-prod"},
    "ska-prod": {"cidr": "10.100.132.0/22", "pool": "prod", "sub": "sub-ska-prod"},
    "portal-prod": {"cidr": "10.100.136.0/22", "pool": "prod", "sub": "sub-portal"},
}


def gw_subnets(env, base3):
    """Gateway /22: cidrsubnet(/22, 2, n) etc. base3 = '10.100.64' style first three octets of the /22."""
    a, b, c = base3.split(".")
    c = int(c)
    s = f"snet-aigw-{env}-eus2-001"
    return [
        (f"{s}-agent", f"{a}.{b}.{c}.0/24", "not created (no Agent Service in the gateway)", True),
        (f"{s}-ase", f"{a}.{b}.{c + 1}.0/24", "reserved — ASE v3 (production profile)", True),
        (f"{s}-apim", f"{a}.{b}.{c + 2}.0/24", ("APIM Developer · internal VNet · rt-…-apim" if env == "dev" else "APIM StandardV2 · VNet integration"), False),
        (f"{s}-pe", f"{a}.{b}.{c + 3}.0/26", "private endpoints (Foundry, KV, Cosmos, EH, storage…)", False),
        (f"{s}-logic", f"{a}.{b}.{c + 3}.64/26", "Logic App Standard · delegated Microsoft.Web/serverFarms", False),
        (f"{s}-cicd", f"{a}.{b}.{c + 3}.192/27", "not created (shared pool in DevOps spoke)", True),
    ]


def alz_subnets(wl, env, base3):
    """Agent landing zone /22: agent /24, Container Apps /24, PE /25, ACR Tasks /27."""
    a, b, c = base3.split(".")
    c = int(c)
    s = f"snet-{wl}-{env}-eus2-001"
    return [
        (f"{s}-agent", f"{a}.{b}.{c}.0/24", "Agent Service network injection · delegated Microsoft.App/environments", False),
        (f"{s}-aca", f"{a}.{b}.{c + 1}.0/24", "Container Apps (optional: hosted agents, DTS workers)", True),
        (f"{s}-pe", f"{a}.{b}.{c + 2}.0/25", "private endpoints (8 by default)", False),
        (f"{s}-acr", f"{a}.{b}.{c + 2}.128/27", "ACR Tasks agent pool (0 instances)", False),
    ]


def portal_subnets(env, base3):
    a, b, c = base3.split(".")
    c = int(c)
    s = f"snet-portal-{env}-eus2-001"
    return [
        (f"{s}-aca", f"{a}.{b}.{c}.0/24", "Container Apps env (FastAPI backend)", False),
        (f"{s}-pe", f"{a}.{b}.{c + 1}.0/26", "Cosmos DB private endpoint", False),
    ]


# ----------------------------------------------------------------------------------- costs (list, USD)
COST = {
    "firewall_basic": ("Azure Firewall Basic", "$0.395/h ≈ $288/mo + $0.065/GB"),
    "dns_resolver": ("DNS Private Resolver inbound endpoint", "$180/mo"),
    "dns_zone": ("Private DNS zone", "$0.50/zone/mo"),
    "avnm_ipam": ("AVNM IPAM", "$0.00027 per managed IP per hour"),
    "apim_dev": ("APIM Developer", "≈ $50/mo"),
    "apim_v2": ("APIM StandardV2 (1 unit)", "≈ $700/mo"),
    "logic_ws1": ("Logic App Standard WS1", "≈ $150/mo"),
    "pe": ("Private endpoint", "≈ $7.30/mo + $0.01/GB"),
    "eh_std": ("Event Hubs Standard 1 TU", "≈ $22/mo"),
    "search_basic": ("AI Search Basic", "≈ $74/mo"),
    "acr_premium": ("ACR Premium", "≈ $50/mo"),
}
TOTALS = [
    ("Hub (sub-platform)", 575, 19, "Firewall Basic $288 + resolver $180 + zones + logs (1 GB/day cap)"),
    ("Gateway dev", 300, 10, "APIM Developer, Logic App WS1, 9 PEs, Event Hub, Cosmos serverless"),
    ("Gateway prod (on demand)", 960, 32, "APIM StandardV2 $700 + the same services"),
    ("Agent LZ ska dev", 190, 6.5, "AI Search Basic, ACR Premium, 8 PEs, App Config Developer"),
    ("Agent LZ ska prod", 190, 6.5, "same as dev"),
    ("Foundations kept after teardown", 52, 1.75, "zones, AMPLS PE, logs, state, AVNM IPAM, budgets"),
]
