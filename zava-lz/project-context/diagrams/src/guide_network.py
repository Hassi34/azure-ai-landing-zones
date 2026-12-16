"""13 — the network guide: Zava's network explained end to end, with the real values."""
import json

from lib import D, guide_page
from data import HUB, DEVOPS, SPOKES, POOLS, gw_subnets, alz_subnets, portal_subnets, SFX
from diagrams_b import bar, zoom, base3


# ------------------------------------------------------------------------------------------- figures
def fig_big_picture():
    d = D(1100, 450)
    d.node("inet", 20, 60, "internet", "Internet", val="allow-listed sites only", w=190)
    d.node("ms", 20, 190, "entra", "Microsoft services", val="Entra · Azure DevOps · ARM", w=190)
    d.container("hub", 250, 30, 380, 400, "vnet", "vnet-hub-eus2-001", icon="vnet", val="10.100.0.0/22 · sub-platform",
                props=[("Role", "shared network services for every spoke"), ("Address space", "10.100.0.0/22")])
    d.node("fw", 270, 85, "firewall", "Firewall", val="10.100.0.4", w=160, props=[("Name", "afw-hub-eus2-001"), ("Job", "inspects all traffic leaving a spoke")])
    d.node("dns", 450, 85, "dns", "DNS resolver", val="10.100.0.228", w=160, props=[("Name", "dnspr-hub-eus2-001"), ("Job", "answers name lookups for every spoke")])
    d.node("bas", 270, 190, "bastion", "Bastion + jumpbox", val="off by default", w=160, off=True)
    d.node("ampls", 450, 190, "ampls", "Monitor private link", val="ampls-hub-eus2-001", w=160)
    d.row("zones", 270, 300, "dnszone", "≈60 private DNS zones", val="privatelink.* — linked to the hub", w=340)
    d.row("avnm", 270, 360, "avnm", "IP address manager (AVNM)", val="hands out a /22 to each spoke", w=340)
    sp = [("s-devops", "vnet-devops-eus2-001", "10.100.4.0/22", "build agents"),
          ("s-aigw", "vnet-aigw-dev-eus2-001", SPOKES["aigw-dev"]["cidr"], "AI gateway (APIM, models)"),
          ("s-ska", "vnet-ska-dev-eus2-001", SPOKES["ska-dev"]["cidr"], "assistant (Foundry agent)"),
          ("s-portal", "vnet-portal-dev-eus2-001", SPOKES["portal-dev"]["cidr"], "agent portal backend")]
    for i, (sid, name, cidr, what) in enumerate(sp):
        d.container(sid, 690, 30 + i * 102, 390, 86, "vnet", name, icon="vnet", val=f"{cidr} · {what}",
                    props=[("VNet", name), ("Address space", cidr), ("Peered with", "the hub only"), ("Default route", "0.0.0.0/0 → 10.100.0.4"), ("DNS server", "10.100.0.228")])
        y = 73 + i * 102
        d.flow(f"pe{i}", [(630, y), (690, y)], "peer", both=True, speed=30)
    d.flow("eg1", [(690, 287), (440, 287), (440, 116), (430, 116)], "data", speed=80)
    d.flow("eg2", [(270, 105), (240, 105), (240, 91), (210, 91)], "egress", speed=80)
    d.flow("dq", [(690, 391), (620, 391), (620, 116), (610, 116)], "dns", speed=70)
    d.flow("ms1", [(270, 130), (230, 130), (230, 221), (210, 221)], "egress", speed=60)
    return d.svg("Zava network at a glance")


def fig_address_tree():
    d = D(1100, 420)
    X, W = 20, 1060
    bar(d, "a1", X, 40, W, 38, [("platform /20 + free", "10.100.0.0/18", "used"), ("non-prod pool", "10.100.64.0/18", "used"),
                                 ("prod pool", "10.100.128.0/18", "used"), ("free", "10.100.192.0/18", "free")], 2 ** 16,
        "region East US 2 — 10.100.0.0/16 (65,536 addresses)")
    zoom(d, (X + W / 4, X + W / 2), (X, X + W), 78, 130)
    parts = [(n, f"10.100.{64 + i * 4}.0/22", "used" if n != "free" else "free")
             for i, n in enumerate(["aigw-dev", "ska-dev", "portal-dev", "canary"] + ["free"] * 12)]
    bar(d, "a2", X, 130, W, 38, parts, 2 ** 14, "non-prod pool 10.100.64.0/18 = 16 slots of /22 (one per spoke)")
    zoom(d, (X + W / 16, X + 2 * W / 16), (X, X + W), 168, 220)
    bar(d, "a3", X, 220, W, 38, [("agent /24", "10.100.68.0/24", "sub"), ("aca /24 (optional)", "10.100.69.0/24", "off"), ("pe /25", "10.100.70.0/25", "sub"),
                                  ("acr /27", "10.100.70.128/27", "sub"), ("free", "10.100.70.160/27", "free"), ("free", "10.100.70.192/26", "free"), ("free", "10.100.71.0/24", "free")],
        1024, "one spoke: vnet-ska-dev-eus2-001 10.100.68.0/22 = 1,024 addresses, carved into subnets")
    d.text(X, 300, "one small subnet, address by address: snet-hub-dns-in 10.100.0.224/28 (16 addresses, 11 usable)", "t-cap")
    labels = ["network", "Azure gw", "Azure DNS", "Azure DNS", "resolver"] + [""] * 10 + ["broadcast"]
    for i in range(16):
        x = X + i * (W / 16)
        reserved = i in (0, 1, 2, 3, 15)
        cls = "c-warn" if reserved else ("c-vnet" if i == 4 else "c-plain")
        ip = f"10.100.0.{224 + i}"
        d.raw(f'<g data-id="ip{i}" data-title="{ip}" data-kind="Address" data-props=\'[["Address", "{ip}"], ["Use", "{labels[i] or "free for resources"}"], ["Reserved by Azure", "{"yes" if reserved else "no"}"]]\'>'
              f'<rect class="{cls}" x="{x + 1:.1f}" y="312" width="{W / 16 - 2:.1f}" height="44" rx="3"/>'
              f'<text class="t-val" x="{x + W / 32:.1f}" y="331" text-anchor="middle">.{224 + i}</text>'
              f'<text class="t-small" x="{x + W / 32:.1f}" y="347" text-anchor="middle">{labels[i]}</text></g>', "back")
    d.lines(X, 385, ["Amber = the 5 addresses Azure keeps in every subnet (network, default gateway, two for Azure DNS, broadcast).",
                     "The first address you can use is the 5th one: that is why the resolver is .228 and the firewall is 10.100.0.4."], "t-small", gap=16)
    return d.svg("Address plan from region to single address")


