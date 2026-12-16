"""Pages 04 (Network & DNS) and 05 (AI gateway) of the AI gateway lab guide.

Style: the Zava diagrams (zava-lz/project-context/diagrams/src/diagrams_b.py d03/d04 for networks,
guide_network.py for DNS walk-throughs with numbered callouts).
Values come from data.py; anything that is not there yet is marked `# not in data.py yet:`.
"""
import html
import ipaddress

from data import (ADO_ENVS, ASGS, COMPROMISES, DNS, ERRORS, GATEWAY_APIS, NET, NSG, ONBOARDING_YAML, PII, PII_EXAMPLE,
                  POLICY, RES, RELEASE, RUNTIME_IDS, SUB, SUPERNET, TESTS)
from kit import adr, call, cmd, figure, kv, labprod, pg, steps_ol, table, talk, term, test_link
from lib import D, page, span, usable

E = html.escape

# ------------------------------------------------------------------------------------------------ local values
# not in data.py yet: Azure's platform DNS address (a fixed virtual IP every VNet can reach).
AZURE_DNS = "168.63.129.16"
# not in data.py yet: what each denied path returns (from TESTS, written as a short code for the diagram).
DENY = {"T2": "401", "T14": "401", "T3": "401", "T4": "403", "T5": "429", "T6": "403"}
# not in data.py yet: names from aiplz-platform modules/naming (DNS links and peerings, <env> = dev | prod).
HUB_LINK = "link-vnet-aiplz-hub-<env>"
APP_LINK = "link-agent-sta"                # link-agent-<landing_zone> (aiplz-gateway-config modules/landing-zone-attachment)
PEERINGS = ("peer-agent-sta-to-hub", "peer-hub-to-agent-sta")
KV_ZONE = "privatelink.vaultcore.azure.net"   # the landing zones' Key Vaults (ADR-053), a hub zone like the others
# not in data.py yet: default outbound access per subnet (modules/network-hub, modules/agent-landing-zone/network.tf).
OUTBOUND = {
    "snet-apim-out": "on — lab compromise (ADR-013): Microsoft requires outbound 443 to AzureKeyVault and the lab has no "
                     "NAT gateway or firewall; the NSG denies the rest of the Internet (whether it can be off is not yet confirmed on a deployment)",
    "snet-aca": "on — lab compromise (ADR-013): Container Apps needs Microsoft service tags and the lab has no NAT gateway "
                "or firewall; the NSG denies the rest of the Internet (whether it can be off is not yet confirmed on a deployment)",
    "snet-pe": "off — private endpoints need no egress; private endpoint network policies on, so the NSG applies",
}
# not in data.py yet: the policy rows as short lines for the diagram (the full text of data.POLICY is in each row's
# hover details and in the table under the diagram).
POLICY_SHORT = {
    "Key": "before any policy: a gateway key (header or query api-key) of a product linked to this API, else 401",
    "0": "/openai only: private endpoint or the environment's block, else 403 private_access_only",
    "1": "Entra token for app-aigw-<env> (client ID or api:// URI), else 401; token and api-key header removed",
    "2": "oid onboarded for this entrance (app-<app>), else 403; then the key must be that app's own, else 403",
    "3": "in app-<app>: model in the app's list (else 403); tokens/min → 429; monthly quota → 403",
    "PII": "Language PII + MRN: values → [[LABEL_n]], tool calls too; masked prompt traced; fails closed",
    "4": "chat completions, masked text: Prompt Shields + harm categories; blocked → 403",
    "5": "the gateway key removed (header and query); backend foundry-openai sends APIM's own token, never a key",
    "6": "forwards to the Foundry private endpoint; circuit breaker trips on 429 and 500–503",
    "7": "prompt, completion and total tokens by app, model, env, entrance → App Insights",
    "Restore": "completion traced as written, then [[LABEL_n]] → real values (content, tool calls)",
    "8": "strip backend headers; one error shape for every refusal (ADR-040); no raw bodies logged",
}
# not in data.py yet: what only a deployment can confirm about the policies (marked `verify` in aiplz-gateway-config).
POLICY_VERIFY = [
    ("policies/fragments/aiplz-content-safety.xml.tftpl", "llm-content-safety inside a <code>&lt;choose&gt;</code> in a fragment "
     "refuses a prompt injection (Prompt Shields) before the model"),
    ("policies/fragments/aiplz-errors.xml (ADR-040)", "the content-safety refusal reaches on-error as 403 <code>content_blocked</code>; "
     "if it answers directly, T6 still sees the right status, only the body differs"),
    ("stacks/apis (ADR-038)", "whether APIM rejects nested fragment includes; the caller registry in the API policy works either way"),
    ("modules/apim-api", "customMetrics shows Total Tokens with the app, model and env dimensions (T7)"),
    ("policies/fragments/aiplz-pii-anonymize.xml.tftpl (ADR-048)", "Azure AI Language's analyze-text answers APIM's identity over the "
     "private endpoint (T11), the api-version accepts the category names (Age and Date included), and the trace policy's output "
     "reaches App Insights traces on Standard v2"),
    ("policies/api-azure-openai.xml.tftpl (ADR-050)", "calls through the private endpoint show a <code>PrivateEndpointConnection</code> "
     "or the app's private address in <code>context.Request.IpAddress</code>, so <code>/openai</code>'s step 0 admits them (T1, T2)"),
    ("stacks/apis (ADR-050)", "Foundry's agent calls reach <code>/foundry/openai</code> with a token for <code>api://app-aigw-&lt;env&gt;</code> "
     "and do not stream (T12)"),
    ("policies/fragments/aiplz-errors.xml (ADR-053)", "APIM's own key refusals (401, source <code>authorization</code>, reasons "
     "<code>SubscriptionKeyNotFound</code> and <code>SubscriptionKeyInvalid</code>) reach on-error, so their body is the uniform one (T14, T2)"),
    ("modules/app-onboarding (ADR-053)", "the management-plane PUT of the secret works on a Key Vault with public access off, from a "
     "Microsoft-hosted agent; a role assignment on one secret lets the agent read that secret and no other; the Foundry "
     "connection's <code>api-key</code> header reaches the gateway from the managed agent inference plane (T12)"),
]
# not in data.py yet: how APIM behaves with these policies (aiplz-gateway-config/README.md, "How APIM behaves here").
POLICY_KNOWN = [
    "APIM accepts <code>llm-token-limit</code> inside a <code>&lt;choose&gt;</code> in a fragment, and the multi-line "
    "<code>@{ }</code> conditions as rawxml; a token-limit refusal reaches on-error with 429 and the retry interval.",
    "APIM stores an operation's URL template with its query string "
    "(<code>/deployments/{deployment-id}/chat/completions?api-version={api-version}</code>), so the content-safety fragment "
    "matches the chat operation by prefix, not by equality.",
    "The backend's managed identity credentials replace the caller's <code>Authorization</code> header (the token fragment "
    "also deletes it).",
    "APIM refuses member calls on <code>System.Object</code> (a variable's value) when a policy is saved, so the fragments use "
    "<code>Convert.ToString(…)</code>, never <code>.ToString()</code>; policy XML is not strict XML, so the tests compare "
    "rendered text with golden files instead of parsing it.",
    "APIM checks the subscription key before any policy runs. The <code>aiplz-errors</code> fragment turns a missing or wrong "
    "key (401, <code>context.LastError.Source</code> <code>authorization</code>, reason <code>SubscriptionKeyNotFound</code> or "
    "<code>SubscriptionKeyInvalid</code>) into <code>subscription_key_missing</code> or <code>subscription_key_invalid</code>. "
    "APIM passes a key on to the backend unless a policy removes it, so the API policy deletes the <code>api-key</code> header "
    "and query parameter before the backend call (ADR-053).",
]

# A red dashed legend row for denied paths, worded for this page.
DENIED_LEGEND = ('<div class="legend" style="margin-top:6px"><div class="row"><svg width="30" height="16">'
                 '<path d="M2 8 H28" stroke="#d13438" stroke-width="2" stroke-dasharray="4 4"/></svg>{}</div></div>')


def _x(cidr):
    """10.60.0.64/26 → 10.60.0.x (an address the platform picks at deploy)."""
    return ".".join(cidr.split("/")[0].split(".")[:3]) + ".x"


def _sn(env, part):
    return {n: (c, note) for n, c, note in NET[env][part]["subnets"]}


def _nsg(kind, env=None):
    """The real NSG name from data.NSG (kind: apim-out | hub-pe | aca | app-pe); with env, <env> is filled in."""
    pick = {"apim-out": lambda n: "-apim-out-" in n, "hub-pe": lambda n: n.startswith("nsg-aiplz-pe-"),
            "aca": lambda n: "-aca-" in n, "app-pe": lambda n: n.startswith("nsg-agent-") and "-pe-" in n}[kind]
    name = next(n for n, *_ in NSG if pick(n))
    return name.replace("<env>", env) if env else name


def _nsg_props(kind):
    name = _nsg(kind)
    return [(f"{d_} {p}", f"{sd} · port {port} · {act} — {why}") for n, d_, p, sd, port, act, why in NSG if n == name]


def _asg(kind, env=None):
    """The ASG of a hub private endpoint (kind: apim | aif), from data.ASGS."""
    name = next(a for a, _ in ASGS if f"-{kind}-pe-" in a)
    return name.replace("<env>", env) if env else name


def _test(tid):
    return next(t for t in TESTS if t[0] == tid)


def _pe_x(e):
    """The gateway address the apps reach: an IP the platform picks in the hub's snet-pe (e.g. 10.60.0.x)."""
    return _x(_sn(e, "hub")["snet-pe"][0])


