"""03 hub and spoke, 04 IP address plan, 05 naming and tagging."""
import ipaddress

from lib import D, page, usable, span
from data import HUB, DEVOPS, SPOKES, POOLS, gw_subnets, alz_subnets, portal_subnets, SFX

SNET_H = 44
SNET_GAP = 6


def base3(cidr):
    return ".".join(cidr.split("/")[0].split(".")[:3])


def spoke(d, id_, x, y, w, name, cidr, sub, rg, subnets, planned=False, extra=None):
    h = 46 + len(subnets) * (SNET_H + SNET_GAP) + 4
    d.container(id_, x, y, w, h, "vnet", name, icon="vnet", cls="c-planned" if planned else "",
                val=f"{cidr} · {usable(cidr) + 5} addresses",
                sub=f"{sub} · {rg}",
                props=[("VNet", name), ("Address space", cidr), ("Range", span(cidr)), ("Subscription", sub), ("Resource group", rg),
                       ("Route table", name.replace("vnet-", "rt-") + " — 0.0.0.0/0 → 10.100.0.4"), ("DNS servers", "10.100.0.228"),
                       ("Peering", "with vnet-hub-eus2-001, both directions")] + (extra or []))
    yy = y + 50
    for sname, scidr, note, off in subnets:
        sid = f"{id_}-{sname.split('-')[-1]}"
        d.snet(sid, x + 8, yy, w - 16, SNET_H, sname, scidr, note=note, off=off or planned,
               props=[("NSG", sname.replace("snet-", "nsg-")), ("Route table", "vended rt (0.0.0.0/0 → firewall)" if not sname.endswith("apim") else "rt-…-apim: ApiManagement → Internet, 0.0.0.0/0 → firewall")])
        yy += SNET_H + SNET_GAP
    return h