def fig_vnet_anatomy():
    d = D(1100, 420)
    base = base3(SPOKES["aigw-dev"]["cidr"])
    subs = gw_subnets("dev", base)
    d.container("v", 20, 30, 640, 370, "vnet", "vnet-aigw-dev-eus2-001", icon="vnet", val=f"{SPOKES['aigw-dev']['cidr']} · sub-aigw-dev · rg-aigw-network-dev-eus2-001")
    for i, (n, c, note, off) in enumerate(subs):
        d.snet(f"sn{i}", 35, 80 + i * 52, 610, 44, n, c, note=note, off=off)
    d.container("att", 700, 30, 380, 370, "plain", "Attached to every subnet", icon="nsg")
    d.node("nsg", 720, 80, "nsg", "NSG (one per subnet)", val="nsg-aigw-dev-eus2-001-apim …", w=340,
           props=[("What", "a stateful allow/deny list on the subnet's traffic"), ("Created by", "the subnet-baseline module")])
    d.node("rt", 720, 165, "route", "Route table", val="rt-aigw-dev-eus2-001 · 0.0.0.0/0 → 10.100.0.4", w=340,
           props=[("What", "sends every packet without a more specific route to the firewall"), ("Created by", "vending")])
    d.node("del", 720, 250, "snet", "Delegation (some subnets)", val="Logic App → Microsoft.Web/serverFarms", w=340,
           props=[("What", "hands a subnet to one Azure service so it can inject its own instances")])
    d.lines(720, 345, ["Faded subnets are reserved or not created.", "NSG and route table: hover the subnets for theirs."], "t-small", gap=16)
    for i in (2, 3, 4):
        d.wire([d.pt(f"sn{i}", "r"), (700, d.pt(f"sn{i}", "r")[1])], "wire")
    return d.svg("Anatomy of a spoke VNet")


def fig_peering():
    d = D(1100, 340)
    d.container("A", 20, 110, 300, 120, "vnet", "spoke A — portal-dev", icon="vnet", val=SPOKES["portal-dev"]["cidr"])
    d.container("H", 400, 40, 300, 220, "vnet", "hub", icon="vnet", val="10.100.0.0/22")
    d.node("fw", 470, 120, "firewall", "Firewall", val="10.100.0.4", w=160)
    d.container("B", 780, 110, 300, 120, "vnet", "spoke B — aigw-dev", icon="vnet", val=SPOKES["aigw-dev"]["cidr"])
    d.flow("pA", [(320, 150), (400, 150)], "peer", both=True, speed=30)
    d.flow("pB", [(700, 150), (780, 150)], "peer", both=True, speed=30)
    d.raw('<path d="M170 230 C 300 330, 800 330, 930 230" fill="none" stroke="#d13438" stroke-width="1.6" stroke-dasharray="6 5"/>'
          '<text class="t-flow" x="550" y="326" text-anchor="middle">no direct peering between spokes — not transitive either</text>', "front")
    d.flow("ab1", [(320, 190), (370, 190), (370, 165), (470, 165)], "data", speed=70)
    d.flow("ab2", [(630, 165), (730, 165), (730, 190), (780, 190)], "data", speed=70)
    return d.svg("Peering is per pair and not transitive")