# ================================================================================================ 04 network & DNS
def _env(d, e, x0):
    """Draw one environment (dev or prod) inside the column starting at x0. Returns nothing; ids are prefixed with e.
    Both environments are built the same way (APIM Standard v2: private endpoint in, VNet integration out); only values differ."""
    n, r = NET[e], RES[e]
    hub, app = n["hub"], n["app"]
    hs, aps = _sn(e, "hub"), _sn(e, "app")
    pe_apim, pe_aif = r["pe"]
    pe_ip = _pe_x(e)
    VX, VW, SX, SW, RX, RW = x0 + 12, 500, x0 + 22, 480, x0 + 552, 316
    block = ipaddress.ip_network(n["block"])

    # environment block
    d.container(f"{e}-env", x0, 44, 880, 796, "zone", f"{e} · {n['block']} ({block.num_addresses:,} addresses)", icon="ipam",
                val="APIM Standard v2, private endpoint in + VNet integration out · on demand",
                props=[("Environment", e), ("Address block", n["block"]), ("Range", span(n["block"])),
                       ("Addresses", f"{block.num_addresses:,}"), ("Hub VNet", f"{hub['vnet']} {hub['cidr']}"),
                       ("App VNet", f"{app['vnet']} {app['cidr']}"), ("Next app", n["next_app"]), ("Uptime", r["uptime"]),
                       ("Built", "the same way in dev and prod; only the values differ"),
                       ("Decision", "ADR-019 (address plan), ADR-015 (hub and spoke)")])

    # ---------------------------------------------------------------- the landing zone VNet (one per agent workload, ADR-052)
    d.container(f"{e}-appvnet", VX, 88, VW, 244, "vnet", app["vnet"], icon="vnet",
                val=f"{app['cidr']} · 1,024 addresses", sub=app["rg"],
                props=[("VNet", app["vnet"]), ("Address space", app["cidr"]), ("Range", span(app["cidr"])),
                       ("Resource group", app["rg"]), ("DNS servers", f"Azure-provided ({AZURE_DNS})"),
                       ("Peering", f"with {hub['vnet']} only: {PEERINGS[0]} / {PEERINGS[1]}, created once by the landing-zone "
                                   "attachment, for every agent of the workload"),
                       ("Private DNS links", f"{DNS[e][0][0]} and {KV_ZONE}, both {APP_LINK}, created by the landing-zone "
                                             "attachment (which also writes the Key Vault's record)"),
                       ("Not linked", "the three Foundry privatelink zones — agents cannot skip the gateway (T8)"),
                       ("Built by", f"aiplz-platform modules/agent-landing-zone (network.tf), pinned to {RELEASE}")])
    b1 = "DNS links: gateway + Key Vault zones"
    w1 = len(b1) * 5.8 + 12
    d.badge(VX + VW - 10 - w1, 96, b1, "green")
    b2 = "no link to Foundry zones · T8"
    w2 = len(b2) * 5.8 + 12
    d.badge(VX + VW - 10 - w2, 115, b2, "red")

    aca_cidr, aca_note = aps["snet-aca"]
    d.snet(f"{e}-aca", SX, 146, SW, 122, "snet-aca", aca_cidr, note="Container Apps (internal)",
           props=[("Holds", f"{r['aca_env']} (internal environment)"), ("Delegation", "Microsoft.App/environments"),
                  ("NSG", _nsg("aca", e)), ("Default outbound access", OUTBOUND["snet-aca"]), ("Plan", aca_note)])
    d.node(f"{e}-job", SX + 188, 154, "test", "Smoke-test job", sub=r["test_job"], w=154,
           props=[("Name", r["test_job"]), ("Kind", "Container Apps job (runs to completion): python -m smoke"),
                  ("Started by", "agent-staff-assistant-cd and agent-staff-assistant-up, through ARM (scripts/container_app_job.py)"),
                  ("Runs", "DNS check, T3, T14, T1, T11, app check, T4, T6, T8, T5 — from inside the VNet"),
                  ("Identities", f"{r['app_identity']} (the app's) and {r['probe_identity']} (never onboarded, T4)")])
    d.node(f"{e}-app", SX + 348, 154, "containerapps", "Staff assistant", sub=r["app"], w=128,
           props=[("Name", r["app"]), ("Environment", r["aca_env"]), ("Ingress", "internal only"),
                  ("Identity", r["app_identity"]),
                  ("Calls", f"https://{r['apim_host']}/openai/… with a bearer token and its gateway key (header api-key)"),
                  ("Reaches", f"the gateway's private endpoint {pe_apim} ({pe_ip})"),
                  ("Reads", f"its gateway key from {r['key_vault']} through {r['key_vault_pe']} in its own snet-pe (ADR-053)"),
                  ("Image", "pulled from the shared registry (service tag)")])
    d.row(f"{e}-nsg-aca", SX + 6, 226, "nsg", _nsg("aca", e), val="443: gateway, Key Vault, service tags · deny Internet",
          w=380, kind="NSG",
          props=[("NSG", _nsg("aca", e)), ("Subnet", "snet-aca")] + _nsg_props("aca")
          + [("Other inbound", "Azure's default rules (VNet in, load balancer in, deny the rest)")])
    pe_cidr, pe_note = aps["snet-pe"]
    d.snet(f"{e}-app-pe", SX, 276, SW, 46, "snet-pe", pe_cidr, note="Key Vault endpoint",
           props=[("Holds", pe_note), ("NSG", _nsg("app-pe", e)),
                  ("Default outbound access", OUTBOUND["snet-pe"])] + _nsg_props("app-pe"))
    d.row(f"{e}-kv-pe", SX + 214, 282, "pep", r["key_vault_pe"], val=r["key_vault"], w=186, kind="Private endpoint",
          props=[("Name", r["key_vault_pe"]), ("Subnet", f"the landing zone's snet-pe {pe_cidr}"), ("IP", f"{_x(pe_cidr)} (assigned at deploy)"),
                 ("Target", f"{r['key_vault']}: the landing zone's Key Vault (sub-resource vault), public network access off"),
                 ("Holds", "each container agent's gateway key, secret aiplz-gateway-key-<agent> (ADR-053)"),
                 ("DNS record", f"{KV_ZONE}: written by the landing zone's attachment state from this endpoint's IP "
                                "(no DNS zone group: a workload team writes nothing in the hub)"),
                 ("Reached by", f"the agents in snet-aca only ({_nsg('aca', e)} Out 101, {_nsg('app-pe', e)} In 100)"),
                 ("Created by", "aiplz-platform modules/agent-landing-zone (key-vault.tf); kept by lab-down")])

    # peering
    d.flow(f"{e}-peer", [(x0 + 50, 332), (x0 + 50, 360)], "peer", both=True, speed=30, label="VNet peering", lx=x0 + 88, ly=350,
           props=[("Between", f"{app['vnet']} ↔ {hub['vnet']}"), ("Names", f"{PEERINGS[0]}, {PEERINGS[1]}"),
                  ("Created by", "the landing zone's attachment state (aiplz-gateway-config) when its landing-zone file merges: "
                                 "once, whatever the number of agents (ADR-052)"),
                  ("Transitive", "no — apps never see each other"), ("Decision", "ADR-015")])

    # ---------------------------------------------------------------- hub VNet
    d.container(f"{e}-hub", VX, 360, VW, 306, "vnet", hub["vnet"], icon="vnet",
                val=f"{hub['cidr']} · 1,024 addresses", sub=hub["rg"],
                props=[("VNet", hub["vnet"]), ("Address space", hub["cidr"]), ("Range", span(hub["cidr"])),
                       ("Resource group", hub["rg"]), ("DNS servers", f"Azure-provided ({AZURE_DNS})"),
                       ("Peering", "with every attached landing zone VNet of this environment"),
                       ("Private DNS links", f"all five zones of this environment ({HUB_LINK.replace('<env>', e)}), and the "
                                             "optional de-identification and Event Hubs zones where their switch is on"),
                       ("ASGs", f"{_asg('apim', e)}, {_asg('aif', e)}; asg-aiplz-deid-pe-{e}-eus2 and asg-aiplz-evh-pe-{e}-eus2 "
                                f"only where their switch is on"),
                       ("Optional", f"with usage_pipeline_enabled (off in the lab, ADR-051): snet-func "
                                    f"{'10.60.0.128/27' if e == 'dev' else '10.60.16.128/27'} for the usage ledger function "
                                    f"(delegated Microsoft.App/environments, nsg-aiplz-func-{e}-eus2)"),
                       ("APIM", "not inside this VNet: it is reached by its private endpoint and leaves through snet-apim-out"),
                       ("Built by", "aiplz-platform stacks/network (modules/network-hub); kept by lab-down")])
    d.badge(VX + 218, 368, "DNS links: all 5 zones", "green")

    c, note = hs["snet-apim-out"]
    d.snet(f"{e}-snet-out", SX, 418, SW, 88, "snet-apim-out", c, note="delegated Microsoft.Web/serverFarms",
           props=[("Holds", "APIM Standard v2 outbound VNet integration (no inbound)"), ("Delegation", "Microsoft.Web/serverFarms"),
                  ("Size", "at least /27 (Microsoft's minimum)"), ("NSG", f"{_nsg('apim-out', e)} (required)"),
                  ("Default outbound access", OUTBOUND["snet-apim-out"]), ("Plan", note)])
    d.node(f"{e}-apim-out", SX + 236, 428, "apim", "VNet integration", sub="APIM outbound only", w=150,
           props=[("What", "APIM Standard v2 sends its backend calls from this subnet"), ("Direction", "outbound only — callers never enter here"),
                  ("DNS", "uses the hub VNet's DNS, so the Foundry privatelink zones apply")])
    d.row(f"{e}-nsg-apim-out", SX + 6, 474, "nsg", _nsg("apim-out", e), w=224, kind="NSG",
          props=[("NSG", _nsg("apim-out", e)), ("Subnet", "snet-apim-out")] + _nsg_props("apim-out"))
    c, note = hs["snet-pe"]
    d.snet(f"{e}-snet-pe", SX, 514, SW, 88, "snet-pe", c, note="APIM + Foundry, in ASGs",
           props=[("Holds", ", ".join(r["pe"])), ("Optional", f"pe-deid-aiplz-{e} with deid_enabled (off in the lab), ASG rule 120"),
                  ("Optional too", f"pe-evhns-aiplz-{e} (Event Hubs) with usage_pipeline_enabled (off in the lab), ASG rules 130-140 (ADR-051)"),
                  ("NSG", _nsg("hub-pe", e)),
                  ("Private endpoint network policies", "Enabled, so the NSG applies to the endpoints"),
                  ("Default outbound access", OUTBOUND["snet-pe"]), ("Plan", note)])
    d.node(f"{e}-pe-aif", SX + 202, 524, "pep", pe_aif, sub=f"{_x(c)} · Foundry", w=130,
           props=[("Name", pe_aif), ("Subnet", f"snet-pe {c}"), ("IP", f"{_x(c)} (assigned at deploy)"),
                  ("ASG", f"{_asg('aif', e)} (nsg In 110 targets it)"),
                  ("Target", f"{r['foundry']} (sub-resource account)"),
                  ("DNS records", "privatelink.cognitiveservices / openai / services.ai zones"),
                  ("Created by", "stacks/ai-services"), ("Kept by lab-down", "yes")])
    d.node(f"{e}-pe-apim", SX + 340, 524, "pep", pe_apim, sub=f"{pe_ip} · inbound", w=130,
           props=[("Name", pe_apim), ("Subnet", f"snet-pe {c}"), ("IP", f"{pe_ip} (assigned at deploy) — the gateway address apps reach"),
                  ("ASG", f"{_asg('apim', e)} (nsg In 100 targets it, so the rule follows a new IP at every lab-up)"),
                  ("Target", f"{r['apim']} (sub-resource Gateway)"), ("DNS record", f"{DNS[e][0][0]}: {DNS[e][0][2]}"),
                  ("Created by", "stacks/gateway"), ("Kept by lab-down", "no — removed with the gateway")])
    d.row(f"{e}-nsg-pe", SX + 6, 570, "nsg", _nsg("hub-pe", e), w=190, kind="NSG",
          props=[("NSG", _nsg("hub-pe", e)), ("Subnet", "snet-pe"), ("Needs", "private endpoint network policies on for snet-pe")]
          + _nsg_props("hub-pe"))
    c, note = hs["(free)"]
    d.snet(f"{e}-free", SX, 610, SW, 46, "(free)", c, note="reserved: second gateway or scale-out integration", off=True,
           props=[("Plan", note)])

    # next landing zone (planned)
    d.container(f"{e}-next", VX, 680, VW, 48, "vnet", "next landing zone VNet (when attached)", icon="vnet", cls="c-planned",
                val=f"{n['next_app']} · next free /22 in the {e} block",
                props=[("Address space", n["next_app"]), ("Range", span(n["next_app"])), ("Status", "not created"),
                       ("Given to", "the next agent workload's landing zone (another workload, not another agent: agents of one "
                                    "workload share its VNet, ADR-052)"),
                       ("Gets", "peering to the hub + links to the gateway and Key Vault zones (its landing-zone file)")])

    # Microsoft endpoints reached by service tag (deliberately not private)
    aca_n, out_n = _nsg("aca", e), _nsg("apim-out", e)
    d.container(f"{e}-svc", VX, 740, VW, 76, "plain", "Microsoft endpoints via service tags (not private)", icon="internet",
                props=[("Allowed by", f"{aca_n} Out 110–115 (the app) and {out_n} Out 110–130 (the gateway), port 443"),
                       ("Why", "a lab compromise: no firewall, no AMPLS (ADR-013)"),
                       ("Production", "the same, through a firewall with FQDN rules; telemetry through AMPLS")])
    svc = [("entra", "Entra ID", "tokens", 100,
            [("Service tag", "AzureActiveDirectory"), ("App", f"{aca_n} Out 110: managed identity tokens"),
             ("Gateway", f"{out_n} Out 120: token-validation metadata, managed identity (not yet confirmed on a deployment)")]),
           ("acr", "ACR · MCR", "image pulls", 112,
            [("Service tags", "AzureContainerRegistry (111), Storage.EastUS2 (112), MicrosoftContainerRegistry (113), "
                              "AzureFrontDoor.FirstParty (114)"),
             ("Used by", f"{aca_n}: the app's image and Container Apps' system images")]),
           ("monitor", "Azure Monitor", "telemetry", 126,
            [("Service tag", "AzureMonitor"), ("App", f"{aca_n} Out 115"), ("Gateway", f"{out_n} Out 130 (not yet confirmed on a deployment)")]),
           ("keyvault", "Key Vault", "for APIM", 104,
            [("Service tag", "AzureKeyVault"), ("Rule", f"{out_n} Out 110"),
             ("Why", "Microsoft requires it for APIM v2 VNet integration. The platform has no Key Vault of its own; "
                     "each landing zone's Key Vault (the agents' gateway keys) is reached through its private endpoint, not this tag")])]
    sx = VX + 10
    for i, (icon, lab, val, w, pr) in enumerate(svc):
        d.row(f"{e}-svc{i}", sx, 770, icon, lab, val=val, w=w,
              props=pr + [("Port", "443"), ("Private?", "no — public Microsoft endpoint, allowed by tag")])
        sx += w + 10
    d.flow(f"{e}-svc-f", [(SX, 205), (x0 + 6, 205), (x0 + 6, 790), (VX, 790)], "data", speed=70,
           props=[("From", "snet-aca"), ("To", "Entra ID, registries, Azure Monitor"), ("Port", "443"), ("Rules", f"{aca_n} Out 110–115"),
                  ("Also", f"snet-apim-out reaches Key Vault, Entra ID and Azure Monitor the same way ({out_n} Out 110–130)")])

    # ---------------------------------------------------------------- right column: DNS, zones, PaaS
    d.node(f"{e}-azdns", RX + 40, 110, "dns", "Azure DNS", val=f"{AZURE_DNS} · in every VNet", w=240,
           props=[("Address", AZURE_DNS), ("Role", "answers every lookup from a VNet that uses Azure-provided DNS"),
                  ("Public records", "reads them itself, then checks the private zones linked to the asking VNet"),
                  ("Resolver", "none needed in the lab (no on-premises)")])
    d.container(f"{e}-zones", RX, 188, RW, 242, "plain", f"Private DNS zones · {e}", icon="dnszone",
                val=f"in {hub['rg']} · ADR-014",
                props=[("Zones", len(DNS[e])), ("Resource group", f"{hub['rg']} (stacks/network; kept by lab-down)"),
                       ("Rule", "the gateway and Key Vault zones are linked to the hub and every landing zone VNet; Foundry zones "
                                "to the hub only"),
                       ("Links", f"hub: {HUB_LINK.replace('<env>', e)} (all five); landing zone: {APP_LINK} "
                                 "(gateway and Key Vault zones, by its landing-zone attachment)"),
                       ("Records", "written by the private endpoints' DNS zone groups, not by hand; a landing zone's Key Vault "
                                   "record by its attachment state (ADR-053)"),
                       ("Optional", "with deid_enabled (off in the lab): the de-identification service's zone, named by the "
                                    "service itself, linked to the hub only (ADR-048)"),
                       ("Optional too", "with usage_pipeline_enabled (off in the lab): privatelink.servicebus.windows.net for the "
                                        "usage pipeline's Event Hubs namespace, linked to the hub only (ADR-051)"),
                       ("Decision", "ADR-014")])
    for i, (z, linked, rec, why) in enumerate(DNS[e]):
        d.row(f"{e}-z{i}", RX + 10, 234 + 38 * i, "dnszone", z, val=f"linked: {linked}", w=296, kind="Private DNS zone",
              props=[("Zone", z), ("Linked to", linked), ("Records", rec), ("Why", why or "same Foundry account, another endpoint name")])

    d.node(f"{e}-apim", RX + 40, 440, "apim", "APIM Standard v2", val=r["apim"], sub="public only for the Foundry entrance", w=240,
           props=[("Name", r["apim"]), ("SKU", r["apim_sku"]), ("Network", r["apim_mode"]),
                  ("Inside the VNet?", "no — in by private endpoint, out by VNet integration"),
                  ("Inbound", f"{pe_apim} in snet-pe ({pe_ip})"), ("Outbound", "VNet integration in snet-apim-out"),
                  ("Host name", r["apim_host"]), ("Cost", r["apim_cost"]), ("Create time", r["apim_create"]),
                  ("Uptime", r["uptime"]),
                  ("Soft delete", "lab-down deletes it; lab-up within 48 hours recovers it (recover_soft_deleted, with the platform apply "
                                  "identity's aiplz Deleted API Management Reader; confirmed 12 and 15 Dec)"),
                  ("Public access", "kept on after pass 2 for the Foundry entrance /foundry/openai (foundry_agents_enabled, dev and prod): "
                                    "Foundry prompt agents call from Microsoft's managed agent inference plane with their project's "
                                    "identity and gateway key; without a key both entrances answer 401, and /openai answers only the "
                                    "private endpoint and this environment's block, else 403 private_access_only (T2)"),
                  ("Decision", "ADR-005 (tier), ADR-006 (private gateway), ADR-035 (two passes), ADR-050 (Foundry entrance)")])
    d.node(f"{e}-foundry", RX + 40, 560, "foundry", "Foundry account", val=r["foundry"], sub="public network access off", w=240,
           props=[("Name", r["foundry"]), ("Kind", "AIServices (Microsoft Foundry)"), ("Public network access", "Disabled"),
                  ("Key access", "disabled (local auth off; Azure Policy denies keys, ADR-036)"),
                  ("Private endpoint", f"{pe_aif} (ASG {_asg('aif', e)})"),
                  ("Deployments", " · ".join(f"{m} {t} {c}K TPM" for m, t, c, _ in r["models"])),
                  ("Reached by", "APIM only (its managed identity, over the private endpoint)")])
    d.container(f"{e}-twopass", RX, 644, RW, 84, "note", "Two-pass apply (ADR-035)", icon="lock",
                props=[("Probe", "a data lookup asks whether the gateway already exists"),
                       ("Pass 1", "it does not: created with public access on (Azure refuses to create it closed)"),
                       ("Pass 2", "it does: public network access as foundry_agents_enabled says: kept for the Foundry entrance "
                                  "(dev and prod, ADR-050), Disabled without it"),
                       ("Run by", "the gateway stage's apply job (maxPasses 2)"), ("Proven by", "T9")])
    d.lines(RX + 12, 684, ["A probe checks whether the gateway exists:",
                           "new → created open (Azure refuses it closed);",
                           "exists → closed, or open for Foundry only (T9)."], "t-small", gap=14)
    d.container(f"{e}-egress", RX, 736, RW, 84, "note", "No way out to the internet", icon="nsg",
                props=[("NSGs", "each ends with a deny at priority 4000"), ("Exits", "Microsoft service tags only, port 443"),
                       ("Default outbound access", "off for snet-pe; on for snet-aca and snet-apim-out (and the optional "
                                                   "snet-func; lab compromise: no NAT gateway or firewall), so the NSG deny is "
                                                   "what stops the internet"),
                       ("Production", "Azure Firewall with FQDN rules")])
    d.lines(RX + 12, 776, ["Each NSG allows a few paths, then denies (4000).",
                           "Only exits: Microsoft service tags (bottom left).",
                           "Default outbound on for snet-aca, snet-apim-out."], "t-small", gap=14)

    # ---------------------------------------------------------------- flows
    L1, L2, L3 = x0 + 522, x0 + 532, x0 + 542          # lanes between the VNets and the right column
    host = r["apim_host"]
    d.flow(f"{e}-ask", [(SX + 476, 173), (L1, 173), (L1, 141), (RX + 40, 141)], "dns", speed=70,
           props=[("Hop", "1 · question"), ("From", r["app"]), ("To", f"Azure DNS {AZURE_DNS}"), ("Question", host)])
    d.flow(f"{e}-lookup", [(RX + 248, 172), (RX + 248, 234)], "dns", speed=50,
           props=[("Hop", "2 · look up"), ("Public record", "a redirect (CNAME) to ….privatelink.azure-api.net"),
                  ("Zone", DNS[e][0][0]), ("Linked to", DNS[e][0][1])])
    d.flow(f"{e}-answer", [(RX + 10, 251), (L2, 251), (L2, 195), (SX + 476, 195)], "dns", speed=70,
           props=[("Hop", "3 · answer"), ("Answer", f"{pe_ip}, the gateway's private endpoint ({pe_apim})")])
    d.flow(f"{e}-call", [(SX + 412, 216), (SX + 412, 524)], "data", speed=80,
           props=[("Hop", "4 · call"), ("To", f"{pe_ip}:443 ({pe_apim})"), ("Path", "snet-aca → peering → snet-pe"),
                  ("Allowed by", f"{_nsg('aca', e)} Out 100 and {_nsg('hub-pe', e)} In 100 (ASG {_asg('apim', e)})")])
    d.flow(f"{e}-pe-link", [(SX + 470, 555), (RX + 20, 555), (RX + 20, 480), (RX + 40, 480)], "data", speed=60,
           props=[("Hop", "4 · private link"), ("From", pe_apim), ("To", r["apim"])])
    d.flow(f"{e}-apim-out-f", [(RX + 40, 452), (SX + 386, 452)], "data", speed=60,
           props=[("Hop", "5 · outbound"), ("From", r["apim"]), ("Through", "VNet integration in snet-apim-out")])
    d.flow(f"{e}-apim-dns", [(SX + 386, 436), (L3, 436), (L3, 289), (RX + 10, 289)], "dns", speed=60,
           props=[("Hop", "5 · look up Foundry"), ("Question", f"{r['foundry']}.cognitiveservices.azure.com"),
                  ("Found in", "privatelink.cognitiveservices.azure.com (linked to the hub)")])
    d.flow(f"{e}-out-pe", [(SX + 290, 490), (SX + 290, 524)], "data", speed=50,
           props=[("Hop", "6 · to the endpoint"), ("From", "snet-apim-out"), ("To", pe_aif),
                  ("Allowed by", f"{_nsg('apim-out', e)} Out 100 and {_nsg('hub-pe', e)} In 110 (ASG {_asg('aif', e)})")])
    d.flow(f"{e}-pe-foundry", [(SX + 267, 586), (SX + 267, 594), (RX + 40, 594)], "data", speed=60,
           props=[("Hop", "6 · to the model"), ("Private link", f"{pe_aif} → {r['foundry']}"), ("Auth", "APIM's managed identity token")])
    d.flow(f"{e}-kv", [(SX + 392, 216), (SX + 392, 282)], "data", speed=50,
           props=[("From", r["app"]), ("To", f"{r['key_vault_pe']} → {r['key_vault']}"),
                  ("Reads", "the agent's gateway key (secret aiplz-gateway-key-<agent>), with its own managed identity, at run time"),
                  ("DNS", f"{KV_ZONE}, linked to the landing zone VNet, answers with the endpoint's IP"),
                  ("Allowed by", f"{_nsg('aca', e)} Out 101 and {_nsg('app-pe', e)} In 100")])
    t8 = _test("T8")
    d.flow(f"{e}-skip", [(SX + 440, 216), (SX + 440, 290), (x0 + 527, 290), (x0 + 527, 331), (RX, 331)], "blocked", static=True,
           props=[("Attempt", "the app calls Foundry directly"), ("DNS", "no link to the Foundry zones → the public IP"),
                  ("Result", t8[3]), ("Proven by", "T8")])