def d03():
    d = D(1800, 1360)
    # DevOps spoke (sub-platform)
    spoke(d, "devops", 20, 40, 560, DEVOPS["vnet"], DEVOPS["cidr"], "sub-platform", DEVOPS["rg"], DEVOPS["subnets"],
          extra=[("Purpose", "Managed DevOps Pool agents + private endpoints of the state accounts (bootstrap phase 2)")])
    d.container("routing", 20, 210, 560, 360, "note", "Routing and name resolution (what every spoke gets)", icon="route")
    d.lines(32, 260, [
        "User-defined routes",
        "  spoke subnets          rt-<wl>-<env>-eus2-001    0.0.0.0/0 → 10.100.0.4 (firewall)",
        "  gateway APIM subnet    rt-aigw-<env>-…-apim      ApiManagement → Internet; rest → firewall",
        "  hub jumpbox / pep      rt-hub-eus2-001           0.0.0.0/0 → 10.100.0.4",
        "  AzureFirewallSubnet    (system)                  0.0.0.0/0 → Internet",
        "",
        "Peering",
        "  hub ↔ every spoke, both directions, created by vending (hub-peering role)",
        "  spoke ↔ spoke: no direct peering — through the firewall (ADR-0043)",
        "",
        "DNS",
        "  spoke VNets use 10.100.0.228 (resolver inbound endpoint)",
        "  → Azure DNS 168.63.129.16 → privatelink zones linked to vnet-hub",
        "  zone records written by policy (Deploy-Private-DNS-Zones, Deploy-AIC-Pvt-DNS)",
        "",
        "Firewall policy afwp-hub-eus2-001: default deny; one rule collection",
        "group per landing zone from firewall-rules/<lz>.yaml (rcg-platform, rcg-aigw,",
        "rcg-ska, rcg-portal); @nonprod / @prod expand to the AVNM pool ranges.",
    ], "t-val", gap=16)

    # Hub
    d.container("rg-hub", 600, 40, 610, 530, "rg", HUB["rg"], icon="rg", sub="sub-platform · East US 2")
    d.container("hub", 615, 85, 580, 300, "vnet", HUB["vnet"], icon="vnet", val=f"{HUB['cidr']} · platform pool · {HUB['free']}",
                props=[("Address space", HUB["cidr"]), ("Range", span(HUB["cidr"])), ("Pool", "ipam-platform-eus2 10.100.0.0/20"), ("Free", HUB["free"]), ("ADR", "platform 0084")])
    icons = {"AzureFirewallSubnet": "firewall", "AzureFirewallManagementSubnet": "firewall", "AzureBastionSubnet": "bastion",
             "GatewaySubnet": "route", "snet-hub-dns-in": "dns", "snet-hub-dns-out": "dns", "snet-hub-jumpbox": "vm", "snet-hub-pep": "pep"}
    for i, (n, c, note, off) in enumerate(HUB["subnets"]):
        col, row = i % 2, i // 2
        d.snet(f"hub-{n}", 625 + col * 285, 128 + row * 63, 275, 54, n, c, note=note, off=off, icon=icons[n])
    rows = [
        ("afw", "firewall", "afw-hub-eus2-001", "Basic · 2 public IPs", [("SKU", "Basic"), ("Private IP", "10.100.0.4"), ("Public IPs", "pip-afw-hub-eus2-001, pip-afw-mgmt-hub-eus2-001"), ("Cost", "$288/mo + $0.065/GB"), ("Toggle", "enable_firewall (on)")]),
        ("afwp", "fwpolicy", "afwp-hub-eus2-001", "4 rule collection groups", [("Groups", "rcg-platform, rcg-aigw (prio 300), rcg-ska, rcg-portal"), ("Default", "deny")]),
        ("jump", "vm", "vm-jump-hub-eus2-001", "B2s · off", [("Toggle", "enable_jumpbox (off)")]),
        ("rt-hub", "route", "rt-hub-eus2-001", "0.0.0.0/0 → 10.100.0.4", []),
        ("rt-afw", "route", "rt-afw-hub-eus2-001", "firewall subnet routes", []),
        ("ampls", "ampls", "ampls-hub-eus2-001", "Open / Open", [("Private endpoint", "pep-ampls-hub-eus2-001 (snet-hub-pep)"), ("Members", "log-mgmt + gateway/agent LZ App Insights and trace workspaces")]),
        ("vnm", "avnm", "vnm-hub-eus2-001", "IPAM only · 4 pools", [("Pools", "ipam-eus2, ipam-platform-eus2, ipam-nonprod-eus2, ipam-prod-eus2"), ("Scope", "zava, zava-canary")]),
        ("bas", "bastion", "bas-hub-eus2-001", "Basic · off", [("Toggle", "enable_bastion (off)")]),
        ("dnspr", "dns", "dnspr-hub-eus2-001", "inbound 10.100.0.228", [("Inbound endpoint", "10.100.0.228 in snet-hub-dns-in"), ("Outbound", "none"), ("Forwards to", "Azure DNS 168.63.129.16"), ("Cost", "$180/mo"), ("Toggle", "enable_dns_resolver (on)")]),
    ]
    for i, (rid, icon, label, val, props) in enumerate(rows):
        d.row(rid, 615 + (i % 3) * 197, 398 + (i // 3) * 42, icon, label, val=val, w=190, props=props, off=rid in ("bas", "jump"))

    d.container("rg-dns", 1230, 40, 330, 345, "rg", "rg-hub-dns-eus2-001", icon="rg", sub="~60 private DNS zones · linked to vnet-hub")
    zones = ["privatelink.openai.azure.com", "privatelink.cognitiveservices.azure.com", "privatelink.services.ai.azure.com",
             "privatelink.azure-api.net", "privatelink.search.windows.net", "privatelink.documents.azure.com",
             "privatelink.blob.core.windows.net", "privatelink.vaultcore.azure.net", "privatelink.monitor.azure.com",
             "privatelink.<region>.azurecontainerapps.io"]
    for i, z in enumerate(zones):
        d.row(f"z{i}", 1242, 88 + i * 29, "dnszone", z, w=306, props=[("Zone", z), ("Linked VNet", "vnet-hub-eus2-001"), ("Records", "A records from policy-created zone groups")])
    d.node("inet", 1600, 40, "internet", "Internet", val="allow-listed only", w=170)
    d.node("azdns", 1600, 130, "dns", "Azure DNS", val="168.63.129.16", w=170, props=[("Role", "resolves privatelink zones linked to the hub for the resolver")])
    d.node("ado", 1600, 220, "devops", "dev.azure.com", val="Azure DevOps", w=170)
    d.container("legendv", 1230, 400, 540, 170, "note", "How each subnet is presented", icon="snet")
    d.lines(1242, 448, [
        "name               snet-<wl>-<env>-<region>-<nnn>-<purpose>",
        "CIDR · usable      a.b.c.d/nn · 2^(32-nn) − 5 (Azure keeps 5)",
        "note               what lives there, delegation, toggles",
        "hover / click      range, NSG nsg-…, route table, usable count",
        "dashed, faded      reserved or switched off (toggle / not created)",
        "spoke ranges       illustrative: AVNM allocates the next free /22",
    ], "t-val", gap=18)

    # pools
    d.container("pool-np", 20, 595, 885, 750, "zone", "ipam-nonprod-eus2", icon="ipam", val=f"{POOLS['ipam-nonprod-eus2'][0]} · dev + canary spokes · /22 each (16 slots)",
                props=[("Pool", "ipam-nonprod-eus2"), ("Range", POOLS["ipam-nonprod-eus2"][0]), ("Slots", "16 × /22"), ("Used (illustrative)", "aigw-dev, ska-dev, portal-dev, canary")])
    d.container("pool-p", 920, 595, 860, 750, "zone", "ipam-prod-eus2", icon="ipam", val=f"{POOLS['ipam-prod-eus2'][0]} · prod spokes · /22 each (16 slots)",
                props=[("Pool", "ipam-prod-eus2"), ("Range", POOLS["ipam-prod-eus2"][0]), ("Slots", "16 × /22")])
    c = SPOKES
    spoke(d, "aigw-dev", 35, 650, 430, "vnet-aigw-dev-eus2-001", c["aigw-dev"]["cidr"], "sub-aigw-dev", "rg-aigw-network-dev-eus2-001", gw_subnets("dev", base3(c["aigw-dev"]["cidr"])))
    spoke(d, "ska-dev", 480, 650, 410, "vnet-ska-dev-eus2-001", c["ska-dev"]["cidr"], "sub-ska-dev", "rg-ska-network-dev-eus2-001", alz_subnets("ska", "dev", base3(c["ska-dev"]["cidr"])))
    spoke(d, "portal-dev", 480, 910, 410, "vnet-portal-dev-eus2-001", c["portal-dev"]["cidr"], "sub-portal", "rg-portal-network-dev-eus2-001", portal_subnets("dev", base3(c["portal-dev"]["cidr"])))
    spoke(d, "canary", 35, 1010, 430, "vnet-canary-canary-eus2-001", c["canary"]["cidr"], "sub-canary", "rg-canary-network-canary-eus2-001", alz_subnets("canary", "canary", base3(c["canary"]["cidr"])))
    d.container("np-free", 480, 1070, 410, 260, "plain", "Free non-prod slots", icon="ipam", val="10.100.80.0/22 … 10.100.124.0/22 (12 × /22)")
    d.lines(492, 1118, ["Next landing zones take the next free /22 in", "creation order — the pool, not a spreadsheet,", "is the source of truth (platform ADR-0214).", "", "Every /22: 1,024 addresses; subnets are carved", "by the landing zone (subnet-baseline module)."], "t-small", gap=15)
    spoke(d, "aigw-prod", 935, 650, 430, "vnet-aigw-prod-eus2-001", c["aigw-prod"]["cidr"], "sub-aigw-prod", "rg-aigw-network-prod-eus2-001", gw_subnets("prod", base3(c["aigw-prod"]["cidr"])))
    spoke(d, "ska-prod", 1380, 650, 390, "vnet-ska-prod-eus2-001", c["ska-prod"]["cidr"], "sub-ska-prod", "rg-ska-network-prod-eus2-001", alz_subnets("ska", "prod", base3(c["ska-prod"]["cidr"])))
    spoke(d, "portal-prod", 1380, 910, 390, "vnet-portal-prod-eus2-001", c["portal-prod"]["cidr"], "sub-portal", "rg-portal-network-prod-eus2-001", portal_subnets("prod", base3(c["portal-prod"]["cidr"])))
    d.container("p-free", 935, 1010, 430, 320, "plain", "Prod notes", icon="ipam", val="10.100.140.0/22 … 10.100.188.0/22 free (13 × /22)")
    d.lines(947, 1058, ["Prod gateway APIM is StandardV2: VNet integration", "(outbound) in the -apim subnet + a private endpoint", "(inbound) in -pe — needs the Deny-Apim-Sku-Vnet", "exemption once policy is enforced.", "", "Prod spokes exist while vending runs; the cost layers", "inside them are built on demand and torn down", "the same day (platform ADR-0122)."], "t-small", gap=15)

    # peering lanes
    hubL = 615
    for i, t in enumerate(["aigw-dev", "canary", "ska-dev", "portal-dev"]):
        tx, ty = d.pt(t, "t")
        if t == "canary":
            tx, ty = d.pt(t, "l")
            pts = [(hubL, 330 + i * 8), (586 + i * 3, 330 + i * 8), (586 + i * 3, 1000), (27, 1000), (27, ty), (35, ty)]
        else:
            pts = [(hubL, 330 + i * 8), (586 + i * 3, 330 + i * 8), (586 + i * 3, 578 + i * 4), (tx + (i - 1) * 6, 578 + i * 4), (tx + (i - 1) * 6, ty)]
        d.flow(f"peer-{t}", pts, "peer", both=True, speed=40)
    hubR = 1195
    for i, t in enumerate(["aigw-prod", "ska-prod", "portal-prod"]):
        tx, ty = d.pt(t, "t")
        pts = [(hubR, 330 + i * 8), (1214 + i * 4, 330 + i * 8), (1214 + i * 4, 578 + i * 4), (tx + i * 6, 578 + i * 4), (tx + i * 6, ty)]
        d.flow(f"peer-{t}", pts, "peer", both=True, speed=40)
    d.flow("peer-devops", [(hubL, 120), (580, 120)], "peer", both=True, speed=30)

    # animated paths
    fw = d.pt("hub-AzureFirewallSubnet", "c")
    d.flow("egress-ska", [d.pt("ska-dev-agent", "r"), (fw[0] + 60, fw[1] + 14)], "data", speed=90, curve=True)
    d.flow("egress-out", [(fw[0], fw[1] - 12), (fw[0], 62), (1590, 62)], "egress", speed=90, label="SNAT · allow-listed FQDNs", lx=1100, ly=56)
    # Private DNS, as numbered hops: agent in ska-dev → resolver → Azure DNS → hub-linked zone → answer → private endpoint.
    pe_net = ipaddress.ip_network([c for n, c, *_ in alz_subnets("ska", "dev", base3(SPOKES["ska-dev"]["cidr"])) if n.endswith("-pe")][0])
    pe_ip = str(pe_net.network_address).rsplit(".", 1)[0] + ".x"
    ax, ay = d.pt("ska-dev-agent", "r")          # 882, 722
    rx_, ry_ = d.pt("dnspr", "b")                  # resolver row, bottom edge
    zr = d.pt("z4", "r")                           # privatelink.search.windows.net
    lane = d.box["rg-hub"][1] + d.box["rg-hub"][3] + 8          # 8 px under rg-hub, above the pools
    gap_x = d.box["ska-dev"][0] + d.box["ska-dev"][2] + 4        # between the ska-dev spoke and the pool edge
    d.flow("dns-ask", [(ax, ay - 8), (gap_x, ay - 8), (gap_x, lane), (rx_ - 4, lane), (rx_ - 4, ry_)], "dns", speed=80,
           props=[("Hop", "1 · question"), ("From", "agent in snet-ska-dev-…-agent"), ("To", "10.100.0.228 (resolver inbound endpoint)"), ("Why there", "vending sets the spoke's DNS servers to 10.100.0.228")])
    rr = d.pt("dnspr", "r")
    mid_y = d.box["rg-dns"][1] + d.box["rg-dns"][3] + 7         # between rg-dns and the legend box
    az = d.box["azdns"]
    d.flow("dns-fwd", [rr, (rr[0] + 6, rr[1]), (rr[0] + 6, mid_y), (az[0] - 20, mid_y), (az[0] - 20, az[1] + 50), (az[0], az[1] + 50)], "dns", speed=80,
           props=[("Hop", "2 · forward"), ("From", "dnspr-hub-eus2-001"), ("To", "Azure DNS 168.63.129.16")])
    d.flow("dns-zone", [(az[0], az[1] + 20), (zr[0] + 6, az[1] + 20), (zr[0] + 6, zr[1]), zr], "dns", speed=50,
           props=[("Hop", "3 · look up"), ("Zone", "privatelink.search.windows.net"), ("Linked to", "vnet-hub-eus2-001"), ("Record", "A record written by policy (Deploy-AIC-Pvt-DNS)")])
    d.flow("dns-answer", [(rx_ + 4, ry_), (rx_ + 4, lane + 10), (gap_x + 8, lane + 10), (gap_x + 8, ay + 8), (ax, ay + 8)], "dns", speed=80,
           props=[("Hop", "4 · answer"), ("Answer", pe_ip + " — the private endpoint's IP"), ("Not", "the public IP of the service")])
    pl, pr = d.pt("ska-dev-agent", "l"), d.pt("ska-dev-pe", "l")
    d.flow("pe-connect", [pl, (pl[0] - 15, pl[1]), (pl[0] - 15, pr[1]), pr], "data", speed=60,
           props=[("Hop", "5 · connect"), ("To", pe_ip + " in " + str(pe_net)), ("Path", "inside the spoke VNet — no internet")])
    d.callout("dns-c1", gap_x - 306, lane + 25, 300, 1, ["The agent asks its DNS server 10.100.0.228:", "“where is srch-ska-dev-….search.windows.net?”"])
    d.callout("dns-c4", gap_x + 18, lane + 25, 272, 4, ["Answer: " + pe_ip, "the private endpoint's IP, not a public one"])
    d.callout("dns-c2", d.box["rg-dns"][0] + 10, mid_y + 10, 262, 2, ["The resolver passes the question on", "to Azure DNS 168.63.129.16"])
    d.callout("dns-c3", d.box["rg-dns"][0] + 26, zr[1] + 21, 290, 3, ["Azure DNS finds the record in the zone", "privatelink.search.windows.net → " + pe_ip])
    d.callout("dns-c5", pl[0] - 283, pr[1] - 32, 262, 5, ["The agent connects to " + pe_ip, "inside the spoke — never over the internet"], kind="data")
    d.flow("s2s", [d.pt("portal-dev-aca", "l"), (fw[0] - 40, fw[1] + 14)], "data", speed=90, curve=True)
    d.flow("s2s-b", [(fw[0] - 60, fw[1] + 14), d.pt("aigw-dev-apim", "r")], "data", speed=90, curve=True)
    d.flow("devops-egress", [d.pt("devops-agents", "r"), (600, d.pt("devops-agents", "r")[1]), (600, 152), (628, 152)], "egress", speed=70)
    d.flow("ado-out", [(fw[0] + 40, fw[1] - 12), (fw[0] + 40, 70), (1560, 70), (1560, 245), (1600, 245)], "egress", speed=70)

    steps = [
        {"title": "Hub subnets", "text": "vnet-hub-eus2-001 10.100.0.0/22: firewall .0.0/26 (IP .4), management .0.64/26, Bastion .0.128/26, GatewaySubnet .0.192/27, resolver in .0.224/28 (IP .228), out .0.240/28, jumpbox .1.0/28, endpoints .1.32/27.", "focus": ["hub"] + [f"hub-{n}" for n, *_ in HUB["subnets"]]},
        {"title": "Peering", "text": "Each spoke peers with the hub both ways. There is no spoke-to-spoke peering.", "flows": [f"peer-{t}" for t in ["aigw-dev", "canary", "ska-dev", "portal-dev", "aigw-prod", "ska-prod", "portal-prod", "devops"]], "focus": ["hub"]},
        {"title": "Internet egress", "text": "A spoke subnet's default route sends traffic to the firewall (10.100.0.4); only allow-listed FQDNs leave, SNAT on the firewall's public IP.", "flows": ["egress-ska", "egress-out"], "focus": ["ska-dev-agent", "hub-AzureFirewallSubnet", "inet", "afwp"]},
        {"title": "Private DNS", "text": "Example: an agent in ska-dev looks up its AI Search. "
                 "① It asks its DNS server: the resolver at 10.100.0.228 (inbound endpoint in snet-hub-dns-in; vending sets this on every spoke). "
                 "② The resolver passes the question to Azure DNS 168.63.129.16. "
                 "③ Azure DNS finds the record in privatelink.search.windows.net, a zone linked to the hub; policy wrote the record when the private endpoint was created. "
                 "④ The answer is the private endpoint's IP, " + pe_ip + ". "
                 "⑤ The agent connects to it inside the spoke, never over the internet.",
         "flows": ["dns-ask", "dns-fwd", "dns-zone", "dns-answer", "pe-connect"],
         "focus": ["ska-dev-agent", "ska-dev-pe", "hub-snet-hub-dns-in", "dnspr", "azdns", "z4", "dns-c1", "dns-c2", "dns-c3", "dns-c4", "dns-c5"]},
        {"title": "Spoke to spoke", "text": "Portal backend → firewall → gateway APIM: east-west traffic is inspected and needs a rule in both landing zones' rule files.", "flows": ["s2s", "s2s-b"], "focus": ["portal-dev-aca", "hub-AzureFirewallSubnet", "aigw-dev-apim"]},
        {"title": "Build agents", "text": "The Managed DevOps Pool (phase 2) runs in snet-devops-eus2-001-agents and reaches Azure DevOps through the firewall.", "flows": ["devops-egress", "ado-out", "peer-devops"], "focus": ["devops", "devops-agents", "ado"]},
        {"title": "Pools", "text": "Non-prod and prod pools hand out /22s; ranges shown are first-fit examples.", "focus": ["pool-np", "pool-p", "np-free", "p-free"]},
    ]
    notes = """<ul><li>Hub layout from <code>platform/connectivity/main.tf</code> (cidrsubnet of the /22). Spoke subnets from the gateway's <code>stacks/network/locals.tf</code> and the agent landing zone's <code>main.network.tf</code>.</li>
<li>Firewall Basic: no DNS proxy, so spokes point at the resolver directly. Bastion and jumpbox are off by default.</li>
<li>Faded subnets are reserved or not created; every VNet here is created by vending; subnets by the landing zone.</li>
<li>New to this? The <a href="13-network-guide.html">network guide</a> explains peering, routing, the firewall and DNS step by step.</li></ul>"""
    return page("03-hub-spoke-network.html", "Hub and spoke network", "Every virtual network and subnet with its CIDR, usable addresses and purpose. Animated: internet egress through the firewall, private DNS resolution, spoke-to-spoke through the firewall, and VNet peering.",
                d, steps, boxes=("rg", "vnet", "snet", "zone"), flows=("peer", "data", "egress", "dns"), notes=notes,
                sources="platform/connectivity (hub layout, firewall, resolver), bootstrap (DevOps spoke), gateway stacks/network, agent-landing-zone main.network.tf, vending definitions.",
                status="East US 2")


# =====================================================================================================
def bar(d, id_, x, y, w, h, parts, total, label=None):
    """parts: list of (name, cidr, kind) where kind in used/free/off/reserved; widths proportional to size."""
    cx = x
    for name, cidr, kind in parts:
        n = ipaddress.ip_network(cidr)
        pw = w * n.num_addresses / total
        cls = {"used": "c-vnet", "free": "c-plain", "off": "c-snet off", "reserved": "c-zone", "sub": "c-snet"}[kind]
        pid = f"{id_}-{cidr}"
        d.box[pid] = (cx, y, pw, h)
        props = [("Block", cidr), ("Range", span(cidr)), ("Addresses", n.num_addresses)] + ([("Usable (as subnet)", usable(cidr))] if n.prefixlen >= 22 else [])
        d.raw(f'<g data-id="{pid}" data-title="{name}" data-kind="Address block" data-props=\'{__import__("json").dumps([[k, str(v)] for k, v in props]).replace(chr(39), "&#39;")}\'>'
              f'<rect class="{cls}" x="{cx:.1f}" y="{y}" width="{pw:.1f}" height="{h}" rx="2"/>', "back")
        if pw > 34:
            d.raw(f'<text class="t-label" x="{cx + 4:.1f}" y="{y + 15}" font-weight="600">{name if pw > len(name) * 6.2 else name[:max(3, int(pw / 6.5))]}</text>'
                  f'<text class="t-val" x="{cx + 4:.1f}" y="{y + 28}">{cidr if pw > 70 else "/" + cidr.split("/")[1]}</text>', "back")
        d.raw("</g>", "back")
        cx += pw
    if label:
        d.text(x, y - 7, label, "t-cap")


def zoom(d, a, b, y1, y2):
    """Dashed trapezoid between a block at y1 (x range a) and a bar at y2 (x range b)."""
    d.raw(f'<path d="M{a[0]:.1f},{y1} L{b[0]:.1f},{y2} M{a[1]:.1f},{y1} L{b[1]:.1f},{y2}" stroke="var(--ink-3)" stroke-dasharray="3 3" fill="none"/>', "back")


def d04():
    d = D(1700, 1160)
    X, W = 40, 1620
    # level 1: /14
    bar(d, "l1", X, 50, W, 40, [("East US 2", "10.100.0.0/16", "used"), ("Central US (designed)", "10.101.0.0/16", "reserved"),
                                ("free", "10.102.0.0/16", "free"), ("free", "10.103.0.0/16", "free")], 2 ** 18, "Zava supernet 10.100.0.0/14 — 262,144 addresses")
    # level 2: /16 split into /18s
    zoom(d, (X, X + W / 4), (X, X + W), 90, 140)
    bar(d, "l2", X, 140, W, 40, [("platform /20 + free", "10.100.0.0/18", "used"), ("ipam-nonprod-eus2", "10.100.64.0/18", "used"),
                                 ("ipam-prod-eus2", "10.100.128.0/18", "used"), ("free", "10.100.192.0/18", "free")], 2 ** 16, "East US 2 — 10.100.0.0/16 (AVNM root pool ipam-eus2)")
    # level 3a: first /18 → platform /20 detail
    q = W / 4
    zoom(d, (X, X + q / 4), (X, X + q * 1.9), 180, 230)
    bar(d, "l3a", X, 230, q * 1.9, 40, [("vnet-hub", "10.100.0.0/22", "used"), ("vnet-devops", "10.100.4.0/22", "used"), ("free", "10.100.8.0/22", "free"), ("free", "10.100.12.0/22", "free")],
        2 ** 12, "ipam-platform-eus2 — 10.100.0.0/20")
    # level 3b: nonprod /18 → 16 x /22
    names_np = ["aigw-dev", "ska-dev", "portal-dev", "canary"] + ["free"] * 12
    parts = []
    for i, nm in enumerate(names_np):
        cidr = f"10.100.{64 + i * 4}.0/22"
        parts.append((nm, cidr, "used" if nm != "free" else "free"))
    zoom(d, (X + q, X + 2 * q), (X, X + W), 180, 370)
    bar(d, "l3b", X, 370, W, 40, parts, 2 ** 14, "ipam-nonprod-eus2 — 10.100.64.0/18 → 16 × /22 (illustrative first-fit order)")
    names_p = ["aigw-prod", "ska-prod", "portal-prod"] + ["free"] * 13
    parts = [(nm, f"10.100.{128 + i * 4}.0/22", "used" if nm != "free" else "free") for i, nm in enumerate(names_p)]
    zoom(d, (X + 2 * q, X + 3 * q), (X, X + W), 180, 460)
    bar(d, "l3c", X, 460, W, 40, parts, 2 ** 14, "ipam-prod-eus2 — 10.100.128.0/18 → 16 × /22")

    # level 4: subnet layouts of each /22 type
    lay = [
        ("hub", "vnet-hub-eus2-001 · 10.100.0.0/22", [("fw", "10.100.0.0/26", "sub"), ("fw-mgmt", "10.100.0.64/26", "sub"), ("bastion", "10.100.0.128/26", "off"), ("gw", "10.100.0.192/27", "off"),
                                                        ("dns-in", "10.100.0.224/28", "sub"), ("dns-out", "10.100.0.240/28", "off"), ("jump", "10.100.1.0/28", "off"), ("·", "10.100.1.16/28", "free"),
                                                        ("pep", "10.100.1.32/27", "sub"), ("free", "10.100.1.64/26", "free"), ("free", "10.100.1.128/25", "free"), ("free", "10.100.2.0/23", "free")]),
        ("gw", "vnet-aigw-dev-eus2-001 · 10.100.64.0/22", [("agent (not created)", "10.100.64.0/24", "off"), ("ase (reserved)", "10.100.65.0/24", "off"), ("apim", "10.100.66.0/24", "sub"),
                                                            ("pe", "10.100.67.0/26", "sub"), ("logic", "10.100.67.64/26", "sub"), ("free", "10.100.67.128/26", "free"), ("cicd", "10.100.67.192/27", "off"), ("free", "10.100.67.224/27", "free")]),
        ("alz", "vnet-ska-dev-eus2-001 · 10.100.68.0/22", [("agent", "10.100.68.0/24", "sub"), ("aca (optional)", "10.100.69.0/24", "off"), ("pe", "10.100.70.0/25", "sub"), ("acr", "10.100.70.128/27", "sub"),
                                                           ("free", "10.100.70.160/27", "free"), ("free", "10.100.70.192/26", "free"), ("free", "10.100.71.0/24", "free")]),
        ("devops", "vnet-devops-eus2-001 · 10.100.4.0/22", [("agents", "10.100.4.0/24", "sub"), ("pe", "10.100.5.0/26", "sub"), ("free", "10.100.5.64/26", "free"), ("free", "10.100.5.128/25", "free"), ("free", "10.100.6.0/23", "free")]),
        ("portal", "vnet-portal-dev-eus2-001 · 10.100.72.0/22", [("aca", "10.100.72.0/24", "sub"), ("pe", "10.100.73.0/26", "sub"), ("free", "10.100.73.64/26", "free"), ("free", "10.100.73.128/25", "free"), ("free", "10.100.74.0/23", "free")]),
    ]
    y = 560
    for lid, title, parts in lay:
        bar(d, f"l4-{lid}", X, y, 1080, 40, parts, 1024, title)
        y += 72
    # schema panel
    d.container("schema", 1150, 545, 510, 365, "note", "Schema for presenting network values", icon="snet")
    d.lines(1162, 593, [
        "VNET CARD",
        "  name       vnet-<wl>-<env>-<region>-<nnn>",
        "  CIDR       a.b.c.0/22 · 1,024 addresses",
        "  context    subscription · rg-<wl>-network-<env>-…",
        "  routing    rt-… 0.0.0.0/0 → 10.100.0.4 · DNS 10.100.0.228",
        "SUBNET CARD",
        "  name       snet-<wl>-<env>-<region>-<nnn>-<purpose>",
        "  CIDR       a.b.c.d/nn · usable = 2^(32−nn) − 5",
        "  range      first – last address",
        "  security   nsg-<same suffix> · route table",
        "  note       resource / delegation / toggle state",
        "STATE        solid = in use · faded = reserved/off · dashed = planned",
    ], "t-val", gap=19)
    d.container("example", 1150, 925, 510, 215, "plain", "Worked example — gateway APIM subnet (dev)", icon="apim")
    d.lines(1162, 973, [
        "name        snet-aigw-dev-eus2-001-apim",
        "CIDR        10.100.66.0/24  (cidrsubnet(10.100.64.0/22, 2, 2))",
        "range       10.100.66.0 – 10.100.66.255",
        "reserved    .0 network · .1 gateway · .2–.3 Azure DNS · .255 broadcast",
        "usable      251 (first 10.100.66.4)",
        "NSG / RT    nsg-aigw-dev-eus2-001-apim · rt-aigw-dev-eus2-001-apim",
        "holds       apim-aigw-dev-eus2-" + SFX + " (Developer, internal VNet)",
        "pool        ipam-nonprod-eus2 → vnet 10.100.64.0/22",
    ], "t-val", gap=19)
    d.container("sizes", 40, 930, 1080, 210, "plain", "Prefix sizes used", icon="ipam")
    rows = [("/14", "262,144", "supernet"), ("/16", "65,536", "region"), ("/18", "16,384", "AVNM pool"), ("/20", "4,096", "platform pool"),
            ("/22", "1,024 (1,019 usable)", "every VNet"), ("/24", "256 (251)", "APIM, Agent Service, Container Apps, agents"), ("/25", "128 (123)", "agent LZ private endpoints"),
            ("/26", "64 (59)", "firewall, Bastion, gateway PE, Logic App"), ("/27", "32 (27)", "GatewaySubnet, ACR Tasks, hub PE"), ("/28", "16 (11)", "resolver, jumpbox")]
    for i, (p, n, u) in enumerate(rows):
        col, row = i // 5, i % 5
        d.text(60 + col * 540, 978 + row * 30, p, "t-big")
        d.text(110 + col * 540, 978 + row * 30, n, "t-val")
        d.text(270 + col * 540, 978 + row * 30, u, "t-small")
    # allocation flows (animated): pool → slot
    for fid, src, dst in [("alloc-gw", "l2-10.100.64.0/18", "l3b-10.100.64.0/22"), ("alloc-ska", "l2-10.100.64.0/18", "l3b-10.100.68.0/22"),
                          ("alloc-p", "l2-10.100.128.0/18", "l3c-10.100.128.0/22"), ("alloc-hub", "l2-10.100.0.0/18", "l3a-10.100.0.0/22")]:
        (sx, sy), (tx, ty) = d.pt(src, "b"), d.pt(dst, "t")
        d.flow(fid, [(sx, sy), (tx, ty)], "mgmt", speed=60, curve=False)
    d.flow("carve-gw", [d.pt("l3b-10.100.64.0/22", "b"), (d.pt("l3b-10.100.64.0/22", "b")[0], 540), (600, 540), d.pt("l4-gw-10.100.66.0/24", "t")], "peer", speed=70)
    steps = [
        {"title": "Supernet and regions", "text": "10.100.0.0/14 for Zava; one /16 per region. Central US is reserved for DR.", "focus": ["l1-10.100.0.0/16", "l1-10.101.0.0/16"]},
        {"title": "Pools", "text": "AVNM IPAM pools under the East US 2 /16: platform /20, non-prod /18, prod /18.", "focus": ["l2-10.100.0.0/18", "l2-10.100.64.0/18", "l2-10.100.128.0/18"]},
        {"title": "Allocation", "text": "Vending asks a pool for a /22 per spoke (IPAM Pool User). The pool records it — no spreadsheet.", "flows": ["alloc-gw", "alloc-ska", "alloc-p", "alloc-hub"], "focus": ["l3b-10.100.64.0/22", "l3b-10.100.68.0/22", "l3c-10.100.128.0/22", "l3a-10.100.0.0/22"]},
        {"title": "Carving subnets", "text": "Each landing zone carves its /22 with cidrsubnet(): e.g. the gateway's APIM subnet is the third /24.", "flows": ["carve-gw"], "focus": ["l4-gw-10.100.66.0/24", "example"]},
        {"title": "Presenting values", "text": "Every VNet and subnet is shown the same way: name, CIDR with usable count, range, NSG and route table.", "focus": ["schema", "example", "sizes"]},
    ]
    notes = """<ul><li>Sizes are drawn to scale within each bar. Click a block for its range and usable addresses.</li>
<li>Landing-zone allocations are illustrative (first-fit in creation order). The hub, DevOps spoke and subnet carving are exact.</li>
<li>How the /number works, and a calculator for any address: <a href="13-network-guide.html#addresses">network guide</a>.</li></ul>"""
    return page("04-ip-address-plan.html", "IP address plan", "From the supernet to every subnet, drawn to scale: regions, AVNM IPAM pools, /22 slots per spoke, subnet carving per landing-zone type — and the schema used to present network values.",
                d, steps, boxes=("vnet", "snet", "zone"), flows=("mgmt", "peer"), notes=notes,
                sources="platform/connectivity/variables.tf (pools), main.tf (hub layout), bootstrap/variables.tf, gateway stacks/network/locals.tf, agent-landing-zone/main.network.tf.",
                status="10.100.0.0/14")


# =====================================================================================================
def d05():
    d = D(1700, 1250)
    # schema tokens
    toks = [("abbr", "<abbreviation>", "CAF resource abbreviation", ["rg · vnet · snet · nsg · rt · pep", "log · id · kv · apim · aif · srch", "extras: dc · dcp · mdp · caph · dts"]),
            ("wl", "<workload>", "short code (ADR-0058)", ["hub · mgmt · devops · aigw", "ska · portal · canary", "tfstate-<layer> · vending-apply"]),
            ("env", "<environment>", "omitted for single-env", ["dev · prod · canary", "(none for hub, mgmt, devops)"]),
            ("reg", "<region>", "region code", ["eus2 = East US 2", "cus = Central US"]),
            ("nnn", "<instance>", "3 digits", ["001, 002 …", "or <sfx> for global names"])]
    x = 60
    d.text(60, 40, "Standard pattern (platform ADR-0020, ADR-0058, ADR-0081)", "t-cap")
    for i, (tid, tok, desc, ex) in enumerate(toks):
        w = 290
        d.container(f"tok-{tid}", x, 55, w, 150, "note", tok, sub=desc,
                    props=[("Token", tok), ("Meaning", desc), ("Values", " | ".join(ex))])
        d.lines(x + 12, 112, ex, "t-val", gap=17)
        if i < len(toks) - 1:
            d.text(x + w + 9, 132, "-", "t-huge")
        x += w + 26
    d.container("ex-std", 60, 225, 750, 60, "plain", "rg-aigw-dev-eus2-001  ·  vnet-ska-prod-eus2-001  ·  snet-aigw-dev-eus2-001-apim", icon="tag",
                sub="purpose suffix for siblings: -apim, -pe, -logic, -agent, -aca, -acr")
    d.container("ex-glob", 830, 225, 810, 60, "plain", "Globally unique: apim-aigw-dev-eus2-" + SFX + "  ·  kv-aigw-dev-eus2-" + SFX + "  ·  sttfplatformeus2" + SFX, icon="keyvault",
                sub="sfx = first 4 hex of sha256(seed | workload | env | region) — stable across rebuilds; storage: lowercase, ≤ 24")

    # name catalogue
    d.container("catalogue", 40, 305, 1100, 930, "rg", "Name catalogue (real names from the code)", icon="doc")
    cat = [
        ("Platform (sub-platform)", [
            ("rg-hub-eus2-001", "resource group", "rg"), ("vnet-hub-eus2-001", "hub VNet", "vnet"), ("afw-hub-eus2-001 / afwp-…", "firewall / policy", "firewall"),
            ("pip-afw-hub-eus2-001", "public IP", "internet"), ("dnspr-hub-eus2-001", "DNS resolver", "dns"), ("bas-hub-eus2-001", "Bastion", "bastion"),
            ("vm-jump-hub-eus2-001", "jumpbox", "vm"), ("vnm-hub-eus2-001", "network manager", "avnm"), ("ipam-nonprod-eus2", "IPAM pool", "ipam"),
            ("ampls-hub-eus2-001", "private link scope", "ampls"), ("pep-ampls-hub-eus2-001", "private endpoint", "pep"), ("rg-hub-dns-eus2-001", "DNS zones RG", "rg"),
            ("log-mgmt-eus2-001", "central workspace", "loganalytics"), ("id-mgmt-ama-eus2-001", "AMA identity", "uami"), ("dcr-mgmt-vminsights-eus2-001", "data collection rule", "monitor"),
            ("ag-mgmt-eus2-001", "action group", "alert"), ("rg-svchealth-eus2-001", "service health RG", "rg"), ("budget-sub-platform", "budget", "budget"),
        ]),
        ("Bootstrap and delivery", [
            ("rg-tfstate-platform-eus2-001", "state RG", "rg"), ("sttfplatformeus2" + SFX, "state account", "state"), ("id-platform-apply-prod-eus2-001", "apply identity", "uami"),
            ("sc-platform-prod-apply", "service connection", "uami"), ("vg-platform-prod", "variable group", "doc"), ("platform-prod", "ADO environment", "approval"),
            ("rg-devops-eus2-001", "DevOps RG", "rg"), ("vnet-devops-eus2-001", "DevOps spoke", "vnet"), ("mdp-devops-eus2-001", "Managed DevOps Pool", "pool"),
            ("dc-devops-eus2-001 / dcp-…", "Dev Center + project", "devops"),
        ]),
        ("AI gateway (sub-aigw-dev)", [
            ("rg-aigw-dev-eus2-001", "workload RG", "rg"), ("rg-aigw-network-dev-eus2-001", "spoke RG", "rg"), ("apim-aigw-dev-eus2-" + SFX, "API Management", "apim"),
            ("aif-aigw-dev-eus2-" + SFX, "Foundry account", "foundry"), ("kv-aigw-dev-eus2-" + SFX, "Key Vault", "keyvault"), ("evhns-aigw-dev-eus2-" + SFX, "Event Hubs ns", "eventhub"),
            ("logic-aigw-dev-eus2-" + SFX, "Logic App", "logicapp"), ("asp-aigw-dev-eus2-001-logic", "plan WS1", "app"), ("cosmos-aigw-dev-eus2-" + SFX, "Cosmos DB", "cosmos"),
            ("apic-aigw-dev-eus2-" + SFX, "API Center", "apic"), ("log-aigw-trace-dev-eus2-001", "AI trace workspace", "loganalytics"), ("id-aigw-dev-eus2-001-apim", "APIM identity", "uami"),
        ]),
        ("Agent landing zone (sub-ska-dev)", [
            ("aif-ska-dev-eus2-" + SFX, "Foundry account", "foundry"), ("proj-ska-assistant-dev-eus2-001", "Foundry project", "project"), ("caph-agents", "capability host", "agent"),
            ("srch-ska-dev-eus2-" + SFX, "AI Search", "search"), ("cosmos-ska-dev-eus2-" + SFX, "Cosmos DB", "cosmos"), ("crskadeveus2" + SFX, "container registry", "acr"),
            ("pool-dev-eus2", "ACR Tasks pool", "pool"), ("appcs-ska-dev-eus2-" + SFX, "App Configuration", "appconfig"), ("appi-ska-dev-eus2-001", "App Insights", "appinsights"),
            ("cae-ska-dev-eus2-001", "Container Apps env (opt.)", "containerapps"), ("dts-ska-dev-eus2-" + SFX, "Durable Task (opt.)", "clock"), ("psql-ska-dev-eus2-" + SFX, "PostgreSQL (opt.)", "cosmos"),
        ]),
    ]
    y = 352
    for gtitle, items in cat:
        d.text(55, y, gtitle, "t-cap")
        y += 10
        for i, (nm, what, icon) in enumerate(items):
            col, row = i % 3, i // 3
            d.row(f"n-{nm}", 55 + col * 360, y + row * 40, icon, nm, val=what, w=350, props=[("Name", nm), ("Resource", what)])
        y += ((len(items) + 2) // 3) * 40 + 22

    # other conventions
    d.container("other", 1160, 305, 500, 300, "note", "Other conventions", icon="doc")
    d.lines(1172, 353, [
        "Management groups  zava-<group>[-canary]",
        "Subscriptions      sub-<workload>[-<env>]  (sub-platform)",
        "Entra groups       persona names: Platform-Owners …",
        "App registrations  app-<workload>-<env>  (app-aigw-dev)",
        "Pipeline ids       id-<layer|wl>-plan|apply-<env>-eus2-001",
        "Service conn.      sc-<layer|wl>-<env>-plan|apply",
        "Variable groups    vg-<layer|wl>-<env>",
        "ADO environments   <layer|wl>-<env>  (approval on prod)",
        "State keys         <stack>.tfstate · access-contracts/<uc>.tfstate",
        "Firewall rules     rcg-<lz> / arc-<lz> / nrc-<lz>",
        "Custom roles       Zava <purpose>",
        "Exemptions         <lz>-<env>-<purpose>",
    ], "t-val", gap=19)

    # tags
    d.container("tags", 1160, 620, 500, 615, "sub", "Mandatory tag set (platform ADR-0021)", icon="tag",
                props=[("Policy", "Enforce-HC-Tags at root: require on subscriptions and resource groups, Modify (inherit) on resources"), ("PHI", "Enforce-PHI-Tag at corp-phi requires DataClassification = PHI")])
    tags = [("Owner", "persona group", "AI-Platform-Ops"), ("CostCenter", "platform | ai-platform | clinical-apps", "ai-platform"),
            ("Environment", "dev | prod | canary | shared", "dev"), ("Application", "free text", "ai-gateway"),
            ("DataClassification", "Public | Internal | Confidential | PHI", "PHI"), ("Criticality", "Tier0 | Tier1 | Tier2 | Tier3", "Tier2"),
            ("ComplianceScope", "default HIPAA", "HIPAA"), ("ManagedBy", "terraform layer path", "zava-ai-platform/gateway")]
    y = 672
    d.text(1175, y - 8, "KEY / ALLOWED VALUES / EXAMPLE (gateway dev)", "t-cap")
    for k, allowed, ex in tags:
        d.row(f"tag-{k}", 1172, y, "tag", k, val=allowed, w=476, props=[("Tag", k), ("Allowed", allowed), ("Example", ex)])
        d.text(1640, y + 22, ex, "t-small", anchor="end")
        y += 42
    d.lines(1175, y + 18, [
        "Required on subscriptions and resource groups (Deny),",
        "inherited onto resources (Modify) — Enforce-HC-Tags.",
        "corp-phi also requires DataClassification = PHI.",
        "Vending writes the set on each subscription from the",
        "definition file; Environment is derived per environment.",
    ], "t-small", gap=15)
    for i, tid in enumerate(["abbr", "wl", "env", "reg", "nnn"]):
        sx, sy = d.pt(f"tok-{tid}", "b")
        d.flow(f"tf-{tid}", [(sx, sy), (sx, 225)], "mgmt", speed=35)
    steps = [
        {"title": "The pattern", "text": "<abbr>-<workload>-<env>-<region>-<nnn>, CAF abbreviations.", "focus": ["tok-abbr", "tok-wl", "tok-env", "tok-reg", "tok-nnn", "ex-std"], "flows": ["tf-abbr", "tf-wl", "tf-env", "tf-reg", "tf-nnn"]},
        {"title": "Globally unique names", "text": "A deterministic 4-character suffix replaces the instance number; storage drops hyphens.", "focus": ["ex-glob"]},
        {"title": "Catalogue", "text": "Real names for every resource type, by layer.", "focus": ["catalogue"]},
        {"title": "Everything else", "text": "Management groups, subscriptions, identities, Azure DevOps objects, state keys, firewall rules.", "focus": ["other"]},
        {"title": "Tags", "text": "Eight mandatory tags, enforced by policy and written by vending.", "focus": ["tags"]},
    ]
    notes = """<ul><li>Names come from the shared <code>modules/naming</code> (and wrappers in the gateway and agent landing zone). Other layers look resources up by these names — no remote state.</li>
<li>The suffix shown as <code>{sfx}</code> is computed at plan time; it is the same on every rebuild.</li></ul>"""
    return page("05-naming-and-tagging.html", "Naming and tagging", "The naming schema decoded, the real names of every resource type, the conventions for everything that isn't an Azure resource, and the mandatory healthcare tag set.",
                d, steps, boxes=("rg", "sub"), flows=("mgmt",), notes=notes,
                sources="modules/naming, modules/tags, platform/names, gateway modules/naming, agent-landing-zone main.naming.tf.",
                status="CAF naming")