def fig_route():
    d = D(1100, 215)
    steps = [("r1", "agent", "Agent in ska-dev", "snet-…-agent 10.100.68.x"),
             ("r2", "route", "Route table", "0.0.0.0/0 → 10.100.0.4"),
             ("r3", "vnet", "Peering to hub", "spoke ↔ hub link"),
             ("r4", "firewall", "Firewall checks rules", "allow? then SNAT"),
             ("r5", "internet", "Internet", "from pip-afw-hub-eus2-001")]
    for i, (sid, icon, label, val) in enumerate(steps):
        d.node(sid, 20 + i * 216, 60, icon, label, val=val, w=190, h=70)
    for i in range(4):
        d.flow(f"rf{i}", [d.pt(steps[i][0], "r"), d.pt(steps[i + 1][0], "l")], "egress" if i == 3 else "data", speed=60)
    d.flow("ret", [d.pt("r5", "b"), (979, 160), (115, 160), d.pt("r1", "b")], "data", speed=60, static=True)
    d.text(547, 182, "the reply comes back the same way (the firewall keeps the connection state)", "t-small", anchor="middle")
    return d.svg("How a packet leaves a spoke")


def fig_firewall():
    d = D(1100, 230)
    d.node("req", 20, 70, "agent", "Packet arrives", val="from a spoke", w=160)
    d.container("net", 220, 30, 360, 170, "plain", "1. Network rules (IP, port)", icon="nsg")
    d.lines(235, 82, ["checked in priority order across groups:", "rcg-platform 200 → rcg-aigw 300", "→ rcg-ska 400 → rcg-portal 500",
                      "e.g. portal spoke → gateway spoke :443"], "t-val", gap=18)
    d.container("app", 620, 30, 300, 170, "plain", "2. Application rules (names)", icon="fwpolicy")
    d.lines(635, 82, ["same priority order", "e.g. build agents →", "registry.terraform.io :443", "first match wins"], "t-val", gap=18)
    d.node("deny", 950, 70, "lock", "No match", val="denied (default)", w=130)
    d.flow("f1", [(180, 101), (220, 101)], "data", speed=60)
    d.flow("f2", [(580, 101), (620, 101)], "data", speed=60)
    d.flow("f3", [(920, 101), (950, 101)], "egress", speed=60)
    return d.svg("How the firewall decides")


def fig_dns():
    d = D(1100, 380)
    d.node("c", 20, 150, "containerapps", "Portal backend", val="asks for the Key Vault", sub="portal-dev spoke", w=190, h=80)
    d.node("r", 280, 40, "dns", "DNS resolver", val="10.100.0.228 (hub)", w=200)
    d.node("a", 560, 40, "dns", "Azure DNS", val="168.63.129.16", w=200)
    d.node("z", 840, 40, "dnszone", "Private zone", val="privatelink.vaultcore.azure.net", w=240)
    d.node("fw", 420, 270, "firewall", "Firewall", val="10.100.0.4", w=200)
    d.node("pe", 840, 250, "pep", "Private endpoint", val="10.100.67.x (gateway pe subnet)", sub="kv-aigw-dev-eus2-" + SFX, w=240, h=80)
    d.flow("d1", [(210, 170), (230, 170), (230, 71), (280, 71)], "dns", speed=60)
    d.flow("d2", [d.pt("r", "r"), d.pt("a", "l")], "dns", speed=60)
    d.flow("d3", [d.pt("a", "r"), d.pt("z", "l")], "dns", speed=60)
    d.flow("d4", [(900, 102), (900, 170), (380, 170), (380, 102)], "dns", speed=60)
    d.flow("d5", [(210, 210), (250, 210), (250, 301), (420, 301)], "data", speed=70)
    d.flow("d6", [(620, 301), (840, 301)], "data", speed=70)
    for n, x, y in [("1", 216, 120), ("2", 520, 58), ("3", 800, 58), ("4", 640, 158), ("5", 236, 255), ("6", 730, 289)]:
        d.pin(x, y, n)
    return d.svg("Name resolution to a private endpoint")


def fig_build():
    d = D(1100, 230)
    d.node("pool", 20, 60, "pool", "Build agent", val="mdp-devops-eus2-001", sub="snet-devops-eus2-001-agents", w=220, h=80)
    d.node("fw", 300, 70, "firewall", "Firewall", val="rcg-platform", w=170)
    d.node("ado", 540, 20, "devops", "dev.azure.com", val="pipelines, repos", w=200)
    d.node("arm", 540, 120, "monitor", "management.azure.com", val="Terraform → Azure", w=200)
    d.node("pe", 820, 70, "state", "State storage", val="private endpoint (phase 2)", w=260)
    d.flow("b1", [d.pt("pool", "r"), d.pt("fw", "l")], "data", speed=60)
    d.flow("b2", [(470, 91), (510, 91), (510, 51), (540, 51)], "egress", speed=60)
    d.flow("b3", [(470, 111), (510, 111), (510, 151), (540, 151)], "egress", speed=60)
    d.flow("b4", [d.pt("pool", "b"), (130, 200), (950, 200), d.pt("pe", "b")], "data", speed=60)
    return d.svg("How build agents reach Azure DevOps, Azure and the state")