def p04():
    d = D(1800, 860)
    d.text(10, 30, f"Supernet {SUPERNET} · {SUB['name']} · {SUB['region']} · one /20 per environment, a hub /22 and one /22 per landing zone",
           "t-cap")
    _env(d, "dev", 10)
    _env(d, "prod", 910)

    # ---------------------------------------------------------------- callouts (shown by their step)
    dhost, phost = RES["dev"]["apim_host"], RES["prod"]["apim_host"]
    dpe, ppe = RES["dev"]["pe"], RES["prod"]["pe"]
    dip, pip = _pe_x("dev"), _pe_x("prod")
    dsn, psn = _sn("dev", "hub"), _sn("prod", "hub")
    x0 = 10
    d.callout("dev-c1", x0 + 184, 112, 318, 1, [f"The app asks Azure DNS {AZURE_DNS}:", f"where is {dhost}?"])
    d.callout("dev-c2", x0 + 556, 192, 288, 2, ["Public record: a redirect (CNAME)", "→ ….privatelink.azure-api.net (zone linked)"])
    d.callout("dev-c3", x0 + 220, 262, 240, 3, [f"Answer: {dip}, in snet-pe", "the gateway's private endpoint"])
    d.callout("dev-c4", x0 + 140, 322, 294, 4, ["App → private endpoint → APIM, port 443", "APIM sits outside the VNet (Standard v2)"],
              kind="data")
    d.callout("dev-c5", x0 + 580, 519, 280, 5, ["APIM leaves through snet-apim-out and", "finds Foundry in the hub's privatelink zone"])
    d.callout("dev-c6", x0 + 600, 640, 250, 6, [f"APIM → {dpe[1]} → Foundry", "Foundry's public access is off"], kind="data")
    d.callout("dev-c7", x0 + 140, 322, 294, "✕", ["No Foundry zone link in landing zones:", "a direct call gets a public IP → 403 (T8)"],
              kind="warn")
    d.callout("dev-cz", x0 + 556, 400, 312, "!", ["privatelink.azure-api.net only sees names", "whose public record redirects to it"])
    x0 = 910
    d.callout("prod-cp", x0 + 172, 112, 338, "✓", [f"Same build, own ranges: hub {NET['prod']['hub']['cidr']}",
                                                   f"snet-apim-out {psn['snet-apim-out'][0]} · snet-pe {psn['snet-pe'][0]}"])
    d.callout("prod-c3", x0 + 220, 262, 240, 3, [f"Answer: {pip}, in snet-pe", "the gateway's private endpoint"])
    d.callout("prod-c4", x0 + 140, 322, 294, 4, ["App → private endpoint → APIM, port 443", "APIM → integration subnet → Foundry PE"],
              kind="data")
    d.callout("prod-cz", x0 + 556, 400, 312, "!", ["privatelink.azure-api.net only sees names", "whose public record redirects to it"])

    steps = [
        {"title": "Find the gateway (dev shown)",
         "text": f"Dev is shown; prod works the same way. ① The staff assistant asks Azure DNS ({AZURE_DNS}, inside every VNet) "
                 f"for {dhost}. ② Azure DNS reads the name's public record: it is only a redirect (a CNAME) to "
                 "….privatelink.azure-api.net, and that private zone is linked to the landing zone VNet. "
                 f"③ The zone answers with the gateway's private endpoint IP, ≈ {dip} in snet-pe ({dsn['snet-pe'][0]}). "
                 "DNS is only the lookup: the request itself never goes through DNS.",
         "focus": ["dev-app", "dev-azdns", "dev-z0", "dev-pe-apim", "dev-c1", "dev-c2", "dev-c3"],
         "flows": ["dev-ask", "dev-lookup", "dev-answer"]},
        {"title": "In by private endpoint, out by integration",
         "text": f"④ The app opens HTTPS to {dip}:443. The packet crosses the VNet peering to {dpe[0]} in the hub's snet-pe and "
                 f"reaches APIM Standard v2, which is not inside the VNet. {_nsg('aca', 'dev')} lets the app reach only the hub's "
                 f"snet-pe on 443; {_nsg('hub-pe', 'dev')} lets the dev block in on 443, to the endpoint's application security "
                 f"group {_asg('apim', 'dev')} only. APIM's own calls leave through snet-apim-out (VNet integration, outbound "
                 "only). The second apply keeps APIM's public access on only for the Foundry entrance (step “One public door”), "
                 "which still needs a Foundry project's identity and its gateway key; /openai answers only this private path (T2, T9).",
         "focus": ["dev-app", "dev-pe-apim", "dev-apim", "dev-apim-out", "dev-nsg-aca", "dev-nsg-pe", "dev-c4"],
         "flows": ["dev-call", "dev-peer", "dev-pe-link", "dev-apim-out-f"]},
        {"title": "Gateway → model, and no short cut",
         "text": "⑤ APIM leaves through snet-apim-out and looks up the Foundry name; the three Foundry privatelink zones are "
                 f"linked to the hub VNet only, so the answer is {dpe[1]}'s IP in snet-pe. ⑥ APIM calls Foundry through that "
                 f"endpoint ({_nsg('apim-out', 'dev')} Out 100 and {_nsg('hub-pe', 'dev')} In 110, to the ASG "
                 f"{_asg('aif', 'dev')}); Foundry's public access is off. "
                 "✕ The landing zone VNet has no link to those zones: a direct call from an agent gets the public IP and a 403 (T8).",
         "focus": ["dev-apim", "dev-apim-out", "dev-z1", "dev-z2", "dev-z4", "dev-pe-aif", "dev-foundry", "dev-app",
                   "dev-c5", "dev-c6", "dev-c7"],
         "flows": ["dev-apim-out-f", "dev-apim-dns", "dev-out-pe", "dev-pe-foundry", "dev-skip"]},
        {"title": "Prod: built the same way, with its own ranges",
         "text": f"Prod is the same code with different values: hub {NET['prod']['hub']['cidr']}, snet-apim-out "
                 f"{psn['snet-apim-out'][0]}, snet-pe {psn['snet-pe'][0]}, landing zone VNet {NET['prod']['app']['cidr']}. Its own "
                 f"privatelink.azure-api.net zone answers with prod's private endpoint IP (≈ {pip}), and the call takes the same "
                 "path: private endpoint in, VNet integration out. Beyond the ranges, only model capacity (300K TPM vs 100K), "
                 "approvals before prod stages and the Entra resource app differ.",
         "focus": ["prod-app", "prod-pe-apim", "prod-apim", "prod-apim-out", "prod-pe-aif", "prod-foundry", "prod-z0",
                   "prod-snet-out", "prod-snet-pe", "prod-cp", "prod-c3", "prod-c4"],
         "flows": ["prod-ask", "prod-lookup", "prod-answer", "prod-call", "prod-peer", "prod-pe-link", "prod-apim-out-f",
                   "prod-apim-dns", "prod-out-pe", "prod-pe-foundry"]},
        {"title": "One public door, for Foundry agents only",
         "text": "Foundry prompt agents make their model calls from Microsoft's managed agent inference plane, which no private "
                 "endpoint reaches, so the gateway keeps public network access after the second apply where "
                 "foundry_agents_enabled is on (dev and prod, ADR-050). The private endpoint stays, and the network view of the "
                 "apps does not change: their DNS still answers with the private endpoint, and /openai answers only the "
                 "private endpoint and this environment's /20 (403 private_access_only otherwise, T2). The public door is "
                 "/foundry/openai, guarded by two credentials of one onboarded Foundry project: its identity's token and its own "
                 "gateway key (ADR-053). Without a key, both entrances answer 401 before any policy. The Foundry account behind "
                 "the gateway stays private (T8).",
         "focus": ["dev-apim", "prod-apim", "dev-twopass", "prod-twopass", "dev-pe-apim", "prod-pe-apim", "dev-foundry", "prod-foundry"]},
        {"title": "Why privatelink.azure-api.net is safe",
         "text": "A private zone takes over every name that ends in its name, for each VNet it is linked to; a name it holds no "
                 "record for comes back \"not found\". privatelink.azure-api.net is safe because only names with a private "
                 "endpoint are sent to it: their public record redirects there. Every other *.azure-api.net name (another "
                 "team's gateway, a vendor's API) never reaches the zone and resolves as normal. The picture under the diagram "
                 "shows why a zone for all of azure-api.net would be a trap.",
         "focus": ["dev-z0", "prod-z0", "dev-appvnet", "prod-appvnet", "dev-cz", "prod-cz"]},
        {"title": "NSGs, ASGs and outbound access",
         "text": "Four NSGs per environment (a fifth, nsg-aiplz-func, with the optional usage pipeline), each ending in a deny at "
                 "priority 4000. "
                 f"{_nsg('aca')} lets the app reach the hub's snet-pe, its own snet-pe (the Key Vault's endpoint, Out 101) and the "
                 "Microsoft service tags Container Apps needs on 443, "
                 f"then denies Internet. {_nsg('hub-pe')} (private endpoint network policies are on for snet-pe, so it applies) "
                 "lets the environment's /20 reach the APIM endpoint and snet-apim-out reach the Foundry endpoint (and, where "
                 "switched on, the de-identification and Event Hubs endpoints), then denies everything else, even by IP. Its rules target application security groups, not addresses: the gateway's "
                 "endpoint gets a new IP at every lab-up and simply joins its ASG again. "
                 f"{_nsg('apim-out')} lets the integration subnet reach the Foundry endpoint and three service tags (Key Vault, "
                 "Entra ID, Azure Monitor), then denies Internet. snet-pe has no default outbound access; snet-aca and "
                 "snet-apim-out keep it (lab compromise: no NAT gateway or firewall), so the NSG deny is what stops the internet.",
         "focus": ["dev-nsg-aca", "dev-nsg-apim-out", "dev-nsg-pe", "prod-nsg-aca", "prod-nsg-apim-out", "prod-nsg-pe",
                   "dev-aca", "prod-aca", "dev-snet-out", "prod-snet-out", "dev-snet-pe", "prod-snet-pe",
                   "dev-pe-apim", "prod-pe-apim", "dev-pe-aif", "prod-pe-aif", "dev-egress", "prod-egress"]},
        {"title": "Deliberately not private",
         "text": "Tokens (Entra ID), image pulls (ACR, MCR) and telemetry (Azure Monitor) go to Microsoft's public endpoints, "
                 "allowed by service tag; so does APIM's own Key Vault traffic, which Microsoft requires for APIM v2 VNet "
                 "integration (the landing zones' Key Vaults are not reached this way: next step). This is an explicit lab "
                 "compromise (ADR-013); production puts them behind a firewall and Azure Monitor Private Link Scope.",
         "focus": ["dev-svc", "prod-svc", "dev-aca", "prod-aca"], "flows": ["dev-svc-f", "prod-svc-f"]},
        {"title": "The gateway key, privately",
         "text": f"Each call needs the agent's gateway key as well as its token (ADR-053, page 05). The key lives in the landing "
                 f"zone's own Key Vault, {RES['dev']['key_vault']} in dev, with public network access off. The app reads it through "
                 f"the vault's private endpoint {RES['dev']['key_vault_pe']} in the landing zone's snet-pe ({NET['dev']['app']['subnets'][1][1]}), "
                 f"allowed by {_nsg('aca', 'dev')} Out 101 and {_nsg('app-pe', 'dev')} In 100. The zone {KV_ZONE} lives in the hub, "
                 "like the gateway's; the landing zone's attachment links it to the landing zone VNet and writes the vault's record "
                 "from the endpoint's IP. Prod is the same, with its own vault.",
         "focus": ["dev-app", "dev-kv-pe", "dev-app-pe", "dev-z3", "dev-appvnet", "dev-nsg-aca", "prod-kv-pe", "prod-z3"],
         "flows": ["dev-kv", "prod-kv"]},
        {"title": "The next app",
         "text": f"Each new workload gets the next free /22 of its environment: {NET['dev']['next_app']} in dev, "
                 f"{NET['prod']['next_app']} in prod. Merging its landing-zone file creates the peering to the hub and links the "
                 f"gateway zone (privatelink.azure-api.net) and the Key Vault zone ({KV_ZONE}) to its VNet — never the "
                 "Foundry zones.",
         "focus": ["dev-next", "prod-next", "dev-z0", "prod-z0", "dev-z3", "prod-z3"]},
    ]

    learn = [
        f"How the address plan splits {SUPERNET} into a /20 per environment, a hub /22 and one /22 per landing zone ({adr(19)}, {adr(52)}).",
        f"How an agent finds the gateway by name: Azure DNS, {term('private DNS zone', 'private DNS zones')} and which VNet each zone is linked to.",
        f"How both gateways are reached the same way: a {term('private endpoint')} in, {term('VNet integration')} out "
        f"({adr(6)}) — and why <code>privatelink.azure-api.net</code> is safe ({adr(14)}).",
        f"Why apps cannot reach the models without the gateway ({test_link('T8')}), and what is deliberately not private.",
    ]
    notes = f"""<p>The same pattern twice: dev and prod are built the same way from the same code, only the ranges differ. Each has
an AI hub VNet with the gateway's and the model's private endpoints, APIM's outbound integration subnet, and the staff
assistant's VNet {term('VNet peering', 'peered')} to it. Hover any element for its values; the tables under the diagram
list every range, zone and rule.</p>
<ul><li>Faded subnets are reserved; the dashed VNet is the next landing zone's slot (another workload; further agents of a
workload share its VNet).</li>
<li>Names and rules are the ones in the code: the hub in <code>aiplz-platform/modules/network-hub</code>, the landing zone VNet in
<code>modules/agent-landing-zone/network.tf</code>, the zones in <code>modules/private-dns</code>.</li>
<li>IPs marked <code>.x</code> are picked by Azure at deploy time.</li>
<li>Policies, identities and limits inside the gateway: {pg("05")}. Egress and guardrails: {pg("11")}.</li></ul>
{DENIED_LEGEND.format("Denied: no DNS link, public access off (T8)")}
{talk("Hospitals usually keep private DNS zones in a central connectivity subscription and let policy write the records; the gateway zone would be linked through that process, not by hand.",
      "Both gateways use a private endpoint, so Azure's CNAME into <code>privatelink.azure-api.net</code> does the DNS work, as in the AI Citadel module's Standard v2 example. A gateway injected into a subnet (Premium) would instead need one zone per gateway host name, never one for all of <code>azure-api.net</code>.",
      "Egress: the lab denies Internet with NSGs; a hospital forces <code>0.0.0.0/0</code> through a firewall with FQDN rules and logs every flow.",
      "Plan addresses before anything else: overlapping ranges block peering and on-premises routing later.")}
<p><b>Next:</b> {pg("05")} — what happens inside the gateway.</p>"""

    return page("04-network-and-dns.html", "Network & DNS",
                "Dev and prod side by side, built the same way: every VNet and subnet with its range and usable addresses, "
                "where the private endpoints and APIM's integration subnet sit, the NSGs, the peering, and which private DNS "
                "zone is linked to which VNet. Walk-through: how an app finds and reaches the gateway, and how the gateway "
                "reaches the model.",
                d, steps, boxes=("zone", "vnet", "snet"), flows=("dns", "data", "peer"), notes=notes,
                sources="Values: data.py (NET, DNS, NSG, ASGS, RES). Code: aiplz-platform modules/network-hub, "
                        "modules/private-dns, modules/agent-landing-zone/network.tf, stacks/network, modules/apim-gateway. "
                        "Pattern: AI Citadel APIM module (Standard v2: private endpoint in, VNet integration out, two-pass).", learn=learn, below=_p04_below())


def _fig_dns_trap():
    dh = RES["dev"]["apim_host"]
    dev_short = "apim-aiplz-dev-….azure-api.net"
    gw = "<gateway>.azure-api.net"          # a made-up internal-mode gateway name (learning aside only)
    pe_ip = _pe_x("dev")
    d = D(1140, 470)
    W, G = 230, 45
    xs4 = [42 + i * (W + G) for i in range(4)]
    xs3 = [42, 455, 867]

    def lane(id_, y, kind, title, val, props):
        d.container(id_, 20, y, 1100, 136, kind, title, val=val, props=props)

    def hop(id_, a, b, kind="dns"):
        (x1, y1), (x2, y2) = d.pt(a, "r"), d.pt(b, "l")
        d.flow(id_, [(x1, y1), (x2, y2)], kind, speed=60)

    # lane 1: internal-mode APIM (a learning aside: not used in this lab)
    lane("tr-l1", 16, "plain", "1 · Internal-mode APIM (Developer or Premium; not used here): a zone for one name",
         "no private endpoint, so you write the private answer yourself; a zone for its one host name leaves every other name alone",
         [("Applies to", "APIM injected into a subnet in internal mode: Developer or Premium"),
          ("Zone", "one per gateway host name, with a single @ record"), ("Used here?", "no — our gateways have private endpoints (ADR-014)")])
    d.node("tr-a1", xs3[0], 66, "containerapps", "The app asks", val=gw, sub="a gateway inside its subnet", w=W,
           props=[("Question", f"{gw} (a made-up internal-mode gateway)"), ("Asked of", f"Azure DNS {AZURE_DNS}")])
    d.node("tr-z1", xs3[1], 66, "dnszone", "Private zone", val=gw, sub="exactly this name · others skip it", w=W,
           props=[("Zone", f"{gw} (named after the one host name)"), ("Record", "@ A → the gateway's private IP"),
                  ("Covers", "this one host name and nothing else")])
    d.node("tr-r1", xs3[2], 66, "apim", "Answer: its private IP", val="an address in its subnet", sub="✓ private", w=W,
           props=[("Answer", "the gateway's private IP in its own subnet"), ("Result", "the app reaches the gateway privately"),
                  ("Used here?", "no — see lane 3")])
    hop("tr-f1a", "tr-a1", "tr-z1")
    hop("tr-f1b", "tr-z1", "tr-r1")
    # lane 2: the trap
    lane("tr-l2", 168, "warn", "2 · The trap (not used): one zone for all of azure-api.net",
         "the zone claims every *.azure-api.net name but holds only our one record",
         [("Zone", "azure-api.net"), ("Problem", "a name it has no record for comes back \"not found\"; public DNS is never asked"),
          ("Who breaks", "every other API Management service any app in that VNet calls")])
    d.node("tr-a2", xs3[0], 218, "containerapps", "The app asks", val="other-team.azure-api.net", sub="any other gateway or vendor API",
           w=W, props=[("Question", "another team's or a vendor's *.azure-api.net name")])
    d.node("tr-z2", xs3[1], 218, "dnszone", "Private zone", val="azure-api.net", sub="“that's mine — no such record”", w=W,
           props=[("Zone", "azure-api.net (deliberately not created)"), ("Behaviour", "answers for every name under it")])
    d.node("tr-r2", xs3[2], 218, "alert", "Answer: not found", val="that API stops working", sub="✕ for every app in the VNet", w=W,
           props=[("Answer", "NXDOMAIN (name does not exist)")])
    hop("tr-f2a", "tr-a2", "tr-z2")
    hop("tr-f2b", "tr-z2", "tr-r2", "blocked")
    # lane 3: our gateways (dev and prod, the same pattern; dev values shown)
    lane("tr-l3", 320, "zone", "3 · Our gateways (dev and prod): Azure redirects the name for us",
         "only a name with a private endpoint has a public record that redirects to privatelink.azure-api.net",
         [("Zone", "privatelink.azure-api.net (one per environment)"),
          ("Linked to", f"{DNS['dev'][0][1]}; prod: {DNS['prod'][0][1]}"),
          ("Other names", "a gateway with no private endpoint gets no redirect, so this zone never sees it")])
    d.node("tr-a3", xs4[0], 370, "containerapps", "The app asks", val=dev_short, sub="staff assistant (dev shown)", w=W,
           props=[("Question", dh), ("Prod", RES["prod"]["apim_host"] + ", the same way")])
    d.node("tr-d3", xs4[1], 370, "dns", "Public record says", val="go to ….privatelink.azure-api.net", sub="a redirect (CNAME)", w=W,
           props=[("Record", f"{dh} CNAME {dh.replace('.azure-api.net', '.privatelink.azure-api.net')}"),
                  ("Added by", "Azure, when the private endpoint is created"), ("Read by", f"Azure DNS {AZURE_DNS}, inside the VNet")])
    d.node("tr-z3", xs4[2], 370, "dnszone", "Private zone", val="privatelink.azure-api.net", sub="linked to the dev VNets", w=W,
           props=[("Zone", DNS["dev"][0][0]), ("Record", DNS["dev"][0][2]), ("Linked to", DNS["dev"][0][1])])
    d.node("tr-r3", xs4[3], 370, "pep", f"Answer: {pe_ip}", val="the private endpoint's IP", sub="✓ private", w=W,
           props=[("Answer", f"an IP in {_sn('dev', 'hub')['snet-pe'][0]} (snet-pe); prod: in {_sn('prod', 'hub')['snet-pe'][0]}"),
                  ("Result", "the app reaches APIM privately")])
    hop("tr-f3a", "tr-a3", "tr-d3")
    hop("tr-f3b", "tr-d3", "tr-z3")
    hop("tr-f3c", "tr-z3", "tr-r3")
    return figure(d, "The same kind of question in three set-ups. 3 is ours (dev shown; prod is built the same way): Azure "
                     "itself redirects our gateway's name to privatelink.azure-api.net, so that zone only sees names sent to it. "
                     "1 and 2 are a learning aside, not used here: a gateway inside its subnet (internal mode) needs a zone for "
                     "its one name, and a zone for all of azure-api.net would answer \"not found\" for every other gateway. "
                     "Hover any box for its values.", "The DNS trap")


