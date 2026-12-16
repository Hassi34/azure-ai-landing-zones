"""Step 1.3 against the code:   python3 -I -B checks/providers.py <ai-gateway-lab folder>
Every Azure resource type the three repositories create (azurerm resources, azapi types) belongs to a resource provider,
and a subscription refuses a type whose provider is not registered (409 MissingSubscriptionRegistration, half-way through
a pipeline run: the first agent landing zone stopped on Microsoft.KeyVault). This check maps each type to its provider and
fails when step 1.3 (pages_e.py: the PROVIDERS list or one of its optional blocks) does not register it, or when a type is
not in the map yet: then add it to TYPE_PREFIXES and, if its provider is new, to step 1.3.
Exit code 1 when anything fails."""
import os
import re
import sys

LAB = sys.argv[1]
REPOS = ["aiplz-platform", "aiplz-gateway-config", "agent-staff-assistant"]
# Providers every subscription has registered from the start: nothing to do in step 1.3.
ALWAYS = {"Microsoft.Authorization", "Microsoft.Resources"}
# azurerm resource type (without azurerm_) -> resource provider; the longest matching prefix wins.
TYPE_PREFIXES = {
    "api_management": "Microsoft.ApiManagement",
    "application_insights": "Microsoft.Insights",
    "application_security_group": "Microsoft.Network",
    "cognitive_": "Microsoft.CognitiveServices",
    "consumption_": "Microsoft.Consumption",
    "container_app": "Microsoft.App",
    "container_registry": "Microsoft.ContainerRegistry",
    "cosmosdb_": "Microsoft.DocumentDB",
    "eventhub": "Microsoft.EventHub",
    "federated_identity_credential": "Microsoft.ManagedIdentity",
    "function_app": "Microsoft.Web",
    "key_vault": "Microsoft.KeyVault",
    "log_analytics_": "Microsoft.OperationalInsights",
    "monitor_": "Microsoft.Insights",
    "network_security_": "Microsoft.Network",
    "policy_definition": "Microsoft.Authorization",
    "private_dns_": "Microsoft.Network",
    "private_endpoint": "Microsoft.Network",
    "resource_group": "Microsoft.Resources",
    "role_assignment": "Microsoft.Authorization",
    "role_definition": "Microsoft.Authorization",
    "search_service": "Microsoft.Search",
    "service_plan": "Microsoft.Web",
    "storage_": "Microsoft.Storage",
    "subnet": "Microsoft.Network",
    "subscription_policy_assignment": "Microsoft.Authorization",
    "user_assigned_identity": "Microsoft.ManagedIdentity",
    "virtual_network": "Microsoft.Network",
}

used, unknown = {}, set()
for repo in REPOS:
    for root, dirs, files in os.walk(os.path.join(LAB, repo)):
        dirs[:] = [d for d in dirs if d not in (".terraform", ".git", "tests")]
        for f in files:
            if not f.endswith(".tf"):
                continue
            path = os.path.join(root, f)
            text = open(path, encoding="utf-8").read()
            for t in re.findall(r'^resource "azurerm_([a-z0-9_]+)"', text, re.M):
                match = max((p for p in TYPE_PREFIXES if t.startswith(p)), key=len, default=None)
                if match is None:
                    unknown.add(f"azurerm_{t} ({os.path.relpath(path, LAB)})")
                else:
                    used.setdefault(TYPE_PREFIXES[match], set()).add(f"azurerm_{t}")
            for ns, t in re.findall(r'"(Microsoft\.[A-Za-z]+)/([A-Za-z/]+)@', text):
                used.setdefault(ns, set()).add(f"{ns}/{t}")

src = open(os.path.join(LAB, "lab-guide", "src", "pages_e.py"), encoding="utf-8").read()
step = src[src.index("def s13():"):src.index("def s14():")]
start = src.index("PROVIDERS = [")
listed = set(re.findall(r'\("(Microsoft\.[A-Za-z]+)"', src[start:src.index("\n]\n", start)]))
covered = {ns.lower() for ns in listed | set(re.findall(r"Microsoft\.[A-Za-z]+", step))}

bad = [f"{ns} is not registered by step 1.3, but the code creates {', '.join(sorted(types)[:3])}"
       for ns, types in sorted(used.items()) if ns not in ALWAYS and ns.lower() not in covered]
bad += [f"not in TYPE_PREFIXES yet (which resource provider?): {u}" for u in sorted(unknown)]
for b in bad:
    print(b)
print(f"{len(used)} resource providers used by the code, {len(listed)} required in step 1.3, {len(bad)} problems")
sys.exit(1 if bad else 0)