# ------------------------------------------------------------------------------------------- calculator data
def plan_blocks():
    blocks = [("Zava supernet", "10.100.0.0/14", "supernet"), ("Region East US 2", "10.100.0.0/16", "region"),
              ("Region Central US (designed, not deployed)", "10.101.0.0/16", "region")]
    for name, (cidr, what) in POOLS.items():
        if name != "ipam-eus2":
            blocks.append((f"{name} — {what}", cidr, "pool"))
    blocks.append((f"{HUB['vnet']} (hub)", HUB["cidr"], "vnet"))
    for n, c, note, off in HUB["subnets"]:
        blocks.append((f"{n} — {note}", c, "subnet"))
    blocks.append((f"{DEVOPS['vnet']} (build agents)", DEVOPS["cidr"], "vnet"))
    for n, c, note, off in DEVOPS["subnets"]:
        blocks.append((f"{n} — {note}", c, "subnet"))
    for key, s in SPOKES.items():
        wl, env = (key.split("-") + ["canary"])[:2] if key != "canary" else ("canary", "canary")
        vnet = f"vnet-{wl}-{env}-eus2-001"
        blocks.append((f"{vnet} (illustrative allocation)", s["cidr"], "vnet"))
        b = base3(s["cidr"])
        subs = gw_subnets(env, b) if wl == "aigw" else portal_subnets(env, b) if wl == "portal" else alz_subnets(wl, env, b)
        for n, c, note, off in subs:
            blocks.append((f"{n} — {note}{' (not created)' if off and 'not created' not in note else ''}", c, "subnet"))
    return [{"name": n, "cidr": c, "level": l} for n, c, l in blocks]


CALC_JS = r"""
(function () {
  const BLOCKS = __BLOCKS__;
  const $ = (id) => document.getElementById(id);
  function toInt(ip) { const p = ip.split(".").map(Number); if (p.length !== 4 || p.some((x) => !Number.isInteger(x) || x < 0 || x > 255)) return null; return ((p[0] << 24) >>> 0) + (p[1] << 16) + (p[2] << 8) + p[3]; }
  function toIp(n) { return [n >>> 24, (n >>> 16) & 255, (n >>> 8) & 255, n & 255].join("."); }
  function parse(s) {
    s = s.trim(); const m = s.match(/^(\d+\.\d+\.\d+\.\d+)(?:\/(\d{1,2}))?$/); if (!m) return null;
    const ip = toInt(m[1]); const pre = m[2] === undefined ? 32 : Number(m[2]); if (ip === null || pre > 32) return null;
    const mask = pre === 0 ? 0 : (0xffffffff << (32 - pre)) >>> 0; const net = (ip & mask) >>> 0;
    return { ip, pre, mask, net, last: (net + 2 ** (32 - pre) - 1) >>> 0, given: m[1], hasPre: m[2] !== undefined };
  }
  const parsed = BLOCKS.map((b) => ({ ...b, p: parse(b.cidr) }));
  function kv(k, v) { return `<div class="kv"><div class="k">${k}</div><div class="v">${v}</div></div>`; }
  function bits(n, pre) {
    let s = ""; for (let i = 31; i >= 0; i--) { s += (n >>> i) & 1; } const out = [];
    for (let o = 0; o < 4; o++) { let chunk = ""; for (let j = 0; j < 8; j++) { const k = o * 8 + j; chunk += `<span class="${k < pre ? "net" : "host"}">${s[k]}</span>`; } out.push(chunk); }
    return out.join(".");
  }
  function run() {
    const r = parse($("cidr-in").value); const out = $("cidr-out"); $("cidr-err").textContent = "";
    if (!r) { $("cidr-err").textContent = "Enter an address like 10.100.66.10 or a range like 10.100.64.0/22."; out.innerHTML = ""; return; }
    const size = 2 ** (32 - r.pre); let html = '<div class="out">';
    if (r.hasPre) {
      html += kv("Range", `${toIp(r.net)} – ${toIp(r.last)}`) + kv("Addresses", `2^(32−${r.pre}) = ${size.toLocaleString()}`);
      html += kv("Usable as an Azure subnet", r.pre <= 29 ? `${(size - 5).toLocaleString()} (first ${toIp(r.net + 4)})` : "too small (Azure needs /29 or bigger)");
      html += kv("Mask", toIp(r.mask));
      if (r.net !== r.ip) html += kv("Note", `${r.given} isn't the start of a /${r.pre}; the block starts at ${toIp(r.net)}`);
    } else {
      html += kv("Address", toIp(r.ip));
    }
    html += "</div>";
    html += `<div class="bits">${bits(r.hasPre ? r.net : r.ip, r.hasPre ? r.pre : 32)}</div><div class="where" style="margin-top:4px">${r.hasPre ? `<span style="color:var(--azure)">blue</span> = the ${r.pre} fixed (network) bits · <span style="color:var(--amber)">amber</span> = the ${32 - r.pre} bits that vary inside the block` : "32 bits of a single address"}</div>`;
    const inside = parsed.filter((b) => b.p && r.net >= b.p.net && r.last <= b.p.last).sort((a, b) => a.p.pre - b.p.pre);
    const within = r.hasPre ? parsed.filter((b) => b.p && b.p.net >= r.net && b.p.last <= r.last && b.p.pre > r.pre) : [];
    html += '<div class="where"><b>Where it sits in Zava\'s plan</b>';
    html += inside.length ? "<ol>" + inside.map((b) => `<li><code>${b.cidr}</code> — ${b.name}</li>`).join("") + "</ol>"
      : within.length ? "<p>It contains part of Zava's plan, so it would <b>overlap</b> with our ranges (it couldn't be peered or routed alongside them).</p>"
      : "<p>Outside Zava's 10.100.0.0/14 — would not clash with our plan.</p>";
    const snet = inside.filter((b) => b.level === "subnet").pop();
    if (!r.hasPre && snet) {
      const pos = r.ip - snet.p.net, size = snet.p.last - snet.p.net + 1;
      const role = pos === 0 ? "network address — reserved by Azure" : pos === 1 ? "default gateway — reserved by Azure" : pos <= 3 ? "Azure DNS — reserved by Azure" : pos === size - 1 ? "broadcast — reserved by Azure" : `usable (the ${pos - 3}${["th", "st", "nd", "rd"][((pos - 3) % 100 > 10 && (pos - 3) % 100 < 14) ? 0 : Math.min((pos - 3) % 10, 4) % 4] || "th"} usable address)`;
      html += `<p>Address ${pos + 1} of ${size} in <code>${snet.cidr}</code>: ${role}.</p>`;
    }
    if (within.length) html += `<b>Inside it (${within.length})</b><ol>` + within.sort((a, b) => a.p.net - b.p.net || a.p.pre - b.p.pre).slice(0, 40).map((b) => `<li><code>${b.cidr}</code> — ${b.name}</li>`).join("") + (within.length > 40 ? "<li>…</li>" : "") + "</ol>";
    html += "</div>";
    if (r.hasPre && r.pre < 30) {
      const opts = []; for (let p = r.pre + 1; p <= Math.min(r.pre + 6, 29); p++) opts.push(`<option value="${p}">/${p} (${2 ** (p - r.pre)} × ${(2 ** (32 - p)).toLocaleString()} addresses)</option>`);
      html += `<div class="row" style="margin-top:8px"><span class="where">Split this block into</span><select id="split">${opts.join("")}</select></div><div id="split-out" class="where"></div>`;
    }
    out.innerHTML = html;
    const sel = $("split"); if (sel) { const doSplit = () => { const p = Number(sel.value), n = 2 ** (p - r.pre), step = 2 ** (32 - p); const items = []; for (let i = 0; i < Math.min(n, 32); i++) items.push(`<code>${toIp(r.net + i * step)}/${p}</code>`); $("split-out").innerHTML = items.join(" ") + (n > 32 ? ` … (${n} in total)` : ""); }; sel.addEventListener("change", doSplit); doSplit(); }
  }
  document.addEventListener("DOMContentLoaded", () => {
    $("cidr-go").addEventListener("click", run);
    $("cidr-in").addEventListener("keydown", (e) => { if (e.key === "Enter") run(); });
    $("cidr-in").addEventListener("input", () => { $("cidr-err").textContent = ""; });
    document.querySelectorAll("[data-ex]").forEach((b) => b.addEventListener("click", () => { $("cidr-in").value = b.dataset.ex; run(); }));
    run();
  });
})();
"""