def _dns_trap():
    aside = [
        "<b>A gateway inside the subnet has no redirect.</b> APIM in " + term('internal VNet mode') + " (Developer or "
        "Premium) is injected into a subnet with only a private IP and no private endpoint. Azure publishes no redirect for "
        "its name, so you would have to write the private answer yourself, in a private zone.",
        "<b>The tempting zone is a trap.</b> The obvious zone name is <code>azure-api.net</code>, because the gateway is "
        "<code>apim-…azure-api.net</code>. But that page would cover <i>every</i> <code>*.azure-api.net</code> name, and it would hold "
        "only ours. Any app in that VNet calling another team's or a vendor's API Management would get \"not found\".",
        "<b>The fix: name the zone after the one host name.</b> A zone called <code>&lt;gateway&gt;.azure-api.net</code>, with a "
        "single record at its top (the <code>@</code> record) pointing to the private IP, covers exactly one name, so nothing "
        "else in the VNet changes. This per-hostname zone is the pattern the AI Citadel module uses for internal mode; "
        f"{adr(14)} records that we don't need it.",
    ]
    return f"""<h2 id="dns-trap">The DNS trap, in plain words</h2>
<p>Think of DNS as the phone book an app uses to turn a name into an address. A {term('private DNS zone')} is a private
page of that phone book that only the linked VNets read. The catch: <b>once a VNet has a private page for a name ending, it
reads only that page for every name with that ending.</b> If the name is not on the page, the answer is "not found". It does
not go back to the public phone book.</p>
<p>Two things to keep straight. <b>DNS only finds the address</b>: the request itself then goes straight to that address
and never passes through DNS. And <b>the app never talks to the internet to look a name up</b>: it asks Azure DNS
(<code>{AZURE_DNS}</code>), which sits inside every VNet and does the whole lookup for it. "Public record" below just means
the entry everyone in the world sees for a name; Azure DNS reads it, the app does not.</p>
{_fig_dns_trap()}
{steps_ol(
    "<b>Our gateways have private endpoints, so Azure's redirect does the work.</b> Both gateways, dev and prod, are reached "
    "through a " + term('private endpoint') + ". When it is created, Azure turns the gateway name's public record into a "
    "redirect, a " + term('CNAME') + ": \"the real name is <code>apim-….privatelink.azure-api.net</code>\". Azure DNS follows it "
    "and finds the private page, which is linked to the hub and every landing zone VNet. Only names that have a private endpoint get "
    "that redirect, so the <code>privatelink.azure-api.net</code> zone only ever sees names that were sent to it. Every other "
    f"<code>*.azure-api.net</code> name, such as another team's gateway or a vendor's API, resolves as normal. That is why the "
    f"zone is safe to link to every landing zone VNet ({adr(14)}).",
)}
<h3>Learning aside, not used here: what internal-mode APIM would need</h3>
<ol class="bigsteps" style="counter-reset:bs 1">{"".join(f"<li>{x}</li>" for x in aside)}</ol>
{call("<b>Is public access on?</b> On the gateway, for one door only. The public record points to a public address, "
      "because Azure keeps one for every service. With <code>foundry_agents_enabled</code> (dev and prod) the second apply keeps "
      "the gateway's public access on for the Foundry entrance <code>/foundry/openai</code>, which needs a Foundry project's "
      f"identity and its own {term('gateway key')} ({adr(53)}). APIM checks the key before any policy, so a caller from outside "
      "without one gets 401 <code>subscription_key_missing</code> on both entrances; with a key, <code>/openai</code> still "
      "answers anyone outside the platform's network with 403 <code>private_access_only</code> before it reads a token "
      f"({test_link('T2')}, {test_link('T9')}). Foundry's public network access is off. "
      "Someone who looks up the name from outside reaches an address where the gateway refuses them.", warn=True)}
{call("<b>Rule of thumb.</b> A private zone takes over every name that ends in its name. Make it as narrow as possible: a "
      "<code>privatelink.*</code> zone that Azure redirects into (our gateways), or one zone per host name (internal mode, "
      "not used here). The same rule is why the three Foundry zones are linked to the hub only: a landing zone VNet without them "
      f"cannot resolve the models privately, so it cannot skip the gateway ({test_link('T8')}).")}
{talk("In an interview: \"Our gateways use private endpoints, so Azure's CNAME into privatelink.azure-api.net does the work "
      "and no other name is affected. With internal-mode APIM we would never create an azure-api.net private zone, because "
      "it would take over every APIM name for every linked VNet; we would create one zone per gateway host name.\"",
      "In a hospital the privatelink zones live once, centrally, and every VNet uses them. A privatelink zone still answers "
      "\"not found\" for another team's private endpoint it holds no record for, which is why the records are written "
      "centrally by policy rather than per team.")}"""


def _p04_below():
    # address plan
    rows = []
    sup = ipaddress.ip_network(SUPERNET)
    free20 = len(list(sup.subnets(new_prefix=20))) - len(NET)
    rows.append(["Supernet", "—", f"<code>{SUPERNET}</code>", E(span(SUPERNET)), f"{sup.num_addresses:,}", "—",
                 f"The whole lab; {free20} of its 16 /20s are still free ({adr(19)})"])
    for e in ("dev", "prod"):
        n = NET[e]
        b = ipaddress.ip_network(n["block"])
        rows.append([f"<b>{e}</b> block", "—", f"<code>{n['block']}</code>", E(span(n["block"])), f"{b.num_addresses:,}", "—",
                     E(RES[e]["uptime"])])
        for part, label in (("hub", "hub VNet"), ("app", "landing zone VNet")):
            v = n[part]
            rows.append([f"{e} {label}", f"<code>{v['vnet']}</code>", f"<code>{v['cidr']}</code>", E(span(v["cidr"])),
                         f"{ipaddress.ip_network(v['cidr']).num_addresses:,}", "—", f"<code>{v['rg']}</code>"])
            for sname, c, note in v["subnets"]:
                rows.append([f"&nbsp;&nbsp;↳ subnet", f"<code>{E(sname)}</code>", f"<code>{c}</code>", E(span(c)),
                             f"{ipaddress.ip_network(c).num_addresses:,}", f"{usable(c):,}", E(note)])
        rows.append([f"{e} next app", "(not created)", f"<code>{n['next_app']}</code>", E(span(n["next_app"])), "1,024", "—",
                     "the next app whose onboarding file merges"])
    plan = table(["Level", "Name", "CIDR", "Range", "Addresses", "Usable", "Purpose / resource group"], rows)

    dns_rows = [[e, f"<code>{E(z)}</code>", E(linked), E(rec), E(why) or "—"] for e in ("dev", "prod") for z, linked, rec, why in DNS[e]]
    dns = table(["Env", "Zone", "Linked to", "Records", "Why"], dns_rows)

    nsg_rows = [[f"<code>{E(n_)}</code>", d_, str(p), E(sd), E(port), f"<b>{act}</b>", E(why)] for n_, d_, p, sd, port, act, why in NSG]
    nsg = table(["NSG", "Dir", "Priority", "Source → destination", "Port", "Action", "Why"], nsg_rows)
    asg_rules = {"apim": "In 100", "aif": "In 110", "deid": "In 120", "evh": "In 130 and 140 (and nsg-apim-out Out 140)"}
    asg = table(["Application security group", "Holds", "Targeted by"],
                [[f"<code>{E(a)}</code>", E(held),
                  f"<code>{E(_nsg('hub-pe'))}</code> " + E(next(v for k, v in asg_rules.items() if f"-{k}-pe-" in a))] for a, held in ASGS])
    sub_rows = [["hub", "<code>snet-apim-out</code>", f"<code>{E(_nsg('apim-out'))}</code>", "—", E(OUTBOUND["snet-apim-out"])],
                ["hub", "<code>snet-pe</code>", f"<code>{E(_nsg('hub-pe'))}</code>", "Enabled", E(OUTBOUND["snet-pe"])],
                ["app", "<code>snet-aca</code>", f"<code>{E(_nsg('aca'))}</code>", "—", E(OUTBOUND["snet-aca"])],
                ["app", "<code>snet-pe</code> (the Key Vault's endpoint)", f"<code>{E(_nsg('app-pe'))}</code>", "Enabled", E(OUTBOUND["snet-pe"])],
                ["hub", "<code>snet-func</code> (10.60.0.128/27 dev, 10.60.16.128/27 prod; only with usage_pipeline_enabled, ADR-051)",
                 "<code>nsg-aiplz-func-&lt;env&gt;-eus2</code>", "—",
                 "on, as for snet-apim-out: the Logs Ingestion API and Entra ID are public endpoints and the lab has no NAT gateway or "
                 "firewall; the NSG denies the rest of the Internet"]]
    subnets = table(["VNet", "Subnet", "NSG", "Private endpoint network policies", "Default outbound access"], sub_rows)

    def slots(e):
        n = NET[e]
        used = {n["hub"]["cidr"], n["app"]["cidr"], n["next_app"]}
        all22 = [str(s) for s in ipaddress.ip_network(n["block"]).subnets(new_prefix=22)]
        return all22, [s for s in all22 if s not in used]

    d22, dfree = slots("dev")
    p22, pfree = slots("prod")
    grow = f"""<p>Each environment's /20 holds exactly four /22s: the hub, the staff assistant, the next app
(<code>{NET['dev']['next_app']}</code> in dev, <code>{NET['prod']['next_app']}</code> in prod) and one more
(<code>{', '.join(dfree)}</code> in dev, <code>{', '.join(pfree)}</code> in prod). A fourth app in one environment would need a
second /20 for it: {free20} of the 16 /20s in <code>{SUPERNET}</code> are unassigned, so the plan grows without renumbering
(that choice would be a new ADR). The range does not overlap the Zava <code>10.100</code> plan ({adr(19)}).</p>
<p>Inside each hub, <code>{_sn('dev', 'hub')['(free)'][0]}</code> (dev) and <code>{_sn('prod', 'hub')['(free)'][0]}</code>
(prod) stay reserved for a second gateway, or for a /24 integration subnet if the gateway scales out (snet-apim-out is a /26
today; VNet integration needs at least a /27). Every subnet loses 5 addresses to Azure, which is why a /27 has 27 usable.</p>"""

    egress = labprod([(E(t), E(lab), E(prod)) for t, lab, prod in COMPROMISES if t in ("Egress control", "Tokens, image pulls", "Telemetry")]
                     + [("Private DNS", "Zones in the lab subscription, linked per VNet by the pipelines",
                         "Central zones in a connectivity subscription; records written by policy; a DNS resolver for on-premises names")])

    return f"""<h2 id="address-plan">Address plan</h2>
<p>Every range on the diagram, from the supernet down to each subnet. Usable = addresses minus the 5 Azure keeps in every subnet.</p>
{plan}
<h2 id="dns">Private DNS zones</h2>
<p>Which zone answers for which name, and which VNets can see it. The gateway zone and the Key Vault zone
(<code>{KV_ZONE}</code>, so each landing zone's agents find their own {term("Key Vault")} privately, {adr(53)}) are linked to
the hub and to every landing zone VNet; the three Foundry zones are linked to the hub only, so only APIM can resolve the
models privately ({adr(14)}, {test_link("T8")}).</p>
{dns}
<p>All five zones of an environment live in its network resource group, <code>{NET['dev']['hub']['rg']}</code> or
<code>{NET['prod']['hub']['rg']}</code>, created by <code>stacks/network</code> and kept by lab-down. The hub link is
<code>{HUB_LINK}</code> (all five zones); a landing zone's link, <code>{APP_LINK}</code> (on the gateway zone and on the Key
Vault zone), and its two peerings (<code>{PEERINGS[0]}</code>, <code>{PEERINGS[1]}</code>) belong to its
{term("landing-zone attachment")} state in <code>aiplz-gateway-config</code>, once per landing zone ({pg("08")}, {adr(52)}).
The A records are written by the private endpoints' DNS zone groups, never by hand, with one exception: the landing zone's
Key Vault endpoint (<code>pe-kv-agent-&lt;code&gt;-&lt;env&gt;</code>, in its own <code>snet-pe</code>) has no DNS zone group,
because a workload team writes nothing in the hub, so its attachment state writes the vault's record from the endpoint's IP
({adr(53)}).</p>
<p>Optional zones, only where their switch is on and linked to the hub only: the de-identification service's
({adr(48)}) and <code>privatelink.servicebus.windows.net</code> for the usage pipeline's Event Hubs namespace
({adr(51)}): only the gateway and the usage ledger function, both in the hub, resolve it.</p>
<p>Why <code>privatelink.azure-api.net</code> is safe to link to every landing zone VNet in both environments, and why a zone for
all of <code>azure-api.net</code> would not be: see <a class="xref" href="#dns-trap">The DNS trap, in plain words</a> just below.</p>
{_dns_trap()}
<h2 id="nsg">NSG rules</h2>
<p>The rules as the code creates them (one standalone rule resource each, so a change never rewrites a whole NSG); the
full reasoning is on {pg("11")}. Everything not listed falls to Azure's default rules and the final deny. The service-tag
rules on <code>{_nsg('apim-out')}</code> (Key Vault, Entra ID, Azure Monitor) and <code>{_nsg('aca')}</code> (Entra ID,
registries, storage, Front Door, Azure Monitor) are what Microsoft requires for APIM v2 VNet integration and for Container
Apps.</p>
{nsg}
<h3>Application security groups</h3>
<p>The hub NSG targets the private endpoints by {term("application security group")}, not by address (the last two
exist only with their optional component). The network
stack creates the ASGs; each endpoint joins its group when its own stack creates it. The gateway's endpoint is destroyed
by lab-down and gets a new IP at the next lab-up, so a rule written for an IP would go stale; the ASG follows it.</p>
{asg}
<h3>Subnet settings</h3>
<p>NSGs apply to private endpoints only when the subnet's private endpoint network policies are on. Default outbound access
stays on where Microsoft-required egress has no other way out in the lab; there the NSG's deny at 4000 is what stops the
internet.</p>
{subnets}
<h2 id="grow">Growing the plan</h2>
{grow}
<h2 id="labprod">Lab vs production: egress and DNS</h2>
{egress}
<p><b>Next:</b> {pg("05")} — the policy pipeline inside the gateway.</p>"""


# ================================================================================================ 05 AI gateway
ROW_ICON = {"Key": "lock", "0": "pep", "1": "entra", "2": "group", "3": "clock", "PII": "language", "4": "safety", "5": "uami",
            "6": "pep", "7": "appinsights", "Restore": "lock", "8": "doc"}
# APIM's own key check runs before any policy (ADR-053), so its row sits above the inbound section; step 0 (/openai only)
# has a row of its own, so the order reads from the top down: key, source, token, caller and key binding, limit, …
KEY_Y, KEY_H = 176, 56
ROW_Y = {"0": 274, "1": 314, "2": 354, "3": 394, "PII": 434, "4": 474, "5": 514, "6": 602, "7": 690, "Restore": 730, "8": 770}
ROW_FAIL = {"Key": ("401 subscription_key_missing", "T14"), "0": ("403 private_access_only", "T2"), "1": ("401 unauthorized", "T3"),
            "2": ("403 caller_not_onboarded", "T4"), "3": ("429 token_limit + Retry-After", "T5"), "4": ("403 content_blocked", "T6")}
# Every refusal a step can give (ADR-040, ADR-053), for the hover details and the table.
ROW_FAIL_ALL = {"Key": "401 subscription_key_missing · 401 subscription_key_invalid",
                "0": "403 private_access_only", "1": "401 unauthorized", "2": "403 caller_not_onboarded · 403 subscription_mismatch",
                "3": "403 model_not_allowed · 429 token_limit (Retry-After) · 403 token_quota",
                "PII": "400 streaming_not_supported · 403 pii_blocked · 413 pii_check_too_large · 503 pii_check_unavailable",
                "Restore": "5xx gateway_error (restoring needs no service call)",
                "4": "403 content_blocked · 503 content_safety_unavailable", "6": "5xx gateway_error (no backend detail)"}
# Where each step lives in aiplz-gateway-config/policies/ (the API policy includes the fragments). A value that starts
# with "the " is not a file under policies/.
ROW_SRC = {"Key": "the APIs require a key (modules/apim-api, subscription_required); the products and subscriptions come from "
                  "modules/app-onboarding/gateway-key.tf, linked to the APIs by stacks/apis; fragments/aiplz-errors.xml reshapes the refusals",
           "0": "api-azure-openai.xml.tftpl (the private entrance only, ADR-050)", "1": "fragments/aiplz-validate-token.xml",
           "2": "callers-registry.xml.tftpl + app-fragment.xml.tftpl (one app-<app> each, with its key binding)",
           "3": "app-fragment.xml.tftpl (inside app-<app>)", "PII": "fragments/aiplz-pii-anonymize.xml.tftpl",
           "4": "fragments/aiplz-content-safety.xml.tftpl", "Restore": "fragments/aiplz-pii-restore.xml.tftpl",
           "5": "api-azure-openai.xml.tftpl: the gateway key removed, then set-backend-service foundry-openai (credentials: stacks/apis)",
           "6": "the backend foundry-openai (modules/apim-backend)", "7": "fragments/aiplz-token-metrics.xml",
           "8": "fragments/aiplz-strip-headers.xml + fragments/aiplz-errors.xml"}


def _key_row(d, id_, x, y, w, h, label, val, small, props):
    """APIM's own key check: a row with three lines (d.row draws two), above the inbound policies."""
    d.box[id_] = (x, y, w, h)
    d.raw(f'<g {D._attrs(id_, label, "Gateway check", props, "node")}>'
          f'<rect class="tile" x="{x}" y="{y}" width="{w}" height="{h}" rx="4"/>'
          f'<use href="#i-{ROW_ICON["Key"]}" x="{x + 5}" y="{y + (h - 20) / 2}" width="20" height="20"/>'
          f'<text class="t-label" x="{x + 30}" y="{y + 16}">{E(label)}</text>'
          f'<text class="t-val" x="{x + 30}" y="{y + 31}">{E(val)}</text>'
          f'<text class="t-small" x="{x + 30}" y="{y + 46}">{E(small)}</text></g>')


def p05():
    r = RES["dev"]
    pe_apim, pe_aif = r["pe"]
    hs = _sn("dev", "hub")
    d = D(1800, 1098)
    d.text(516, 16, "Inside the gateway · dev shown · prod is built the same way (its own ranges: page 04)", "t-cap")

    # ---------------------------------------------------------------- the two credentials' sources + onboarding
    d.node("entra", 30, 24, "entra", "Entra ID · the lab's tenant", val="audience api://app-aigw-dev", w=210,
           props=[("Issues", "tokens for api://app-aigw-dev to each agent's managed identity"), ("App registration", r["entra_app"]),
                  ("Secrets", "none"), ("Also", "APIM's own managed identity token for Cognitive Services; the agent's token for Key Vault")])
    d.node("kv", 254, 24, "keyvault", "Key Vault · landing zone sta", val=r["key_vault"], sub="secret aiplz-gateway-key-staff-assistant",
           w=250, kind="Key Vault",
           props=[("Name", r["key_vault"]), ("Secret", "aiplz-gateway-key-staff-assistant: the staff assistant's gateway key, the primary "
                                                       "key of its APIM subscription aiplz-staff-assistant"),
                  ("Written by", "the agent's onboarding state (aiplz-gateway-config) over the ARM management plane, the value in a "
                                 "write-only body: the key is never in Terraform state, plan, outputs or pipeline logs"),
                  ("Read by", f"the app's own identity at run time (Key Vault Secrets User on this secret only), through "
                              f"{r['key_vault_pe']} in the landing zone's snet-pe"),
                  ("Network", "public network access off, RBAC only, purge protection on; privatelink.vaultcore.azure.net (page 04)"),
                  ("Rotation", "a new key every 60 days, or now by raising key_generation; the secret expires 90 days after"),
                  ("Not yet confirmed on a deployment", "the management-plane write to a vault with public access off"),
                  ("Decision", "ADR-053 (one vault per landing zone: page 07)")])
    d.row("yaml", 826, 52, "yaml", "onboarding/dev/staff-assistant.yaml", val="callers · 5,000 tokens/min · 500,000/month", w=304,
          kind="Onboarding file",
          props=[("Repo", "aiplz-gateway-config"), ("Callers", f"{r['app_identity']} (object ID)"), ("Landing zone", "sta (its own file attaches the network)"),
                 ("Models", "gpt-5-mini, text-embedding-3-small"),
                 ("Limits", "tokens_per_minute 5000 · tokens_per_month 500000"), ("Content safety", "prompt_shields: true"),
                 ("Data protection", "data_classification confidential → pii_mode anonymize (its default) · extra_categories [] · "
                                     "log_content true (ADR-048)"),
                 ("Gateway key", "key_generation (optional, default 1): raise it to replace the key now; keys also roll every 60 days (ADR-053)"),
                 ("Applied by", "aiplz-gateway-config-cd (page 08): one Terraform state per agent (stacks/onboarding)"),
                 ("Template", "onboarding/examples/staff-assistant.yaml; checked against onboarding/schema.json in CI")])

    # ---------------------------------------------------------------- callers
    d.container("callers", 20, 110, 280, 390, "plain", "Callers", icon="user",
                props=[("Allowed", "onboarded identities with their own gateway key: container agents from a landing zone VNet "
                                   "(/openai), Foundry projects from Microsoft's managed agent inference plane (/foundry/openai)"),
                       ("Denied", "everyone else")])
    d.node("c-app", 32, 140, "containerapps", "Staff assistant", val=r["app"], sub=f"{r['app_identity']} · onboarded", w=256,
           props=[("Container App", r["app"]), ("Identity", r["app_identity"]), ("Token audience", "api://app-aigw-dev"),
                  ("Gateway key", f"read at run time from {r['key_vault']} (GATEWAY_KEY_SECRET_URI), kept in memory, sent as header api-key"),
                  ("After a rotation", "one 401 subscription_key_invalid, then it reads the secret again and retries: no restart"),
                  ("Onboarded by", "onboarding/dev/staff-assistant.yaml"), ("Calls", "gpt-5-mini chat, text-embedding-3-small embeddings")])
    d.node("c-inet", 32, 230, "internet", "Internet · Foundry agents", val="e.g. a hosted agent, Foundry", sub="no key → 401 · Foundry: token + key",
           w=256,
           props=[("Who", "anything outside the VNets, including Microsoft's managed agent inference plane"),
                  ("Public network access", "on next to the private endpoint, for the Foundry entrance (foundry_agents_enabled, dev and prod, T9)"),
                  ("Without a key", "401 subscription_key_missing on both entrances, before any policy (T2, as lab-up runs it)"),
                  ("/openai with a key", "403 private_access_only before the token is read (step 0)"),
                  ("/foundry/openai", "an onboarded Foundry project (kind foundry-project): its identity's token for api://app-aigw-<env> and its "
                                      "own gateway key, sent by the project's connection aiplz-gateway; then the same pipeline (ADR-050, ADR-053)"),
                  ("Tests", "T2 (from the internet), T12 (a Foundry prompt agent)")])
    d.node("c-other", 32, 320, "uami", "Probe identity (not onboarded)", val=r["probe_identity"], sub="valid token, not in the allow-list", w=256,
           props=[("Who", f"{r['probe_identity']}: the smoke-test job's second identity, in no onboarding file"),
                  ("Token", "a valid Entra token for api://app-aigw-dev"),
                  ("Key", "the staff assistant's gateway key: it passes APIM's key check, but a key lends nothing to another identity"),
                  ("Expected", "403 caller_not_onboarded"), ("Test", "T4")])
    d.node("c-job", 32, 410, "test", "Smoke-test job", val=r["test_job"], sub="python -m smoke · T1, T3–T6, T8, T11, T14", w=256,
           props=[("Job", r["test_job"]), ("Runs in", "snet-aca of the landing zone VNet"),
                  ("Identities", f"{r['app_identity']} (T1, T3, T5, T6, T11, T14) and {r['probe_identity']} (T4)"),
                  ("Gateway key", "read once from the staff assistant's Key Vault secret with the app's identity; never in the report"),
                  ("Tests", "DNS check · T3 key, no token · T14 token, no key · T1 chat + embeddings · T11 synthetic personal data, "
                            "restored · app check · T4 probe · T6 two injection samples · T8 direct to Foundry · T5 over the limit (last)"),
                  ("Code", "agent-staff-assistant agents/staff-assistant/smoke")])

    # ---------------------------------------------------------------- APIM, its key check and its policy pipeline
    d.container("apim", 410, 120, 795, 706, "zone", r["apim"], icon="apim",
                val=f"Standard v2 · in: private endpoint {_pe_x('dev')} · out: VNet integration (snet-apim-out)",
                sub=f"APIs {GATEWAY_APIS[0][1]} (private) and {GATEWAY_APIS[1][1]} (Foundry) · each call: token + gateway key (ADR-053)",
                props=[("Name", r["apim"]), ("SKU", r["apim_sku"]), ("Network", r["apim_mode"]), ("Host name", r["apim_host"]),
                       ("Gateway address", f"{_pe_x('dev')} ({pe_apim} in hub snet-pe, assigned at deploy)"),
                       ("APIs", f"{GATEWAY_APIS[0][0]} {GATEWAY_APIS[0][1]} (apps, private sources only) · {GATEWAY_APIS[1][0]} "
                                f"{GATEWAY_APIS[1][1]} (Foundry prompt agents: the project's identity and its gateway key; same template "
                                f"and fragments, ADR-050)"),
                       ("Keys", "both APIs require a subscription key (header or query api-key); one product and subscription per "
                                "onboarded agent; the built-in all-access subscription is suspended (ADR-053)"),
                       ("System identity", RUNTIME_IDS[0][1]),
                       ("Operations", "POST /deployments/{deployment-id}/chat/completions and …/embeddings (2024-10-21 subset); anything else 404"),
                       ("Diagnostics", "App Insights (token metrics with metrics enabled; masked content traces at verbosity information; "
                                       "W3C correlation; the api-key header and query parameter masked) + Log Analytics (GatewayLogs only); "
                                       "no raw bodies (body_bytes = 0)"),
                       ("Repo", "aiplz-gateway-config: stacks/apis (APIs, backends, shared fragments, product links) + stacks/onboarding "
                                "(app-<app>, product, subscription and key per agent)")])
    _key_row(d, "rKey", 422, KEY_Y, 720, KEY_H, "Key · APIM's own key check", POLICY_SHORT["Key"],
             "staff assistant: product and subscription aiplz-staff-assistant, linked to /openai only",
             [("Check", "APIM's own, before any policy: both APIs require a subscription key (subscription_required), in the header "
                        "or the query parameter api-key"),
              ("Accepts", "the key of a product linked to this API: one product per onboarded agent, aiplz-<app>, linked to the API "
                          "of its kind only, so a key opens one entrance"),
              ("Fails with", ROW_FAIL_ALL["Key"]),
              ("Reshaped by", "the aiplz-errors fragment in on-error (LastError source authorization, reason SubscriptionKeyNotFound "
                              "or SubscriptionKeyInvalid)"),
              ("Then", "the API policy records the key's subscription and product (aiplz-subscription, aiplz-product), never the key"),
              ("All-access key", "APIM's built-in all-access subscription is suspended by stacks/apis"),
              ("Source", ROW_SRC["Key"]),
              ("Proven by", "T14 (a token, no key) and T2 (from the internet, no key)"),
              ("Not yet confirmed on a deployment", "key refusals reach on-error"),
              ("Decision", "ADR-053")])
    d.container("sec-in", 422, 242, 720, 316, "plain", "Inbound — in order; the first failure ends the request", icon="policy",
                props=[("Section", "inbound"), ("Order", "0 (/openai only), 1 → 3, the PII step, 4 → 5"),
                       ("On failure", "the request never reaches the model")])
    d.container("sec-be", 422, 570, 720, 76, "plain", "Backend", icon="foundry", props=[("Section", "backend"), ("Target", "Foundry over its private endpoint")])
    d.container("sec-out", 422, 658, 720, 156, "plain", "Response — on the way back", icon="appinsights",
                props=[("Section", "outbound / on-error"),
                       ("Logged", "token counts, status and the masked completion trace; never a raw body or a key")])
    for step, name, what in POLICY:
        if step not in ROW_Y:
            continue  # the key check is drawn above (_key_row)
        fail = ROW_FAIL.get(step)
        pr = [("Policy", name), ("Does", what), ("Source", "policies/" + ROW_SRC[step] if not ROW_SRC[step].startswith("the ") else ROW_SRC[step])]
        if step in ROW_FAIL_ALL:
            pr.append(("Fails with", ROW_FAIL_ALL[step]))
        if fail:
            pr.append(("Proven by", fail[1]))
        if step == "0":
            pr.append(("Entrance", "/openai only; the Foundry entrance has no source rule (ADR-050)"))
        if step == "2":
            pr.append(("Key binding", "after the caller match, the key's subscription (aiplz-subscription) must be the app's own, "
                                      "aiplz-<app>: else 403 subscription_mismatch. No live test (it needs two agents' keys): the "
                                      "offline policy harness and the golden files cover it (ADR-053)"))
        if step in ("PII", "Restore"):
            pr += [("Proven by", "T11 (restored in the answer; placeholders only in the traces)"), ("Decision", "ADR-048")]
        if step in ("2", "3", "PII"):
            pr.append(("Values from", "onboarding/<env>/<app>.yaml (page 08)" + (": data_protection" if step == "PII" else "")))
        if step == "5":
            pr += [("Key removed", "set-header and set-query-parameter api-key, exists-action delete: APIM would otherwise pass "
                                   "the key on to the backend"), ("Roles", RUNTIME_IDS[0][1])]
        if step == "7":
            pr += [("Note", "included at the end of inbound; emits once the response's token counts are known"), ("Proven by", "T7")]
        d.row(f"r{step}", 434, ROW_Y[step], ROW_ICON[step], f"{step} · {name}", val=POLICY_SHORT[step], w=696, kind="Policy", props=pr)

    # ---------------------------------------------------------------- backends
    d.node("pe", 1240, 548, "pep", pe_aif, sub=f"{_x(hs['snet-pe'][0])} · snet-pe", w=150,
           props=[("Name", pe_aif), ("Subnet", f"snet-pe {hs['snet-pe'][0]} (hub)"), ("Target", r["foundry"]),
                  ("Reached from", f"APIM's VNet integration in snet-apim-out {hs['snet-apim-out'][0]}"),
                  ("Resolved through", "privatelink.cognitiveservices.azure.com (hub only)")])
    d.container("foundry", 1420, 412, 360, 250, "plain", r["foundry"], icon="foundry", val="Foundry account (AIServices)",
                sub="public network access off",
                props=[("Name", r["foundry"]), ("Kind", "AIServices"), ("Public network access", "Disabled"), ("Reached by", "APIM only, over " + pe_aif),
                       ("Keys", "local auth off; Azure Policy denies AI Services keys (ADR-036)"),
                       ("Serves", "the models, Content Safety and Azure AI Language (PII detection)"),
                       ("APIM's roles", RUNTIME_IDS[0][1]), ("Decision", "ADR-009 (models), ADR-018 (content safety)")])
    m_chat, m_emb = r["models"]
    d.row("m-chat", 1432, 474, "model", m_chat[0], val=f"{m_chat[3]} · {m_chat[1]} · {m_chat[2]}K TPM (dev)", w=336, kind="Model deployment",
          props=[("Deployment", m_chat[0]), ("Type", m_chat[1]), ("Capacity", f"{m_chat[2]}K TPM (prod {RES['prod']['models'][0][2]}K)"),
                 ("Used for", "the staff assistant's answers"), ("Path", f"/openai/deployments/{m_chat[0]}/chat/completions")])
    d.row("m-emb", 1432, 514, "model", m_emb[0], val=f"{m_emb[3]} · {m_emb[1]} · {m_emb[2]}K TPM", w=336, kind="Model deployment",
          props=[("Deployment", m_emb[0]), ("Type", m_emb[1]), ("Capacity", f"{m_emb[2]}K TPM (prod {RES['prod']['models'][1][2]}K)"),
                 ("Used for", "ranking the 12 policy snippets"), ("Path", f"/openai/deployments/{m_emb[0]}/embeddings")])
    d.row("m-lang", 1432, 554, "language", "Language PII detection (same account)", val="analyze-text · PiiEntityRecognition", w=336,
          kind="Capability",
          props=[("Called by", "the PII step (aiplz-pii-anonymize): one call per chat or embeddings request"),
                 ("Endpoint", "<account>.cognitiveservices.azure.com/" + PII["api"]),
                 ("Categories", ", ".join(PII["default_categories"]) + "; Age and Date per app; confidence at least " + PII["confidence"]),
                 ("Size", PII["documents"] + "; more text → 413"),
                 ("Auth", "APIM's managed identity: Cognitive Services User, which content safety already needs (no new role)"),
                 ("Not yet confirmed on a deployment", "analyze-text answers APIM's identity over the private endpoint (T11)"),
                 ("Decision", "ADR-048")])
    d.row("m-cs", 1432, 594, "safety", "Content Safety (same account)", val="Prompt Shields + harm categories", w=336, kind="Capability",
          props=[("Called by", "policy 4, llm-content-safety, through the backend foundry-content-safety"),
                 ("Checks", "Prompt Shields (shield-prompt) and Hate, SelfHarm, Sexual, Violence blocked from severity 4"),
                 ("Completions", "not checked (enforce-on-completions false)"),
                 ("Auth", "APIM's managed identity (Cognitive Services User)"), ("Decision", "ADR-018")])

    d.node("appi", 1240, 746, "appinsights", "App Insights", val=r["appi"], sub="token metrics · masked traces", w=250,
           props=[("Name", r["appi"]), ("Receives", "customMetrics from llm-emit-token-metric; traces from the PII step and the restore "
                                                    "(source aiplz-content: masked prompt and completion)"),
                  ("Dimensions", "app, model, env, entrance"), ("Raw bodies", "never logged (body_bytes = 0)"),
                  ("Gateway key", "never logged: the diagnostics mask the api-key header and query parameter (ADR-053)"),
                  ("Proven by", "T7 (tokens), T11 (placeholders only in the traces)"), ("Decisions", "ADR-017, ADR-048, ADR-049")])
    d.node("law", 1530, 746, "loganalytics", "Log Analytics", val=r["law"], sub="GatewayLogs · no bodies", w=250,
           props=[("Name", r["law"]), ("Receives", "APIM GatewayLogs (diagnostic setting, resource-specific tables) and AllMetrics"),
                  ("Not sent", "GatewayLlmLogs (LLM message logging): it could hold the original text (ADR-040)"),
                  ("Also holds", "App Insights' data: App Insights is workspace-based"), ("Resource group", r["rg_mon"])])

    # ---------------------------------------------------------------- tier panel and the two-credentials note
    ph = _sn("prod", "hub")
    d.container("tiers", 20, 862, 700, 216, "plain", "Dev and prod gateway", icon="apim",
                props=[("Same in both", f"{r['apim_sku']} · {r['apim_mode']}"), ("Cost", f"{r['apim_cost']}, each, while up"),
                       ("Uptime", r["uptime"]), ("Create time", r["apim_create"]),
                       ("dev", f"hub {NET['dev']['hub']['cidr']} · snet-pe {hs['snet-pe'][0]} · snet-apim-out {hs['snet-apim-out'][0]}"),
                       ("prod", f"hub {NET['prod']['hub']['cidr']} · snet-pe {ph['snet-pe'][0]} · snet-apim-out {ph['snet-apim-out'][0]}"),
                       ("Two passes", "an existence probe: a new gateway is created open; an existing one keeps public access on "
                                      "for the Foundry entrance where foundry_agents_enabled (dev and prod), else it is closed (ADR-035, ADR-050)"),
                       ("Decisions", "ADR-004 (same code), ADR-005 (tier), ADR-006 (private gateway), ADR-035 (two passes)")])
    d.lines(36, 906, ["Same in both: Standard v2, 1 unit, 99.95% SLA · private endpoint in, VNet integration out ·",
                      "public only for /foundry/openai after the 2nd apply · token-bucket limits · ≈ $0.96/hour while up"],
            "t-label", gap=15)
    d.text(36, 948, "What differs", "t-cap")
    d.text(180, 948, "dev", "t-cap")
    d.text(420, 948, "prod", "t-cap")
    tier_rows = [("Hub VNet", NET["dev"]["hub"]["cidr"], NET["prod"]["hub"]["cidr"]),
                 ("snet-pe (in)", hs["snet-pe"][0], ph["snet-pe"][0]),
                 ("snet-apim-out", hs["snet-apim-out"][0], ph["snet-apim-out"][0]),
                 ("Model capacity", f"{RES['dev']['models'][0][2]}K TPM per model", f"{RES['prod']['models'][0][2]}K TPM per model"),
                 ("Approvals", "none: applies on merge", "each stage waits for approvers"),
                 ("Entra resource app", RES["dev"]["entra_app"], RES["prod"]["entra_app"])]
    for i, (k, a, b) in enumerate(tier_rows):
        y = 968 + i * 18
        d.text(36, y, k, "t-label", weight="600")
        d.text(180, y, a, "t-label")
        d.text(420, y, b, "t-label")

    d.container("creds", 740, 862, 465, 216, "note", "Two credentials, one caller (ADR-053)", icon="lock",
                props=[("Decision", "ADR-053, on top of ADR-008"),
                       ("Token (staff badge)", "who calls: the managed identity's Entra token for api://app-aigw-<env>; its object ID "
                                               "must be in the caller registry"),
                       ("Gateway key (door code)", "which door: the primary key of the caller's own APIM subscription aiplz-<app>, "
                                                   "header or query api-key"),
                       ("Key binding", "the key's subscription must be the caller's own, else 403 subscription_mismatch"),
                       ("Where the key lives", "container agents: the landing zone's Key Vault, read at run time; Foundry projects: "
                                               "their gateway connection aiplz-gateway"),
                       ("Rotation", "a new key every 60 days or when key_generation rises; the secret expires 90 days later"),
                       ("Towards Azure", "still keyless: identities get tokens; Foundry's local auth is off and Azure Policy denies "
                                         "AI Services keys (ADR-036)"),
                       ("Gateway → model", "APIM's own token (system identity); the caller's token and key are deleted before the "
                                           "backend call")])
    d.lines(752, 906, ["Token = staff badge (who you are) · key = door code (which door).",
                       "① Token for api://app-aigw-dev from the app's managed identity.",
                       "② Its gateway key from its Key Vault secret, read with that identity.",
                       "③ APIM checks the key, then the token, the registry and the binding.",
                       "④ Token and key deleted; APIM calls Foundry with its own identity.",
                       "Either one alone is refused (401: T3, T14); another app's key gets 403.",
                       "Towards Azure it stays keyless: no model keys, no client secrets.",
                       "No key in Terraform state; a new one every 60 days."], "t-small", gap=16)

    # ---------------------------------------------------------------- flows
    d.flow("tok", [(200, 140), (200, 86)], "id", both=True, speed=40,
           props=[("From", r["app_identity"]), ("To", "Entra ID"), ("Token", "audience api://app-aigw-dev, from the managed identity endpoint")])
    d.flow("key", [(270, 140), (270, 98)], "id", both=True, speed=40,
           props=[("From", r["app_identity"]), ("To", f"{r['key_vault']} (its private endpoint {r['key_vault_pe']})"),
                  ("Reads", "secret aiplz-gateway-key-staff-assistant with a token for https://vault.azure.net, at run time; kept in memory"),
                  ("Again", "after a 401 subscription_key_invalid (the key was rotated): once, then the call is retried")])
    d.flow("req-in", [(288, 186), (422, 186)], "data", speed=80,
           props=[("Request", f"POST https://{r['apim_host']}/openai/deployments/gpt-5-mini/chat/completions"),
                  ("Headers", "Authorization: Bearer <token> · api-key: <gateway key>"),
                  ("Path", f"inside the VNet: app → peering → {pe_apim} (hub snet-pe)")])
    d.flow("req-pipe", [(1130, 322), (1172, 322), (1172, 562), (1240, 562)], "data", speed=80,
           props=[("Through", "the key check, then policies 0 → 6"), ("Backend", "foundry-openai: <Foundry endpoint>/openai, TLS chain and name validated"),
                  ("Leaves through", "VNet integration (snet-apim-out)"), ("Then", f"forward to the Foundry private endpoint {pe_aif}")])
    d.flow("req-model", [(1390, 562), (1410, 562), (1410, 491), (1432, 491)], "data", speed=60,
           props=[("To", "gpt-5-mini (chat)"), ("Auth", "APIM's managed identity token (the app's token and key were deleted)"),
                  ("Carries", "the masked request: placeholders, never the personal values")])
    d.flow("req-emb", [(1390, 562), (1410, 562), (1410, 531), (1432, 531)], "data", speed=60,
           props=[("To", "text-embedding-3-small (embeddings)"), ("Auth", "APIM's managed identity token")])
    d.flow("pii-call", [(1130, 446), (1195, 446), (1195, 579), (1240, 579)], "data", speed=70,
           props=[("From", "the PII step (aiplz-pii-anonymize): send-request with APIM's managed identity"),
                  ("To", "Azure AI Language on the same Foundry account, through its private endpoint"),
                  ("Sends", "the message text only, in at most 5 documents; loggingOptOut true"), ("Timeout", "10 s; no answer → 503")])
    d.flow("lang-pe", [(1390, 579), (1418, 579), (1418, 571), (1432, 571)], "data", speed=50,
           props=[("From", pe_aif), ("To", "Language PII detection"), ("Auth", "APIM's managed identity")])
    d.flow("cs-call", [(1130, 491), (1215, 491), (1215, 596), (1240, 596)], "data", speed=70,
           props=[("From", "policy 4 llm-content-safety"), ("Backend", "foundry-content-safety (no circuit breaker)"),
                  ("To", "the private endpoint of the same Foundry account"), ("Checks", "the masked text, before the model is called")])
    d.flow("cs-pe", [(1390, 596), (1400, 596), (1400, 611), (1432, 611)], "data", speed=50,
           props=[("From", pe_aif), ("To", "Content Safety (Prompt Shields + harm categories)"), ("Auth", "APIM's managed identity")])
    d.flow("cfg-key", [(826, 80), (504, 80)], "mgmt", speed=50,
           props=[("From", "onboarding/dev/staff-assistant.yaml"), ("To", f"{r['key_vault']}: secret aiplz-gateway-key-staff-assistant"),
                  ("By", "aiplz-gateway-config-cd: the agent's onboarding state reads the key (ephemeral listSecrets) and writes it over "
                         "the ARM management plane, so it never enters Terraform state"),
                  ("Also", "Key Vault Secrets User on that secret for the app's identity"), ("Rotation", "every 60 days or on key_generation")])
    d.flow("cfg-product", [(1130, 69), (1150, 69), (1150, 204), (1142, 204)], "mgmt", speed=50,
           props=[("From", "onboarding/dev/staff-assistant.yaml"),
                  ("To", "the key check: product aiplz-staff-assistant and its subscription (whose primary key is the gateway key)"),
                  ("By", "aiplz-gateway-config-cd: stacks/onboarding creates them, stacks/apis links the product to azure-openai only")])
    d.flow("cfg-allow", [(1130, 69), (1150, 69), (1150, 371), (1130, 371)], "mgmt", speed=50,
           props=[("From", "onboarding/dev/staff-assistant.yaml"), ("To", "policy 2: the fragment app-staff-assistant (its oid list and its key binding)"),
                  ("By", "aiplz-gateway-config-cd: stacks/onboarding writes the fragment, stacks/apis includes it")])
    d.flow("cfg-limit", [(1130, 69), (1150, 69), (1150, 411), (1130, 411)], "mgmt", speed=50,
           props=[("From", "onboarding/dev/staff-assistant.yaml"), ("To", "policy 3: llm-token-limit in app-staff-assistant (5000/min, 500000/month)"),
                  ("By", "aiplz-gateway-config-cd")])
    d.flow("metrics", [(1130, 707), (1300, 707), (1300, 746)], "log", speed=50,
           props=[("From", "policy 7 llm-emit-token-metric (namespace aiplz)"), ("Metrics", "Prompt Tokens, Completion Tokens, Total Tokens"),
                  ("Dimensions", "app, model, env, entrance"), ("Kept because", "metrics are enabled on the App Insights diagnostics")])
    d.flow("logs", [(1190, 826), (1190, 838), (1655, 838), (1655, 820)], "log", speed=50,
           props=[("From", "the APIM diagnostic setting (GatewayLogs only)"), ("To", r["law"]), ("Contains", "status, latency, errors — no bodies")])
    d.flow("pii-trace", [(1130, 460), (1160, 460), (1160, 794), (1240, 794)], "log", speed=50,
           props=[("From", "the PII step: trace policy, source aiplz-content, direction prompt"),
                  ("Holds", "the masked prompt, e.g. “" + PII_EXAMPLE["masked"] + "” (or sizes only: log_content false, mode off)"),
                  ("Metadata", "app, model, deployment, operation, data_classification, pii_mode, entity_counts, content"), ("Never", "an original value or the map")])
    d.flow("res-trace", [(1130, 747), (1185, 747), (1185, 772), (1240, 772)], "log", speed=50,
           props=[("From", "aiplz-pii-restore: trace policy, source aiplz-content, direction completion"),
                  ("Holds", "the completion as the model wrote it, placeholders included, written before the restore"),
                  ("Then", "the restore puts the values back for the app only")])

    # Refusals. Lanes are ordered so the lines cross as little as possible: the two "no key" refusals end at the key check.
    deny = [("deny-inet", "T2", "c-inet", [(288, 240), (306, 240), (306, 204), (422, 204)], 364, 200),
            ("deny-key", "T14", "c-job", [(288, 420), (318, 420), (318, 222), (422, 222)], 370, 218),
            ("deny-401", "T3", "c-job", [(288, 432), (330, 432), (330, 331), (434, 331)], 382, 326),
            ("deny-403", "T4", "c-other", [(288, 371), (434, 371)], 362, 366),
            ("deny-429", "T5", "c-job", [(288, 444), (342, 444), (342, 411), (434, 411)], 388, 406),
            ("deny-cs", "T6", "c-job", [(288, 474), (354, 474), (354, 491), (434, 491)], 394, 486)]
    for fid, tid, _, pts, lx, ly in deny:
        t = _test(tid)
        d.flow(fid, pts, "blocked", static=True, label=f"{DENY[tid]} · {tid}", lx=lx, ly=ly,
               props=[("Test", f"{tid} — {t[1]}"), ("How", t[2]), ("Expected", t[3]), ("Proves", t[4])])

    # ---------------------------------------------------------------- callouts (each shown by its step; none share a place)
    d.callout("c1", 516, 30, 300, 1, ["Token from Entra ID, key from Key Vault:", "the call carries both (api-key header)"], kind="data")
    d.callout("c2", 1222, 230, 340, 2, ["Checks pass: source, token, registry, binding,", "limit, personal data masked, prompt safe"], kind="data")
    d.callout("cPII", 1420, 672, 360, "P", ["Jordan Avery → [[PERSON_1]], 4471923 → [[MRN_1]]",
                                           "555-0142 → [[PHONE_1]]: the model and the traces see",
                                           "placeholders; the map stays in this request; the",
                                           "answer is restored on the way out (T11)"], kind="data")
    d.callout("c3", 1430, 368, 320, 3, ["Key removed; APIM's own identity → private", "endpoint → gpt-5-mini, and back the same way"], kind="data")
    side = [("cBind", "✕", ["Binding: the key must be the caller's own", "app-<app>, right after the caller match:",
                            "another app's key → 403 subscription_mismatch"]),
            ("cT14", "✕", ["401 subscription_key_missing: no key (T14)", "401 unauthorized: a key but no token (T3)"]),
            ("cT4", "✕", ["403 caller_not_onboarded", "the probe's token with the app's key (T4)"]),
            ("cT5", "✕", ["429 token_limit + Retry-After", "the app used its tokens for this minute (T5)"]),
            ("cT6", "✕", ["403 content_blocked", "Prompt Shields flagged an injection (T6)"]),
            ("cT2", "✕", ["No key: 401 subscription_key_missing", "with the app's key: /openai 403 private_access_only,",
                          "/foundry/openai 401 subscription_key_invalid (T2)"])]
    y = 508
    for cid, pin, lines in side:
        d.callout(cid, 30, y, 345, pin, lines, kind="warn")
        y += 10 + 13 * len(lines) + 8
    d.callout("cT7", 1240, 844, 300, "7", ["Token counts per app, model and env", "in App Insights within ≈ 5 min (T7)"], kind="data")

    steps = [
        {"title": "Token, key and call",
         "text": "① The staff assistant asks its managed identity for a token with audience api://app-aigw-dev. With the same "
                 f"identity it reads its gateway key from its landing zone's Key Vault ({r['key_vault']}, secret "
                 "aiplz-gateway-key-staff-assistant, through the vault's private endpoint) and keeps it in memory only. It calls "
                 f"https://{r['apim_host']}/openai/deployments/gpt-5-mini/chat/completions with both, Authorization: Bearer "
                 "<token> and api-key: <key>, from inside the VNet through the gateway's private endpoint (page 04). Before any "
                 "policy runs, APIM checks the key: it must belong to a product linked to this API. The API publishes only this "
                 "operation and embeddings (ADR-039): any other path answers 404 before a policy runs.",
         "focus": ["c-app", "entra", "kv", "rKey", "c1"], "flows": ["tok", "key", "req-in"]},
        {"title": "Two credentials, one caller",
         "text": "The token is the staff badge: it says who you are. The gateway key is the door code: it says which door is "
                 "yours. The guard opens only when both are valid and belong to the same person. Onboarding gives each agent "
                 "its own APIM product and subscription, aiplz-staff-assistant, linked to /openai only, and writes the key to "
                 "the agent's Key Vault secret, never to Terraform state. APIM checks the key first: none → 401 "
                 "subscription_key_missing; a wrong, rotated or other entrance's key → 401 subscription_key_invalid. Once the "
                 "token and the caller registry have named the app, its fragment checks that the key is the app's own: another "
                 "app's key → 403 subscription_mismatch. A key on its own says nothing about who calls, so it never replaces the "
                 "token (ADR-053).",
         "focus": ["rKey", "r2", "yaml", "kv", "creds", "cBind"], "flows": ["cfg-product", "cfg-key", "cfg-allow"],
         "link": "#keyless", "linkText": "Two credentials, in plain words ↓"},
        {"title": "Through the inbound checks",
         "text": "② On /openai, step 0 admits only calls through the private endpoint or from dev's address block (else 403 "
                 "private_access_only). Policy 1 checks the token (tenant, audience), keeps its object ID and deletes the token "
                 "and the api-key header, so neither can reach the model. Policy 2: the API policy includes one fragment per "
                 "onboarded app; the fragment whose object ID matches names the app (no match → 403 caller_not_onboarded) and "
                 "checks the key binding. Policy 3, inside that fragment: the model must be in the app's list, then "
                 "llm-token-limit counts its tokens per minute and per month. The PII step masks personal data (next step); "
                 "then policy 4 sends the masked prompt to Content Safety. Allow-list, models, limits and data protection "
                 "settings come from the app's onboarding file (page 08).",
         "focus": ["r0", "r1", "r2", "r3", "rPII", "r4", "yaml", "pe", "m-cs", "c2"], "flows": ["cfg-allow", "cfg-limit", "cs-call", "cs-pe"]},
        {"title": "Personal data masked, then restored",
         "text": "The PII step sends the message text to Azure AI Language on the same Foundry account (APIM's identity, the "
                 "same private endpoint) and looks for record numbers after “MRN”. Each value becomes a placeholder: in T11's "
                 f"prompt “{PII_EXAMPLE['prompt']}” becomes “{PII_EXAMPLE['masked']}”, and the map stays in this request only. "
                 "The masked prompt is traced to App Insights (source aiplz-content). On the way back the completion is traced "
                 "as the model wrote it, then aiplz-pii-restore puts the values back: the app gets them, no log does. If "
                 "Language cannot answer, the request is refused with 503 (fail closed). Every step of it: page 11.",
         "focus": ["rPII", "rRestore", "pe", "m-lang", "appi", "yaml", "cPII"], "flows": ["pii-call", "lang-pe", "pii-trace", "res-trace"]},
        {"title": "To the model, with APIM's own identity",
         "text": "③ Before the backend call the API policy deletes the api-key header and query parameter: APIM would otherwise "
                 "pass the key on. Policy 5 picks the backend foundry-openai, which carries managed identity credentials: APIM "
                 "fetches its own token for https://cognitiveservices.azure.com and sends it (the app's token is already gone). "
                 "Policy 6 forwards the call through APIM's VNet integration (snet-apim-out) to the Foundry private endpoint and "
                 "the gpt-5-mini (or text-embedding-3-small) deployment, carrying the masked text; a circuit breaker stops calls "
                 "for a minute after repeated 429 or 5xx answers. No key goes to the models: Foundry's keys are off (ADR-036). "
                 "The answer returns the same way.",
         "focus": ["r5", "r6", "pe", "m-chat", "m-emb", "c3"], "flows": ["req-pipe", "req-model", "req-emb"]},
        {"title": "No key or no token: 401 (T14, T3)",
         "text": "Each credential alone is refused. T14: the smoke-test job calls with the app's token but without its key; "
                 "APIM's own check refuses it before any policy, 401 subscription_key_missing. T3: the job sends the app's key "
                 "without a token; the key check passes, then validate-azure-ad-token stops it at step 1, 401 unauthorized.",
         "focus": ["c-job", "rKey", "r1", "cT14"], "flows": ["deny-key", "deny-401"]},
        {"title": "Not onboarded: 403 (T4)",
         "text": f"The job's second identity, {r['probe_identity']}, sends a valid token for the right audience together with "
                 "the staff assistant's key. The key passes APIM's check, but the probe's object ID is in no onboarding file, so "
                 "no app fragment matches: step 2 answers 403 caller_not_onboarded. A key lends nothing to another identity.",
         "focus": ["c-other", "r2", "cT4"], "flows": ["deny-403"]},
        {"title": "Over the limit: 429 (T5)",
         "text": "Last in the job, because it uses up the minute's budget: up to 30 long chat requests, more tokens per minute "
                 "than the app's limit (5,000 in dev). llm-token-limit (token-bucket counting, the same in dev and prod) answers "
                 "429 token_limit with a Retry-After header in whole seconds; the model is not called.",
         "focus": ["c-job", "r3", "cT5"], "flows": ["deny-429"]},
        {"title": "Unsafe prompt: 403 (T6)",
         "text": "The job sends two prompt-injection samples, a direct jailbreak and an injection hidden in a pasted e-mail. "
                 "Content Safety's Prompt Shields flag them and llm-content-safety answers 403 content_blocked before the model "
                 "sees them; a 403 that is an authorisation refusal does not count.",
         "focus": ["c-job", "r4", "m-cs", "cT6"], "flows": ["deny-cs", "cs-call", "cs-pe"]},
        {"title": "From the internet: no key, 401 (T2)",
         "text": "Both gateways keep public network access on next to their private endpoint, for the Foundry entrance (T9). "
                 "From the internet without a key, both entrances answer 401 subscription_key_missing, because APIM checks the "
                 "key first: that is how the lab-up pipeline runs T2, from a Microsoft-hosted agent. Run by hand with an agent's "
                 "key, /openai answers 403 private_access_only at step 0, before the token is read, and /foundry/openai answers "
                 "401 subscription_key_invalid: the app's key opens /openai only. /foundry/openai, the second API from the same "
                 "template, is for Foundry projects' prompt agents, which call from Microsoft's managed agent inference plane "
                 "with the project's identity and its own gateway key, sent by the project's connection (ADR-050, ADR-053, T12).",
         "focus": ["c-inet", "rKey", "r0", "cT2"], "flows": ["deny-inet"]},
        {"title": "Showback and logs (T7)",
         "text": "Policy 7 emits prompt, completion and total tokens with the dimensions app, model, env and entrance to App Insights "
                 "(the diagnostics have metrics enabled, and App Insights keeps custom metric dimensions); the gateway logs "
                 "(GatewayLogs only) go to Log Analytics. Neither holds a raw prompt or completion: the only message text the "
                 "gateway logs is the masked copy of the PII step. The diagnostics also mask the api-key header and query "
                 "parameter, so no gateway key is logged. T7 (scripts/t7_showback.py) finds the totals within about 5 minutes.",
         "focus": ["r7", "r8", "appi", "law", "cT7"], "flows": ["metrics", "logs"]},
        {"title": "Dev and prod",
         "text": "Same API, same policies, same tier and network: both gateways are APIM Standard v2 with a private endpoint in "
                 "and VNet integration out (≈ $0.96/hour while up, 99.95% SLA, created in minutes, run on demand). Each apply "
                 "first probes whether the gateway exists: a new one is created open, an existing one is closed, or kept open "
                 "where foundry_agents_enabled (ADR-035, ADR-050). "
                 "What differs: "
                 "the address ranges, model capacity (100K vs 300K TPM), approvals before prod stages, and the Entra resource "
                 "app (app-aigw-dev / app-aigw-prod).",
         "focus": ["tiers"]},
    ]

    learn = [
        f"What every request passes through inside the {term('AI gateway')}: APIM's own key check, eight policies and the "
        f"{term('PII')}/{term('PHI')} step with its {term('restore')}, in order, and where each can stop it ({adr(48)}, {adr(53)}).",
        f"How a caller is trusted: two credentials of one caller. Its {term('managed identity')} token ({term('audience')}, "
        f"{term('object ID (oid)')} allow-list, {adr(8)}) and its own {term('gateway key')}, the {term('subscription key')} of its "
        f"{term('APIM product')}, tied together by the {term('key binding')} ({adr(53)}).",
        f"Where the allow-list, the limits and the key come from: the onboarding file ({pg('08')}).",
        f"The refusals, their error codes ({adr(40)}) and the tests that prove them: {test_link('T14')}, {test_link('T3')}, "
        f"{test_link('T4')}, {test_link('T5')}, {test_link('T6')}, {test_link('T2')}; showback in {test_link('T7')}.",
        f"Why both environments run {term('APIM Standard v2')}, and how it compares with the tiers that sit inside a subnet ({adr(5)}).",
    ]
    notes = f"""<p>The gateway has two entrances with one policy pipeline: <code>/openai</code> for apps (private sources only) and
<code>/foundry/openai</code> for Foundry prompt agents ({adr(50)}). On both, a caller needs two credentials of its own: its
Entra token and its {term("gateway key")}, which APIM checks before any policy ({adr(53)}). Dev is drawn; prod is built the
same way, with its own ranges and model capacity ({pg("04")}). Hover a policy row for what it checks and how it fails.</p>
<ul><li>Red dashed lines are requests the gateway refuses.</li>
<li>Azure AI Language (personal data) and Content Safety are called before the model; token metrics and the restore after
the response.</li>
<li>The policy XML is in <code>aiplz-gateway-config/policies/</code>, rendered by Terraform and compared with golden
files offline ({adr(41)}). What only Azure can confirm is listed under the diagram.</li></ul>
{DENIED_LEGEND.format("Refused by the gateway (401 / 403 / 429)")}
{talk("In a hospital the gateway is the control point for AI use: who called, which model, how many tokens, and what was asked with every personal value masked — so its logs never hold PHI.",
      "Caller approval would move from an allow-list file to Entra app roles granted through access packages or PIM. The key per app stays, with alerts per caller on 401 subscription_key_invalid and 403 subscription_mismatch: a spike is a stale agent or a key used by someone else.",
      "A hospital would typically run Premium (classic or v2) with VNet injection, or Standard v2 with 2+ units spread across availability zones; the lab runs 1 unit per environment, on demand.",
      "Token limits per app turn a shared model quota into a fair, reportable budget per team (showback).")}
<p><b>Next:</b> {pg("06")} — the identities behind every arrow.</p>"""

    return page("05-ai-gateway.html", "AI gateway",
                "Inside API Management: who may call (an Entra token and the caller's own gateway key, bound together), the "
                "policy pipeline every request passes in order, personal data masked before the model and restored after it, "
                "the private path to the models and Content Safety with APIM's own identity, and the diagnostics that make usage "
                "visible per app. Walk-through: one good request and its two credentials, its personal data, the refusals, and "
                "the metrics.",
                d, steps, boxes=("zone",), flows=("data", "id", "mgmt", "log"), notes=notes,
                sources="Values: data.py (POLICY, ERRORS, PII, PII_EXAMPLE, GATEWAY_APIS, RES, RUNTIME_IDS, TESTS, ONBOARDING_YAML). Code: "
                        "aiplz-gateway-config policies/, stacks/apis, stacks/onboarding, modules/app-onboarding (gateway-key.tf), "
                        "modules/apim-api, modules/apim-backend; aiplz-platform modules/apim-gateway, modules/agent-landing-zone "
                        "(key-vault.tf); agent-staff-assistant staff_assistant/gateway.py and smoke/. "
                        "Policy patterns: Azure-Samples/AI-Gateway labs (token limit, token metrics, content safety, managed identity); "
                        "products and subscription keys: AI Citadel's access contracts.", learn=learn, below=_p05_below())