def table(head, rows, mono_cols=()):
    h = "".join(f"<th>{c}</th>" for c in head)
    body = "".join("<tr>" + "".join(f'<td class="{"m" if i in mono_cols else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<table class="t"><tr>{h}</tr>{body}</table>'


def fig(svg, caption):
    return f"<figure>{svg}<figcaption>{caption}</figcaption></figure>"


# ------------------------------------------------------------------------------------------- page
def sections():
    s = []
    s.append(("picture", "The picture in one minute", f"""
<p class="lead">Zava's network is a <b>hub and spokes</b>. The hub holds what everyone shares — the firewall, the DNS
resolver, private DNS — and each workload gets its own spoke. Spokes connect only to the hub, and anything leaving a
spoke goes through the firewall.</p>
{fig(fig_big_picture(), "Moving dots: blue = a request from the assistant's spoke to the firewall, red = out to the internet or Microsoft services, purple = a name lookup to the resolver, green = peering. Hover anything for its values.")}
<ul>
<li><b>One region</b> (East US 2), one hub, one spoke per workload and environment: build agents, AI gateway, assistant, portal — dev and prod.</li>
<li><b>Almost nothing faces the internet</b>: only the firewall (for outbound traffic), Bastion while it is on, and the portal's web page. Azure services are reached through <b>private endpoints</b>.</li>
<li><b>Three rules every spoke follows:</b> peered with the hub; default route to the firewall <code>10.100.0.4</code>; DNS server <code>10.100.0.228</code>.</li>
</ul>"""))

    s.append(("addresses", "IP addresses and the /number (CIDR)", f"""
<p class="lead">An IPv4 address is 32 bits, written as four numbers: <code>10.100.66.10</code>. A <b>range</b> is written
<code>address/prefix</code>; the prefix says how many leading bits are fixed. The rest can vary, so a range holds
<b>2<sup>(32 − prefix)</sup></b> addresses.</p>
{table(["Prefix", "Addresses", "Usable in an Azure subnet", "Where we use it"], [
    ["/14", "262,144", "—", "all of Zava"], ["/16", "65,536", "—", "one region"], ["/18", "16,384", "—", "one pool (non-prod or prod)"],
    ["/22", "1,024", "1,019", "every VNet"], ["/24", "256", "251", "APIM, Agent Service, Container Apps, build agents"],
    ["/25", "128", "123", "agent landing zone private endpoints"], ["/26", "64", "59", "firewall, Bastion, gateway private endpoints"],
    ["/27", "32", "27", "GatewaySubnet, ACR Tasks, hub private endpoints"], ["/28", "16", "11", "DNS resolver, jumpbox"]], mono_cols=(0,))}
<div class="callout"><b>Rule of thumb:</b> one step down in the prefix doubles the size (/24 = 256, /23 = 512, /22 = 1,024).
A <i>smaller</i> number after the slash means a <i>bigger</i> network.</div>
<p><b>Azure keeps 5 addresses in every subnet</b>: the first four (network address, default gateway, two for Azure DNS) and the
last one (broadcast). So a /24 has 256 − 5 = 251 usable, and the first one you can use is <code>x.x.x.4</code>. The figure in
the next section shows it address by address.</p>
<p><b>Why 10.x?</b> <code>10.0.0.0/8</code>, <code>172.16.0.0/12</code> and <code>192.168.0.0/16</code> are private ranges that the
internet never routes. We use <code>10.100.0.0/14</code> so a hospital's own <code>10.x</code> networks can sit beside it without
overlapping — overlapping ranges can't be peered or routed.</p>"""))

    s.append(("plan", "Our address plan, from region to single address", f"""
<p class="lead">Big blocks are planned per region and handed out in right-sized pieces. Each level is cut from the one
above it.</p>
{fig(fig_address_tree(), "Drawn to scale. Spoke ranges are illustrative: the IP address manager allocates the next free /22 when vending creates a spoke.")}
{table(["Level", "Range", "Who decides"], [
    ["Supernet", "10.100.0.0/14", "the address plan (platform ADR-0035)"], ["Region East US 2", "10.100.0.0/16", "the plan; Central US 10.101.0.0/16 later"],
    ["Pools", "platform /20 · non-prod 10.100.64.0/18 · prod 10.100.128.0/18", "AVNM IPAM pools, created by connectivity (ADR-0067, 0214)"],
    ["VNet", "one /22 per spoke", "vending asks the pool for the next free /22"], ["Subnet", "/24 … /28 inside the /22", "the landing zone's own Terraform (cidrsubnet)"]], mono_cols=(1,))}
<p><b>Why a /22 per spoke?</b> The two biggest landing zones need more than a /23 (512): the agent landing zone needs
256 + 256 + 128 + 32 = 672, the gateway 256 + 256 + 64 + 64 = 640. A /22 (1,024) is the smallest size that fits, and one
size for every spoke keeps vending simple. A /18 pool holds 16 spokes.</p>"""))

    s.append(("vnet", "Virtual networks and subnets", f"""
<p class="lead">A <b>VNet</b> is a private network in one region with its own address range. It is split into
<b>subnets</b>; resources (VMs, private endpoints, injected services) get an address from a subnet.</p>
{fig(fig_vnet_anatomy(), "The gateway's dev spoke. Every subnet gets an NSG and the spoke's route table; some are delegated to one Azure service.")}
{table(["Piece", "What it is", "In Zava"], [
    ["NSG", "allow/deny rules on a subnet's traffic (stateful)", "one per subnet, <code>nsg-&lt;subnet name&gt;</code>, from the subnet-baseline module"],
    ["Route table", "overrides Azure's default routes", "every spoke subnet: <code>0.0.0.0/0 → 10.100.0.4</code> (firewall)"],
    ["Delegation", "hands a subnet to one service", "Agent Service → Microsoft.App/environments; Logic App → Microsoft.Web/serverFarms; build pool → DevOpsInfrastructure"],
    ["Service subnets with fixed names", "Azure requires the exact name", "AzureFirewallSubnet, AzureFirewallManagementSubnet, AzureBastionSubnet, GatewaySubnet (hub only)"]])}
<p><b>Who creates what:</b> vending creates each spoke VNet (address space, DNS server, peering, route table) but no
subnets; each landing zone adds its own subnets. That way the platform team controls the network shape and the
workload team controls its inside.</p>"""))

    s.append(("peering", "Hub and spoke: peering", f"""
<p class="lead"><b>Peering</b> joins two VNets so their addresses can reach each other over Microsoft's backbone. It is
per pair and <b>not transitive</b>: if A is peered with the hub and the hub with B, A still can't reach B.</p>
{fig(fig_peering(), "Spoke A reaches spoke B only through the firewall: A's default route sends the packet to 10.100.0.4, and the firewall forwards it over its own peering to B.")}
<ul>
<li>Vending creates both directions of the hub ↔ spoke peering when it creates the spoke.</li>
<li>Spokes are never peered with each other: every spoke-to-spoke packet crosses the firewall, which logs it and needs a rule
for it (platform ADR-0043). Example: the portal backend → the gateway's APIM.</li>
<li>Peering is free to keep; traffic across it costs a little per GB.</li>
</ul>"""))

    s.append(("routing", "Routing: how a packet finds its way", f"""
<p class="lead">Azure gives every subnet <b>system routes</b> (its own VNet, peered VNets, internet). A <b>route table</b>
adds user-defined routes that win over them. Zava uses one to send everything that isn't local to the firewall.</p>
{fig(fig_route(), "An agent in the assistant's spoke calls a website: the default route sends it to the firewall, which checks its rules and translates it to the firewall's public IP (SNAT).")}
{table(["Subnet", "Route table", "Routes"], [
    ["every spoke subnet", "rt-&lt;wl&gt;-&lt;env&gt;-eus2-001", "0.0.0.0/0 → 10.100.0.4 (firewall)"],
    ["gateway APIM subnet", "rt-aigw-&lt;env&gt;-eus2-001-apim", "ApiManagement tag → Internet (APIM's control plane); rest → firewall"],
    ["hub jumpbox / private endpoints", "rt-hub-eus2-001", "0.0.0.0/0 → 10.100.0.4"],
    ["AzureFirewallSubnet", "(system routes)", "0.0.0.0/0 → Internet"]], mono_cols=(1, 2))}
<div class="callout warn"><b>Lab caveat:</b> when the lab is torn down the firewall is switched off; spokes then have no way out
(their default route points at an address with nothing behind it). That is expected — see the lifecycle diagram.</div>"""))

    s.append(("firewall", "The firewall and its rules", f"""
<p class="lead">The firewall (<code>afw-hub-eus2-001</code>, Basic SKU in the lab) is the only way out of a spoke and the only
way between spokes. Its rulebook is the <b>firewall policy</b> <code>afwp-hub-eus2-001</code>.</p>
{fig(fig_firewall(), "Network rules (addresses and ports) are checked before application rules (names like dev.azure.com); within each, lower priority numbers first. First match wins; no match = denied.")}
{table(["Group", "Priority", "File", "Examples"], [
    ["rcg-platform", "200", "platform.yaml", "jumpbox sign-in, build agents → Azure DevOps, Terraform registry, PyPI, npm, container images"],
    ["rcg-aigw", "300", "aigw.yaml", "APIM dependencies: Azure Monitor, Key Vault, Storage, SQL, Entra"],
    ["rcg-ska", "400", "ska.yaml", "Entra/Graph; build agents → ska private endpoints; agents → gateway :443"],
    ["rcg-portal", "500", "portal.yaml", "Container Apps platform, registry, Resource Manager, portal → gateway :443"]], mono_cols=(1, 2))}
<p>Rules name sources and destinations with <b>aliases</b> — <code>@nonprod</code>, <code>@prod</code>, <code>@devops</code>,
<code>@hub</code> — that turn into the pool ranges. Once vending has allocated each spoke's /22, rules are narrowed to it.
Teams change rules only by pull request to <code>platform/connectivity/firewall-rules/</code> (platform ADR-0038, 0213).</p>"""))

    s.append(("dns", "DNS and private endpoints", f"""
<p class="lead">A <b>private endpoint</b> gives an Azure service (Key Vault, Storage, Cosmos DB, Foundry…) an address
inside our network. The service's normal name must then resolve to that private address — that is the job of private DNS.</p>
{fig(fig_dns(), "The portal backend opens the gateway's Key Vault by its normal name. 1 ask the resolver · 2 resolver asks Azure DNS · 3 the name points to a privatelink zone · 4 the zone answers with the private endpoint's address · 5–6 the connection goes there through the firewall.")}
<ol>
<li>Every spoke's DNS server is the resolver's inbound address <code>10.100.0.228</code> (the hub).</li>
<li>The resolver asks Azure DNS (<code>168.63.129.16</code>), which can see the private DNS zones linked to the hub.</li>
<li>Public DNS says <code>kv-….vault.azure.net</code> is an alias of <code>kv-….privatelink.vaultcore.azure.net</code>.</li>
<li>Our private zone <code>privatelink.vaultcore.azure.net</code> holds an A record with the private endpoint's address.</li>
</ol>
<p><b>Who writes the A records?</b> Nobody by hand: Azure Policy (<code>Deploy-Private-DNS-Zones</code>, <code>Deploy-AIC-Pvt-DNS</code>)
sees each new private endpoint and adds its record to the central zone. That only happens once policy enforcement is on.</p>
<div class="callout">Why a resolver and not the firewall's DNS proxy? Firewall <b>Basic</b> has no DNS proxy, so spokes point at the
resolver directly. The resolver's inbound endpoint costs about $180 a month, which is why it is switched off with the lab.</div>"""))

    s.append(("private", "Public access, private access and monitoring", f"""
{table(["Kind of service", "How we reach it", "Example"], [
    ["Our PaaS resources", "private endpoint + private DNS; public access off", "Key Vault, Cosmos DB, Storage, Foundry, AI Search"],
    ["Injected services", "run inside our subnet", "APIM (internal mode in dev), Agent Service, Container Apps, build agents"],
    ["Microsoft public endpoints", "out through the firewall, allow-listed", "Entra sign-in, Azure Resource Manager, Azure DevOps"],
    ["Azure Monitor (logs)", "private link scope + private endpoint in the hub", "ampls-hub-eus2-001 → pep-ampls-hub-eus2-001 (snet-hub-pep)"]])}
<p>Monitoring needs <b>one</b> private link scope per network that shares DNS, so there is one in the hub for everyone. It
starts in Open mode (public still works) and switches ingestion to private-only once every workspace has joined.</p>"""))

    s.append(("flows", "Putting it together: real flows", f"""
<h3>The portal backend calls the AI gateway (spoke → spoke)</h3>
<p>Backend in <code>vnet-portal-dev</code> resolves <code>apim-aigw-dev-eus2-{SFX}.azure-api.net</code> through the resolver to APIM's
private address in <code>snet-aigw-dev-eus2-001-apim</code> → default route → firewall (rule <code>gateway-dev</code> in portal.yaml)
→ peering → APIM. APIM then checks the token and contract key.</p>
<h3>The assistant's agent calls the model (spoke → spoke)</h3>
<p>The agent runs in <code>snet-ska-dev-eus2-001-agent</code> → firewall (rule <code>agents-to-gateway-dev</code> in ska.yaml) → APIM in
the gateway spoke → APIM calls the model through the gateway's own private endpoint to Foundry.</p>
<h3>A build agent deploys Terraform</h3>
{fig(fig_build(), "Build agents reach Azure DevOps and Azure Resource Manager through the firewall; state storage through a private endpoint once bootstrap phase 2 has run.")}
<h3>An administrator signs in to a VM</h3>
<p>Azure portal → Bastion (<code>AzureBastionSubnet</code>) → jumpbox (<code>snet-hub-jumpbox</code>) with Entra sign-in — both off
by default and switched on only when needed.</p>"""))

    s.append(("calc", "Address calculator", """
<p>Type an address or a range. It shows the size, the usable addresses and exactly where it falls in Zava's plan
(spoke values are the illustrative allocations).</p>
<div class="calc">
  <div class="row"><input id="cidr-in" type="text" value="10.100.66.10" aria-label="IP address or CIDR range"><button id="cidr-go" type="button">Show</button>
  <button type="button" data-ex="10.100.66.10">APIM subnet address</button><button type="button" data-ex="10.100.0.228">resolver</button>
  <button type="button" data-ex="10.100.64.0/22">a spoke</button><button type="button" data-ex="10.100.0.0/22">the hub</button><button type="button" data-ex="10.100.64.0/18">non-prod pool</button></div>
  <div id="cidr-err" class="err"></div>
  <div id="cidr-out"></div>
</div>"""))

    s.append(("who", "Who builds what", table(["Layer", "Network pieces it creates"], [
        ["bootstrap", "DevOps spoke <code>vnet-devops-eus2-001</code> 10.100.4.0/22; later its peering and the state private endpoints (phase 2)"],
        ["platform / connectivity", "hub VNet and subnets, firewall + policy + rule groups, DNS resolver, ≈60 private DNS zones, AMPLS, AVNM and IP pools, Bastion/jumpbox (toggles)"],
        ["platform / governance", "policies that write private DNS records and audit/deny public exposure"],
        ["vending", "each spoke VNet (/22 from a pool), its DNS setting, the hub ↔ spoke peering, the route table"],
        ["landing zones", "their subnets, NSGs, private endpoints and the services inside"]])))

    s.append(("lab", "Lab profile vs production", table(["Topic", "Lab (Zava)", "Production (hospital)"], [
        ["Firewall", "Basic, switched off after a session", "Premium (TLS inspection, IDPS), always on"],
        ["DNS", "resolver inbound endpoint only", "inbound + outbound with forwarding to on-premises DNS"],
        ["Hybrid", "none; GatewaySubnet reserved", "ExpressRoute or VPN gateway to hospital sites"],
        ["DDoS", "policy audits only", "DDoS Network Protection"],
        ["Regions", "East US 2", "East US 2 + Central US (10.101.0.0/16) for DR"],
        ["Rules", "pool-wide aliases until narrowed", "one rule per spoke /22, reviewed by Network-Ops"]])))

    s.append(("terms", "Glossary", table(["Term", "Meaning"], [
        ["CIDR", "address/prefix notation for a range, e.g. 10.100.64.0/22"], ["VNet", "a private network in one Azure region"],
        ["Subnet", "a slice of a VNet's range where resources get addresses"], ["Peering", "a link between two VNets; not transitive"],
        ["Hub and spoke", "one shared VNet (hub) peered with one VNet per workload (spokes)"], ["UDR / route table", "custom routes that override Azure's defaults"],
        ["NSG", "allow/deny rules on a subnet"], ["SNAT", "the firewall replaces the private source address with its public one"],
        ["Private endpoint", "a private address in our network for an Azure service"], ["Private DNS zone", "DNS that answers only inside linked networks, e.g. privatelink.vaultcore.azure.net"],
        ["DNS resolver", "a managed DNS server reachable from the spokes (10.100.0.228)"], ["AVNM IPAM", "Azure's IP address manager: pools that hand out non-overlapping ranges"],
        ["AMPLS", "Azure Monitor private link scope: private access to log workspaces"], ["Delegation", "giving a subnet to one Azure service"]])))

    return s


def d13():
    s = sections()
    script = CALC_JS.replace("__BLOCKS__", json.dumps(plan_blocks()))
    return guide_page("13-network-guide.html", "Network guide — end to end",
                      "How Zava's network works, from what an IP address is to how a request crosses the hub — with the real names and ranges, animated figures and an address calculator.",
                      s, script=script,
                      sources="platform/connectivity (hub layout, firewall rules), vending (spokes), gateway and agent landing zone subnet layouts, platform ADR-0034–0043, 0067, 0082, 0084, 0213–0215.")