def _fig_two_credentials():
    """The two credentials in one small picture: badge and door code, the guard's three questions, then the models."""
    d = D(1100, 196)
    d.node("kp-badge", 20, 16, "entra", "Staff badge: Entra token", val="who you are", sub="audience api://app-aigw-<env>", w=230,
           props=[("Credential", "the managed identity's Entra token"), ("Says", "who calls: its object ID"),
                  ("Checked by", "policy 1 (validate-azure-ad-token) and policy 2 (the caller registry)")])
    d.node("kp-code", 20, 106, "keyvault", "Door code: gateway key", val="which door is yours", sub="header api-key · aiplz-<app>", w=230,
           props=[("Credential", "the primary key of the caller's own APIM subscription aiplz-<app>"),
                  ("Says", "which product, so which entrance: the API of the caller's kind only"),
                  ("Checked by", "APIM itself, before any policy, and the binding in app-<app>")])
    d.container("kp-guard", 330, 8, 480, 178, "plain", "The guard: API Management", icon="apim",
                props=[("Order", "the key first (APIM itself), then the token, the registry and the binding (policies)"),
                       ("Decision", "ADR-053")])
    d.row("kp-1", 342, 44, "lock", "1 · Is the code for this door?", val="else 401 subscription_key_missing or _invalid", w=456,
          kind="Question", props=[("Step", "APIM's own key check, before any policy")])
    d.row("kp-2", 342, 88, "entra", "2 · Is the badge valid, and onboarded?", val="else 401 unauthorized or 403 caller_not_onboarded",
          w=456, kind="Question", props=[("Steps", "policy 1 (token) and policy 2 (caller registry)")])
    d.row("kp-3", 342, 132, "group", "3 · Do badge and code belong to the same person?", val="else 403 subscription_mismatch", w=456,
          kind="Question", props=[("Step", "the key binding in app-<app>, right after the caller match")])
    d.node("kp-door", 880, 60, "foundry", "The models (Foundry)", val="APIM's own identity", sub="no caller token, no key", w=200,
           props=[("Auth", "APIM's system identity: its own token for Cognitive Services"),
                  ("Removed before", "the caller's token (policy 1) and its gateway key (header and query, before the backend)")])
    d.flow("kp-f1", [(250, 53), (330, 53)], "id", speed=50, props=[("Carries", "Authorization: Bearer <token>")])
    d.flow("kp-f2", [(250, 143), (330, 143)], "id", speed=50, props=[("Carries", "api-key: <gateway key>")])
    d.flow("kp-f3", [(810, 97), (880, 97)], "data", speed=60, props=[("Carries", "the masked request, with APIM's own token")])
    return figure(d, "Two credentials, one caller. The guard opens only when the door code (the gateway key) is for this door, the "
                     "badge (the Entra token) is valid and onboarded, and both belong to the same person. Then APIM calls the "
                     "models with its own identity: neither the caller's token nor its key goes further. Hover any box for its values.",
                  "Two credentials, one caller")


def _p05_below():
    r = RES["dev"]

    def proof(s_):
        if s_ in ROW_FAIL:
            return test_link(ROW_FAIL[s_][1])
        if s_ in ("PII", "Restore"):
            return test_link("T11")
        return test_link("T7") if s_ == "7" else (test_link("T1") if s_ == "6" else "—")

    pol = table(["#", "Policy", "What it does", "Fails with", "Proven by", "Source in <code>policies/</code>"],
                [[s_, f"<code>{E(n)}</code>", E(w), E(ROW_FAIL_ALL.get(s_, "—")), proof(s_),
                  f"<code>{E(ROW_SRC[s_])}</code>" if not ROW_SRC[s_].startswith("the ") else E(ROW_SRC[s_])]
                 for s_, n, w in POLICY])
    apis = table(["API", "Path", "Operations", "Who and how"], [[f"<code>{E(a)}</code>", f"<code>{E(p_)}</code>", E(o), E(b)] for a, p_, o, b in GATEWAY_APIS])
    ops = table(["Operation (2024-10-21 contract)", "Used for", "Policy 4 (content safety)"], [
        ["<code>POST /deployments/{deployment-id}/chat/completions</code>", "the staff assistant's answers (gpt-5-mini)", "yes"],
        ["<code>POST /deployments/{deployment-id}/embeddings</code>", "ranking the 12 policy snippets (text-embedding-3-small)", "no"],
    ])
    errors = table(["Status", "Code", "Message", "Raised by (step)", "Test"],
                   [[st, f"<code>{E(code)}</code>", E(msg), E(by), test_link(t) if t else "—"] for st, code, msg, by, t in ERRORS])
    verify = table(["Where (aiplz-gateway-config)", "What a deployment must confirm"],
                   [[f"<code>{E(w)}</code>" if "(" not in w else
                     f"<code>{E(w.split(' (')[0])}</code> ({adr(int(w.split('ADR-')[1].rstrip(')')))})", what]
                    for w, what in POLICY_VERIFY])
    xml_key = cmd("""<set-variable name="aiplz-subscription" value="@{
    var id = context.Subscription == null ? "" : (context.Subscription.Id ?? "");
    return id.Substring(id.LastIndexOf('/') + 1);
}" />
...
<!-- The gateway key stays at the gateway: APIM passes it to the backend by default (ADR-053). -->
<set-header name="api-key" exists-action="delete" />
<set-query-parameter name="api-key" exists-action="delete" />
<set-variable name="aiplz-stage" value="backend" />""",
                  "api-azure-openai.xml.tftpl: the key's subscription recorded, and the key removed before the backend (excerpt, key header api-key)")
    xml_token = cmd("""<fragment>
    <set-variable name="aiplz-stage" value="authentication" />
    <validate-azure-ad-token tenant-id="{{aiplz-tenant-id}}" header-name="Authorization" failed-validation-httpcode="401" failed-validation-error-message="A valid Entra token for this gateway is required." output-token-variable-name="aiplz-jwt">
        <audiences>
            <audience>{{aiplz-gateway-app-client-id}}</audience>
            <audience>{{aiplz-gateway-audience}}</audience>
        </audiences>
    </validate-azure-ad-token>
    <set-variable name="caller-oid" value="@(((Jwt)context.Variables["aiplz-jwt"]).Claims.GetValueOrDefault("oid", ""))" />
    <set-header name="api-key" exists-action="delete" />
    <set-header name="Authorization" exists-action="delete" />
</fragment>""", "aiplz-gateway-config/policies/fragments/aiplz-validate-token.xml (policy 1, comments left out)")
    xml_bind = cmd("""<choose>
    <when condition="@(context.Variables.GetValueOrDefault<string>("aiplz-subscription", "") != "aiplz-staff-assistant")">
        <return-response>
            <set-status code="403" reason="Forbidden" />
            <set-header name="Content-Type" exists-action="override">
                <value>application/json</value>
            </set-header>
            <set-body>{"error": {"code": "subscription_mismatch", "message": "This gateway key belongs to another app."}}</set-body>
        </return-response>
    </when>
</choose>""", "app-staff-assistant, rendered from policies/app-fragment.xml.tftpl: the key binding, right after the caller match "
              "(excerpt, from the golden file)")
    xml_limit = cmd("""<set-variable name="aiplz-stage" value="token-limit" />
<llm-token-limit counter-key="staff-assistant" tokens-per-minute="5000" token-quota="500000" token-quota-period="Monthly" estimate-prompt-tokens="false" retry-after-variable-name="aiplz-retry-after" />""",
                    "app-staff-assistant, rendered from policies/app-fragment.xml.tftpl (policy 3; from the golden file)")
    dh, ph = _sn("dev", "hub"), _sn("prod", "hub")
    same = kv([
        ["Tier", E(r["apim_sku"])],
        ["Network", E(r["apim_mode"])],
        ["Gateway address", "the APIM private endpoint's IP in the hub's <code>snet-pe</code> (assigned at deploy)"],
        ["Outbound", "VNet integration in the hub's <code>snet-apim-out</code> (delegated Microsoft.Web/serverFarms, NSG required)"],
        ["DNS", "<code>privatelink.azure-api.net</code>, linked to the hub and every landing zone VNet of the environment"],
        ["Two passes", f"each apply probes whether the gateway exists: a new one is created open (Azure refuses it closed), an "
                       f"existing one is closed and never reopened, unless foundry_agents_enabled keeps public access on for the Foundry entrance (dev and prod, {adr(50)}); the apply job applies up to twice ({adr(35)}, {test_link('T9')})"],
        ["Soft delete", "lab-down deletes the gateway; it stays soft-deleted for 48 hours and the next lab-up recovers it "
                        "instead of failing on its name: the platform apply identity may read deleted services (aiplz Deleted API Management "
                        "Reader on the subscription, " + adr(35) + ")"],
        ["Cost", E(r["apim_cost"]) + ", each"],
        ["Create time", E(r["apim_create"])],
        ["Token-limit counting", "token bucket (v2 tiers)"],
        ["Uptime", E(r["uptime"])],
        ["API and policies", "identical: same code, different values"],
        ["Decisions", f"{adr(4)}, {adr(5)}, {adr(6)}, {adr(35)}"],
    ])
    approvers = dict(ADO_ENVS)
    diff = table(["", "dev", "prod"], [
        ["Gateway", f"<code>{E(RES['dev']['apim'])}</code>", f"<code>{E(RES['prod']['apim'])}</code>"],
        ["Private endpoint", f"<code>{RES['dev']['pe'][0]}</code> ≈ {_pe_x('dev')}", f"<code>{RES['prod']['pe'][0]}</code> ≈ {_pe_x('prod')}"],
        ["Hub VNet", f"<code>{NET['dev']['hub']['cidr']}</code>", f"<code>{NET['prod']['hub']['cidr']}</code>"],
        ["<code>snet-pe</code> (APIM + Foundry endpoints)", f"<code>{dh['snet-pe'][0]}</code>", f"<code>{ph['snet-pe'][0]}</code>"],
        ["<code>snet-apim-out</code>", f"<code>{dh['snet-apim-out'][0]}</code>", f"<code>{ph['snet-apim-out'][0]}</code>"],
        ["Model capacity", " · ".join(f"{m} {c}K TPM" for m, _, c, _ in RES["dev"]["models"]),
         " · ".join(f"{m} {c}K TPM" for m, _, c, _ in RES["prod"]["models"])],
        ["Approvals", "none: the CD pipelines apply on merge",
         f"each prod stage whose plan has changes waits for its approvers (aiplz-platform-prod: "
         f"{E(approvers['aiplz-platform-prod'])}; aiplz-gateway-config-prod: {E(approvers['aiplz-gateway-config-prod'])})"],
        ["Entra resource app", f"<code>{RES['dev']['entra_app']}</code>", f"<code>{RES['prod']['entra_app']}</code>"],
    ])
    compare = call(
        "<b>Why Standard v2 in both, and how it compares</b>"
        "<ul>"
        "<li><b>Two ways to make APIM private.</b> Azure can put the gateway <i>inside your subnet</i> (VNet injection: "
        f"Developer, Premium classic, Premium v2), or keep it outside and give it a {term('private endpoint')} for the way in "
        f"plus {term('VNet integration')} for the way out (Standard v2, Premium v2). Standard v2 cannot be injected.</li>"
        "<li><b>Equally private, if you enforce it.</b> Injection is private by construction: there is no public door to "
        "forget, and Azure manages the gateway over a management-only port (3443). A private endpoint relies on the "
        f"public-access switch staying off. In the lab {test_link('T9')} proves it is off after every build, and Azure Policy "
        f"only audits private link: Azure has no built-in policy that denies a public gateway ({adr(36)}). A hospital would "
        "add a custom deny with an exemption for creation. Enforced, the two are equally private.</li>"
        "<li><b>Same pattern in dev and prod.</b> Testing in dev exactly what runs in prod is standard practice; a different "
        "network pattern in dev would hide the problems prod would have.</li>"
        "<li><b>In a hospital.</b> Typically Premium with VNet injection, or Standard v2 with 2 or more units spread across "
        "availability zones.</li>"
        f"<li><b>Cost.</b> Standard v2 is ≈ $0.96/hour, ≈ $23/day, ≈ $700/month if always on; {term('APIM Developer tier', 'Developer')} "
        "is ≈ $1.60/day, ≈ $50/month. That gap is why both gateways run on demand (lab-up / lab-down).</li>"
        "</ul>")
    tier_lp = labprod([(E(t), E(lab), E(prod)) for t, lab, prod in COMPROMISES if t == "Gateway tier"])
    req = cmd(f"""# By hand, from inside the landing zone VNet only (a console in the smoke-test job's container): the same call as
# check_t1 in agent-staff-assistant/agents/staff-assistant/smoke/checks.py, which the job makes with httpx.
# From anywhere else it is refused: 401 without a key, and /openai answers 403 private_access_only even with one (T2).
APIM_HOST="{r['apim_host']}"

# 1. A token for the gateway audience, from the job's managed identity (Container Apps identity endpoint)
TOKEN=$(curl -s "$IDENTITY_ENDPOINT?resource=api://app-aigw-dev&api-version=2019-08-01&client_id=$AZURE_CLIENT_ID" \\
  -H "X-IDENTITY-HEADER: $IDENTITY_HEADER" | jq -r .access_token)

# 2. The gateway key, read from the landing zone's Key Vault with the same identity, as the job does
#    (GATEWAY_KEY_SECRET_URI is set on the job). It goes straight into a variable: never print it.
KV_TOKEN=$(curl -s "$IDENTITY_ENDPOINT?resource=https://vault.azure.net&api-version=2019-08-01&client_id=$AZURE_CLIENT_ID" \\
  -H "X-IDENTITY-HEADER: $IDENTITY_HEADER" | jq -r .access_token)
GW_KEY=$(curl -s "$GATEWAY_KEY_SECRET_URI?api-version=7.4" -H "Authorization: Bearer $KV_TOKEN" | jq -r .value)

# 3. The call carries both: the bearer token and the api-key header; max_completion_tokens because gpt-5-mini is a reasoning model
curl -s "https://$APIM_HOST/openai/deployments/gpt-5-mini/chat/completions?api-version=2024-10-21" \\
  -H "Authorization: Bearer $TOKEN" \\
  -H "api-key: $GW_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{{"messages":[{{"role":"user","content":"How do I request a new staff badge?"}}],"max_completion_tokens":200}}'
# → 200 with the answer and a usage block (prompt, completion, total tokens)   (T1)""",
              "A request by hand (inside the landing zone VNet, while dev is up)")
    errs = cmd("""# Bodies as written in aiplz-gateway-config/policies (ADR-040, ADR-053); every refusal has this shape.
HTTP/1.1 401 Unauthorized                                     # T14: no gateway key (APIM's own check, before any policy)
{"error": {"code": "subscription_key_missing", "message": "A gateway key (header api-key) is required, with an Entra token of the same app."}}

HTTP/1.1 401 Unauthorized                                     # a wrong, rotated or other entrance's key
{"error": {"code": "subscription_key_invalid", "message": "The gateway key is not valid for this API. If it was just rotated, read it again."}}

HTTP/1.1 401 Unauthorized                                     # T3: no or wrong token
{"error": {"code": "unauthorized", "message": "A valid Entra token for this gateway is required."}}

HTTP/1.1 403 Forbidden                                        # T4: not onboarded
{"error": {"code": "caller_not_onboarded", "message": "This identity is not allowed to call the gateway."}}

HTTP/1.1 403 Forbidden                                        # another app's key with this app's token (the binding)
{"error": {"code": "subscription_mismatch", "message": "This gateway key belongs to another app."}}

HTTP/1.1 429 Too Many Requests                                # T5: over the app's token limit
Retry-After: <seconds>
{"error": {"code": "token_limit", "message": "Token limit for this app reached. Retry after <seconds> seconds."}}

HTTP/1.1 403 Forbidden                                        # T6: blocked by content safety
{"error": {"code": "content_blocked", "message": "The request was blocked by content safety."}}

HTTP/1.1 400 Bad Request                                      # PII step: "stream": true in anonymize mode
{"error": {"code": "streaming_not_supported", "message": "Streaming is not available for this app: its answers pass through personal data restoration."}}

HTTP/1.1 403 Forbidden                                        # PII step: block mode, personal data found
{"error": {"code": "pii_blocked", "message": "The request contains personal data, which this app may not send."}}

HTTP/1.1 413 Payload Too Large                                # PII step: more text than one Language call carries
{"error": {"code": "pii_check_too_large", "message": "The message text is too long for the personal data check (about 25000 characters); it was not forwarded."}}

HTTP/1.1 503 Service Unavailable                              # PII step: Language unreachable or in error (fail closed)
{"error": {"code": "pii_check_unavailable", "message": "The gateway could not check the request for personal data; it was not forwarded."}}""",
               "Error responses (policies/fragments/aiplz-errors.xml, app-fragment.xml.tftpl, aiplz-pii-anonymize.xml.tftpl and the API policy)")
    keyless = labprod([(E(t), E(lab), E(prod)) for t, lab, prod in COMPROMISES if t in ("Caller authorisation", "Secrets")])
    pii_tbl = kv([
        ["Detects", f"Azure AI Language PII on the Foundry account ({E(', '.join(PII['default_categories']))}; Age and Date only "
                    f"when the app opts in), confidence at least {PII['confidence']}, plus the pattern <code>{E(PII['mrn_pattern'])}</code> "
                    f"for {term('MRN', 'record numbers')}"],
        ["Masks", "each distinct value as a " + term("placeholder") + " <code>[[LABEL_n]]</code> (" + E(", ".join(l for _, l in PII["labels"]))
                  + "), longest value first, whole words only, inside the message text only (chat <code>messages[].content</code>, "
                  "embeddings <code>input</code>); a system message tells the model to keep placeholders exactly"],
        ["Keeps the map", "in the request's variable <code>pii-mapping</code>: never logged, never stored"],
        ["Traces", f"the masked prompt, then the completion before the restore (source <code>aiplz-content</code>, at most "
                   f"{PII['log_max']}); <code>log_content: false</code> keeps sizes and counts only ({pg('10', '10 · Observability', 'traces')})"],
        ["Restores", "placeholders in <code>choices[].message.content</code> of a 200 chat answer; <code>[[ LABEL_n ]]</code> with spaces "
                     "is accepted; an unknown placeholder stays as it is; embeddings answers are vectors, nothing to restore"],
        ["Per app", "the onboarding file's " + term("Data classification", "data classification") + " decides the mode ("
                    + "; ".join(f"{cls} <code>{dflt}</code>" for cls, _, dflt, _ in PII["classes"])
                    + " by default, or another mode the class allows): " + "; ".join(f"<code>{m}</code> {E(w)}" for m, w in PII["modes"])
                    + f" ({pg('08', '08 · the classification table', 'classification')})"],
        ["Fails closed", "Language unreachable, in error or partial → 503 <code>pii_check_unavailable</code>; more than "
                         + E(PII["documents"]) + " → 413 <code>pii_check_too_large</code>"],
        ["Not covered", "streamed answers (refused in anonymize mode), tool-call arguments (neither masked nor restored: apps must "
                        "not put personal data there) and anything the detector misses"],
        ["Proven by", test_link("T11") + ": the values come back restored, and <code>t11_pii_logs.py</code> finds placeholders only in the traces"],
    ])
    creds = kv([
        ["Token", f"the caller's {term('managed identity')} token for <code>api://app-aigw-&lt;env&gt;</code>: policy 1 checks the "
                  f"{term('audience')}, policy 2 finds its {term('object ID (oid)')} in the caller registry ({adr(8)})"],
        ["Gateway key", f"the {term('subscription key')} of the caller's own {term('APIM product')}, <code>aiplz-&lt;app&gt;</code>, "
                        "in the <code>api-key</code> header (or query parameter). The product is linked to the API of the caller's "
                        "kind only, so a key opens one entrance. APIM checks it before any policy."],
        ["Binding", f"the {term('key binding')}: in <code>app-&lt;app&gt;</code>, right after the caller match, the key's "
                    "subscription must be the app's own, else 403 <code>subscription_mismatch</code>. A valid key with another "
                    "agent's token, or the built-in all-access key (suspended anyway), is refused."],
        ["Where the key lives", f"container agents: the secret <code>aiplz-gateway-key-&lt;app&gt;</code> in the landing zone's "
                                f"{term('Key Vault')} (<code>{E(r['key_vault'])}</code> in dev, private), written by the agent's "
                                "onboarding state over the ARM management plane and never in Terraform state; the agent reads it at "
                                "run time with its own identity (Key Vault Secrets User on that secret only). Foundry projects: the "
                                "project's gateway connection <code>aiplz-gateway</code>, which sends the key as its "
                                f"<code>api-key</code> header, created by the project's onboarding state ({pg('07')}, {pg('08')})."],
        ["Rotation", f"every 60 days at the next apply of that agent's onboarding state, or now by raising <code>key_generation</code> "
                     "in its onboarding file: APIM regenerates the key and the state writes the new one; the secret expires 90 "
                     "days later. The agent's next call gets one 401 <code>subscription_key_invalid</code>, reads the secret again "
                     f"and retries: no restart. The task: {pg('12', '12 · Rotate a gateway key', 'rotate-key')}."],
        ["Towards Azure", "still keyless: every identity gets tokens from Entra ID; APIM calls Foundry with its own system identity "
                          f"(<i>{E(RUNTIME_IDS[0][1])}</i>); Foundry's local (key) authentication is off and Azure Policy denies "
                          f"AI Services keys ({adr(36)}). No key reaches the models: the API policy deletes the <code>api-key</code> "
                          "header and query parameter before the backend call."],
        ["In the logs", "never: the App Insights diagnostics mask the <code>api-key</code> header and query parameter, and the "
                        "agents never log or print it"],
        ["Tests", f"{test_link('T14')} (a token without the key: 401), {test_link('T3')} (the key without a token: 401), "
                  f"{test_link('T4')} (another identity with the key: 403), {test_link('T2')} (the internet, no key: 401)"],
    ])
    return f"""<h2 id="policies">Policy pipeline</h2>
<p>Every request runs these in order. First APIM checks the {term("gateway key")} itself, before any policy ({adr(53)}); then
the policies run. The key check, step 0, the first four policies and the PII step can refuse a request. No policy logs a raw
prompt or completion: the PII step and its restore write only the masked text, as traces with the source
<code>aiplz-content</code> ({adr(40)}, {adr(48)}). The token limit (3) sits inside each app's fragment, so it runs just before
the PII step; it counts the model's reported usage, which is the masked request. The XML is
in <code>aiplz-gateway-config/policies/</code>: Terraform renders it from templates, offline tests compare it with
committed golden files, and a hash change triggers the update ({adr(41)}).</p>
{pol}
<p>How the pieces fit: the API policy includes the shared fragments and one fragment <code>app-&lt;app&gt;</code> per
onboarded app (APIM cannot include a fragment inside a fragment, {adr(38)}). Each app fragment holds that app's object IDs,
the name of its own subscription (for the {term("key binding")}), its models, token limit and data protection settings
(<code>data-classification</code>, the <code>pii-mode</code> it decides, <code>pii-extra-categories</code>,
<code>log-content</code>), and lives in the app's own Terraform state ({adr(37)}), together with its product and
subscription.</p>
<h3 id="pii">The PII/PHI step and the restore</h3>
<p>Personal data is masked before content safety and the model read the text, and put back after the model answered
({adr(48)}). The step-by-step walk of one request through it, with T11's synthetic text, is on {pg("11")}.</p>
{pii_tbl}
<h3>Excerpts of the real XML</h3>
<p>The API policy records the subscription and product of the key APIM accepted (their names, never the key), and deletes
the key before the backend call, because APIM would otherwise pass it on.</p>
{xml_key}
<p>Policy 1 checks the token, keeps its object ID for the caller registry, then deletes the <code>Authorization</code> and
<code>api-key</code> headers: the caller's token can never reach the model. The <code>{{{{aiplz-…}}}}</code> values are named
values the platform's gateway stack writes.</p>
{xml_token}
<p>In the app's fragment, right after its object IDs match, the key binding: the key must be the app's own.</p>
{xml_bind}
{xml_limit}
<p>The allow-list (policy 2), the subscription it binds to and the limits (policy 3) are not typed into APIM: they are
generated from the onboarding file below by <code>aiplz-gateway-config-cd</code> — see {pg("08")}.</p>
{cmd(ONBOARDING_YAML, "onboarding/dev/staff-assistant.yaml (the shape of onboarding/examples/staff-assistant.yaml)")}
<h3>Error codes</h3>
<p>One body shape for every refusal, <code>{{"error": {{"code", "message"}}}}</code>, so apps and tests match on the code,
not on prose ({adr(40)}). Each failing policy is preceded by an <code>aiplz-stage</code> marker, so the
<code>aiplz-errors</code> fragment classifies by status and stage rather than by Azure's error wording. APIM's own key
refusals come before any stage: the fragment recognises them by their source (<code>authorization</code>) and reason
({adr(53)}). <code>subscription_mismatch</code> has no live test (it needs two agents' keys); the offline policy harness and
the golden files cover it.</p>
{errors}
<h3>How APIM handles this XML</h3>
<ul>{"".join(f"<li>{x}</li>" for x in POLICY_KNOWN)}</ul>
<h3>What a deployment must confirm</h3>
<p>Marked <code>verify</code> in the code; confirm each on your first build ({pg('12', 'what only a deployment can confirm', 'unconfirmed')}). The offline tests prove the XML is what we meant; only APIM can say
how it behaves at run time.</p>
{verify}
<h2 id="apis">APIs: two entrances, one pipeline</h2>
<p>Two APIs, HTTPS only, rendered from the same policy template with the same fragments. Both require a {term("gateway key")}
(header or query parameter <code>api-key</code>, {adr(53)}). Each is a vendored subset of the Azure OpenAI 2024-10-21 contract
(<code>apis/azure-openai/openapi-2024-10-21-minimal.json</code>) with exactly two operations; anything else answers 404
before a policy runs ({adr(39)}).</p>
{apis}
<p>Why two ({adr(50)}): {term("prompt agent", "Foundry prompt agents")} reach a {term("connected model")} from Microsoft's
{term("managed agent inference plane")}, never from our VNets, so the gateway keeps public network access next to its
private endpoint (<code>foundry_agents_enabled</code>, dev and prod). The {term("Foundry entrance")} checks who calls: the
project's gateway key, sent by its connection <code>aiplz-gateway</code>, then its token, the caller registry (onboarding kind
<code>foundry-project</code>) and the key binding. <code>/openai</code> also checks where the call comes from and answers 403
<code>private_access_only</code> to any other source. The policy sets <code>aiplz-entrance</code>; each app fragment matches
only on its own entrance, and the traces and token metrics record it. Each product is linked to one API, so an app's key
does not open the Foundry entrance (401 <code>subscription_key_invalid</code>). Proven by {test_link("T2")} from the internet
and {test_link("T12")} with a real prompt agent.</p>
{cmd("""<set-variable name="aiplz-private-source" value="@{
    if (context.Request.PrivateEndpointConnection != null) { return true; }
    System.Net.IPAddress address;
    if (!System.Net.IPAddress.TryParse(context.Request.IpAddress ?? "", out address)) { return false; }
    ...
    return (value >= 171704320 && value <= 171708415);   // 10.60.0.0/20, the dev block
}" />""", "api-azure-openai.xml.tftpl, step 0 of /openai (excerpt, from the golden file)")}
{ops}
<h2 id="tiers">Dev and prod gateway</h2>
<p>Both environments run the same gateway, built by the same code ({adr(4)}). Values that are the same are shown once; the
second table lists everything that differs.</p>
{same}
{diff}
{compare}
{tier_lp}
<h2 id="request">A request, by hand</h2>
{req}
{errs}
<h2 id="keyless">Two credentials, one caller</h2>
<p><b>The core fact:</b> every call to the gateway, on both entrances, carries two credentials of the same onboarded caller:
its Entra token and its own {term("gateway key")}. Either alone is refused ({adr(53)}).</p>
<p><b>In plain words:</b> the token is the staff badge, which says who you are. The gateway key is the door code, which says
which door is yours. The guard opens only when both are valid and belong to the same person. A door code someone else
learned does not lend them your badge, and your badge does not open a door you have no code for. Microsoft's API Management
guidance is clear that a subscription key alone is not strong authentication: it says which product a call is for, not who
calls. So the token stays the real test, and the key is bound to it.</p>
{_fig_two_credentials()}
{creds}
<p>Where this comes from: AI Citadel's access contracts (one product and one subscription per consumer, keys never in
Terraform state, a 60-day rotation clock and 90-day validity). Where the lab differs: the token is always required and bound
to the key; a rotation replaces the key itself; and the secret is written over the ARM management plane, because the vault
has no public data plane and the pipelines run outside the VNet ({adr(53)}).</p>
{keyless}
<p><b>Next:</b> {pg("06")} — every identity, role and token audience in one place.</p>"""
