/* AI gateway lab guide (from the Zava diagrams) — icons, animated flows, tooltips, details panel, scenario stepper.
   Works from file:// (no fetches). Icons are simplified stand-ins drawn in the spirit of the Azure
   architecture icon set, not the official artwork. */
(function () {
  "use strict";

  // ---------------------------------------------------------------- icon sprite (48 x 48 viewBox)
  const I = {
    test: '<path d="M18 4h12M20 4v14L8 40c-1 2 0 4 3 4h26c3 0 4-2 3-4L28 18V4" fill="#e7f4e7" stroke="#107c10" stroke-width="2.5"/><path d="M12 32h24" stroke="#107c10" stroke-width="2"/><circle cx="20" cy="37" r="2.5" fill="#107c10"/><circle cx="28" cy="35" r="2" fill="#107c10"/>',
    branch: '<circle cx="14" cy="10" r="5" fill="#0078d4"/><circle cx="14" cy="38" r="5" fill="#0078d4"/><circle cx="34" cy="14" r="5" fill="#8661c5"/><path d="M14 15v18M34 19c0 10-20 6-20 14" stroke="#6b7a8f" stroke-width="3" fill="none"/>',
    yaml: '<path d="M10 4h20l10 10v30H10z" fill="#fff" stroke="#8661c5" stroke-width="2.5"/><text x="24" y="33" font-size="11" font-weight="700" text-anchor="middle" fill="#8661c5" font-family="Segoe UI,Arial">yml</text>',
    model: '<circle cx="24" cy="24" r="19" fill="#1b1f24"/><path d="M14 30c4-12 16-12 20 0M17 20h14" stroke="#50e6ff" stroke-width="3" fill="none"/><circle cx="24" cy="15" r="3" fill="#fff"/>',
    mg: '<rect x="18" y="4" width="12" height="10" rx="2" fill="#0078d4"/><rect x="4" y="32" width="12" height="10" rx="2" fill="#50a7e8"/><rect x="18" y="32" width="12" height="10" rx="2" fill="#50a7e8"/><rect x="32" y="32" width="12" height="10" rx="2" fill="#50a7e8"/><path d="M24 14v9M10 32v-6h28v6M24 23v9" stroke="#6b7a8f" stroke-width="2" fill="none"/>',
    sub: '<circle cx="17" cy="20" r="10" fill="#fcd116"/><circle cx="17" cy="20" r="4" fill="#fff"/><path d="M25 25l15 15M33 33l4-4M37 37l4-4" stroke="#b8860b" stroke-width="4" stroke-linecap="round"/>',
    rg: '<rect x="6" y="8" width="36" height="32" rx="3" fill="none" stroke="#0078d4" stroke-width="3" stroke-dasharray="5 3"/><rect x="14" y="16" width="20" height="16" rx="2" fill="#50a7e8"/>',
    vnet: '<path d="M8 24l7-8M8 24l7 8M40 24l-7-8M40 24l-7 8" stroke="#2f8f4e" stroke-width="4" stroke-linecap="round" fill="none"/><circle cx="18" cy="24" r="3" fill="#2f8f4e"/><circle cx="24" cy="24" r="3" fill="#2f8f4e"/><circle cx="30" cy="24" r="3" fill="#2f8f4e"/>',
    snet: '<rect x="6" y="10" width="36" height="28" rx="2" fill="#eef8f1" stroke="#57a773" stroke-width="2"/><path d="M6 24h36M18 10v28M30 10v28" stroke="#57a773" stroke-width="1.5"/>',
    firewall: '<rect x="4" y="12" width="40" height="28" rx="2" fill="#d13438"/><path d="M4 21h40M4 30h40M14 12v9M28 12v9M20 21v9M36 21v9M14 30v10M30 30v10" stroke="#ffb3b5" stroke-width="1.6"/><path d="M28 4c4 4 7 6 3 10-1-2-3-3-4-2 1-3 0-5 1-8z" fill="#ff8c00"/>',
    fwpolicy: '<rect x="8" y="5" width="28" height="36" rx="2" fill="#fff" stroke="#d13438" stroke-width="2.5"/><path d="M14 14h16M14 20h16M14 26h10" stroke="#d13438" stroke-width="2"/><path d="M30 30l5 5 8-10" stroke="#107c10" stroke-width="3" fill="none"/>',
    dns: '<circle cx="24" cy="24" r="17" fill="#0078d4"/><path d="M7 24h34M24 7c-6 6-6 28 0 34M24 7c6 6 6 28 0 34" stroke="#bfe0f7" stroke-width="1.6" fill="none"/><rect x="11" y="30" width="26" height="12" rx="2" fill="#fff"/><text x="24" y="39.5" font-size="9" font-weight="700" text-anchor="middle" fill="#0078d4" font-family="Segoe UI,Arial">DNS</text>',
    dnszone: '<rect x="6" y="6" width="36" height="36" rx="4" fill="#e8f3fc" stroke="#0078d4" stroke-width="2"/><circle cx="24" cy="21" r="9" fill="none" stroke="#0078d4" stroke-width="2"/><path d="M15 21h18M24 12c-3 3-3 15 0 18M24 12c3 3 3 15 0 18" stroke="#0078d4" stroke-width="1.4" fill="none"/><path d="M14 36h20" stroke="#0078d4" stroke-width="2.5"/>',
    bastion: '<path d="M24 4l16 6v12c0 10-7 18-16 22C15 40 8 32 8 22V10z" fill="#0078d4"/><path d="M17 23l5 5 10-11" stroke="#fff" stroke-width="3.50" fill="none"/>',
    vm: '<rect x="4" y="8" width="40" height="26" rx="2" fill="#0078d4"/><rect x="8" y="12" width="32" height="18" fill="#50e6ff"/><path d="M18 42h12M24 34v8" stroke="#6b7a8f" stroke-width="3"/>',
    nsg: '<path d="M24 4l17 6v12c0 11-7 19-17 22C14 41 7 33 7 22V10z" fill="#2f8f4e"/><path d="M15 22h18M15 28h18M15 16h18" stroke="#c8ebd2" stroke-width="2.4"/>',
    route: '<rect x="4" y="8" width="40" height="32" rx="3" fill="#e8f3fc" stroke="#0078d4" stroke-width="2"/><path d="M10 30h16l8-12M28 18h6v6" stroke="#0078d4" stroke-width="3" fill="none"/>',
    pep: '<circle cx="24" cy="24" r="18" fill="#e8f3fc" stroke="#0078d4" stroke-width="2"/><path d="M14 24h20" stroke="#0078d4" stroke-width="3"/><circle cx="14" cy="24" r="4" fill="#0078d4"/><circle cx="34" cy="24" r="4" fill="#2f8f4e"/>',
    avnm: '<circle cx="24" cy="10" r="6" fill="#0078d4"/><circle cx="10" cy="36" r="6" fill="#2f8f4e"/><circle cx="38" cy="36" r="6" fill="#2f8f4e"/><path d="M24 16l-11 15M24 16l11 15M16 36h16" stroke="#6b7a8f" stroke-width="2.5"/><circle cx="24" cy="29" r="5" fill="#fff" stroke="#6b7a8f" stroke-width="2"/>',
    ipam: '<rect x="5" y="7" width="38" height="34" rx="3" fill="#eef8f1" stroke="#2f8f4e" stroke-width="2"/><path d="M11 16h26M11 24h18M11 32h22" stroke="#2f8f4e" stroke-width="3"/>',
    ampls: '<rect x="5" y="10" width="38" height="28" rx="3" fill="#e8f3fc" stroke="#0078d4" stroke-width="2"/><path d="M10 31l7-8 6 5 8-11 7 6" stroke="#0078d4" stroke-width="2.5" fill="none"/><rect x="30" y="2" width="14" height="12" rx="2" fill="#6b7a8f"/><path d="M33 6v-2a4 4 0 018 0v2" stroke="#6b7a8f" stroke-width="2" fill="none"/>',
    loganalytics: '<rect x="5" y="5" width="38" height="38" rx="4" fill="#0078d4"/><rect x="12" y="26" width="5" height="10" fill="#fff"/><rect x="21" y="18" width="5" height="18" fill="#fff"/><rect x="30" y="12" width="5" height="24" fill="#fff"/>',
    appinsights: '<circle cx="24" cy="19" r="13" fill="#8661c5"/><rect x="18" y="32" width="12" height="9" rx="2" fill="#6b4ea8"/><path d="M18 19l4 4 8-9" stroke="#fff" stroke-width="3" fill="none"/>',
    monitor: '<circle cx="24" cy="24" r="18" fill="#0078d4"/><path d="M10 26h7l4-9 6 16 4-7h7" stroke="#fff" stroke-width="3" fill="none"/>',
    alert: '<path d="M24 5l20 36H4z" fill="#c27a00"/><rect x="22" y="17" width="4" height="13" fill="#fff"/><rect x="22" y="33" width="4" height="4" fill="#fff"/>',
    policy: '<path d="M10 4h20l10 10v30H10z" fill="#fff" stroke="#0078d4" stroke-width="2.5"/><path d="M30 4v10h10" fill="none" stroke="#0078d4" stroke-width="2.5"/><path d="M16 27l6 6 11-13" stroke="#107c10" stroke-width="3.50" fill="none"/>',
    defender: '<path d="M24 3l18 7v13c0 11-8 19-18 22C14 42 6 34 6 23V10z" fill="#0078d4"/><path d="M24 9v30c-7-3-12-9-12-17v-9z" fill="#50a7e8"/>',
    budget: '<circle cx="24" cy="24" r="18" fill="#fcd116"/><text x="24" y="31" font-size="20" font-weight="700" text-anchor="middle" fill="#8a6100" font-family="Segoe UI,Arial">$</text>',
    entra: '<path d="M24 4L6 30l18 14 18-14z" fill="#0078d4"/><path d="M24 4L13 30h22z" fill="#50a7e8"/><path d="M24 4v40" stroke="#fff" stroke-width="1.2"/>',
    group: '<circle cx="17" cy="16" r="7" fill="#0078d4"/><circle cx="32" cy="18" r="6" fill="#50a7e8"/><path d="M4 40c0-9 6-15 13-15s13 6 13 15z" fill="#0078d4"/><path d="M24 40c1-8 4-13 8-13 6 0 11 5 11 13z" fill="#50a7e8"/>',
    user: '<circle cx="24" cy="15" r="9" fill="#0078d4"/><path d="M8 44c0-11 7-18 16-18s16 7 16 18z" fill="#0078d4"/>',
    app: '<rect x="6" y="6" width="36" height="36" rx="5" fill="#0078d4"/><rect x="12" y="12" width="10" height="10" fill="#fff"/><rect x="26" y="12" width="10" height="10" fill="#bfe0f7"/><rect x="12" y="26" width="10" height="10" fill="#bfe0f7"/><rect x="26" y="26" width="10" height="10" fill="#fff"/>',
    uami: '<rect x="4" y="9" width="40" height="30" rx="4" fill="#038387"/><circle cx="17" cy="21" r="5" fill="#fff"/><path d="M9 34c0-6 4-9 8-9s8 3 8 9z" fill="#fff"/><path d="M29 18h10M29 24h10M29 30h7" stroke="#bff0f0" stroke-width="2.4"/>',
    keyvault: '<circle cx="24" cy="24" r="19" fill="#fcd116"/><circle cx="24" cy="24" r="13" fill="none" stroke="#8a6100" stroke-width="2"/><circle cx="24" cy="20" r="4" fill="#8a6100"/><rect x="22" y="22" width="4" height="10" fill="#8a6100"/>',
    storage: '<rect x="4" y="8" width="40" height="32" rx="3" fill="#0078d4"/><path d="M4 18h40M4 29h40M17 8v32M31 8v32" stroke="#bfe0f7" stroke-width="1.8"/>',
    cosmos: '<circle cx="24" cy="24" r="12" fill="#0078d4"/><ellipse cx="24" cy="24" rx="21" ry="7" fill="none" stroke="#50a7e8" stroke-width="3" transform="rotate(-25 24 24)"/><circle cx="38" cy="14" r="3" fill="#50e6ff"/>',
    eventhub: '<rect x="4" y="8" width="40" height="32" rx="3" fill="#0078d4"/><path d="M12 16h24M12 24h24M12 32h24" stroke="#fff" stroke-width="3"/><circle cx="12" cy="16" r="2.5" fill="#50e6ff"/><circle cx="12" cy="24" r="2.5" fill="#50e6ff"/><circle cx="12" cy="32" r="2.5" fill="#50e6ff"/>',
    logicapp: '<rect x="4" y="4" width="40" height="40" rx="5" fill="#0078d4"/><rect x="10" y="10" width="10" height="8" rx="1.5" fill="#fff"/><rect x="28" y="20" width="10" height="8" rx="1.5" fill="#fff"/><rect x="10" y="30" width="10" height="8" rx="1.5" fill="#fff"/><path d="M20 14h4v20h-4M24 24h4" stroke="#fff" stroke-width="2" fill="none"/>',
    apim: '<path d="M14 36a10 10 0 01-1-20 13 13 0 0125-3 9 9 0 011 23z" fill="#0078d4"/><path d="M17 27l5-5-5-5M31 17l-5 5 5 5" stroke="#fff" stroke-width="2.8" fill="none"/><path d="M14 42h20" stroke="#50a7e8" stroke-width="3"/>',
    apic: '<rect x="6" y="5" width="36" height="38" rx="3" fill="#0078d4"/><path d="M13 14h22M13 22h22M13 30h14" stroke="#fff" stroke-width="2.6"/><circle cx="34" cy="34" r="6" fill="#50e6ff"/>',
    openai: '<path d="M24 4l17 10v20L24 44 7 34V14z" fill="#1b1f24"/><circle cx="24" cy="24" r="9" fill="none" stroke="#fff" stroke-width="3"/><circle cx="24" cy="24" r="3" fill="#fff"/>',
    foundry: '<path d="M24 3l18 10.5v21L24 45 6 34.5v-21z" fill="#8661c5"/><path d="M24 12l9 5v10l-9 5-9-5V17z" fill="#fff"/><circle cx="24" cy="22" r="3.50" fill="#8661c5"/>',
    project: '<rect x="6" y="9" width="36" height="30" rx="4" fill="#f6f1fd" stroke="#8661c5" stroke-width="2.5"/><path d="M6 17h36" stroke="#8661c5" stroke-width="2.5"/><circle cx="14" cy="28" r="3" fill="#8661c5"/><path d="M20 28h15" stroke="#8661c5" stroke-width="2.5"/>',
    agent: '<rect x="9" y="12" width="30" height="24" rx="8" fill="#8661c5"/><circle cx="19" cy="24" r="3.50" fill="#fff"/><circle cx="29" cy="24" r="3.50" fill="#fff"/><path d="M24 5v7M14 40h20" stroke="#8661c5" stroke-width="3"/><circle cx="24" cy="5" r="2.5" fill="#8661c5"/>',
    language: '<rect x="4" y="8" width="30" height="22" rx="4" fill="#0078d4"/><path d="M12 30l-2 8 9-8" fill="#0078d4"/><rect x="18" y="20" width="26" height="18" rx="4" fill="#50a7e8"/><path d="M11 16h16M11 22h10M24 28h14" stroke="#fff" stroke-width="2.4"/>',
    safety: '<path d="M24 4l17 6v12c0 11-7 19-17 22C14 41 7 33 7 22V10z" fill="#8661c5"/><path d="M17 23l5 5 10-11" stroke="#fff" stroke-width="3.50" fill="none"/>',
    search: '<circle cx="20" cy="20" r="13" fill="none" stroke="#0078d4" stroke-width="5"/><path d="M30 30l12 12" stroke="#0078d4" stroke-width="6" stroke-linecap="round"/><circle cx="20" cy="20" r="6" fill="#50e6ff"/>',
    acr: '<rect x="4" y="14" width="40" height="26" rx="3" fill="#0078d4"/><path d="M4 22h40" stroke="#50e6ff" stroke-width="2"/><rect x="10" y="6" width="12" height="10" rx="1" fill="#50a7e8"/><rect x="26" y="6" width="12" height="10" rx="1" fill="#50a7e8"/>',
    appconfig: '<rect x="5" y="5" width="38" height="38" rx="5" fill="#0078d4"/><path d="M14 12v24M24 12v24M34 12v24" stroke="#bfe0f7" stroke-width="2"/><rect x="10" y="16" width="8" height="5" rx="1.5" fill="#fff"/><rect x="20" y="27" width="8" height="5" rx="1.5" fill="#fff"/><rect x="30" y="19" width="8" height="5" rx="1.5" fill="#fff"/>',
    containerapps: '<path d="M24 3l9 5v10l-9 5-9-5V8z" fill="#0078d4"/><path d="M14 22l9 5v10l-9 5-9-5V27z" fill="#50a7e8"/><path d="M34 22l9 5v10l-9 5-9-5V27z" fill="#50a7e8"/>',
    swa: '<rect x="4" y="8" width="40" height="32" rx="3" fill="#0078d4"/><path d="M4 16h40" stroke="#50e6ff" stroke-width="2"/><path d="M17 23l-5 5 5 5M31 23l5 5-5 5M26 21l-4 15" stroke="#fff" stroke-width="2.6" fill="none"/>',
    devops: '<path d="M7 34V14l10-6 18 6V32l-18 8z" fill="#0078d4"/><path d="M17 8v32M35 14l-18 6" stroke="#bfe0f7" stroke-width="2"/>',
    pipeline: '<circle cx="10" cy="24" r="6" fill="#0078d4"/><circle cx="38" cy="24" r="6" fill="#107c10"/><path d="M16 24h16" stroke="#6b7a8f" stroke-width="3"/><path d="M28 18l6 6-6 6" stroke="#6b7a8f" stroke-width="3" fill="none"/><circle cx="24" cy="10" r="4" fill="#50a7e8"/><path d="M24 14v10" stroke="#6b7a8f" stroke-width="2"/>',
    repo: '<circle cx="14" cy="10" r="5" fill="#d13438"/><circle cx="14" cy="38" r="5" fill="#d13438"/><circle cx="34" cy="18" r="5" fill="#d13438"/><path d="M14 15v18M34 23c0 8-20 6-20 10" stroke="#d13438" stroke-width="3" fill="none"/>',
    pool: '<rect x="5" y="8" width="38" height="32" rx="3" fill="#0078d4"/><circle cx="16" cy="20" r="4" fill="#fff"/><circle cx="32" cy="20" r="4" fill="#fff"/><circle cx="16" cy="31" r="4" fill="#fff"/><circle cx="32" cy="31" r="4" fill="#50e6ff"/>',
    state: '<path d="M8 12c0-4 32-4 32 0v24c0 4-32 4-32 0z" fill="#0078d4"/><ellipse cx="24" cy="12" rx="16" ry="4" fill="#50a7e8"/><text x="24" y="33" font-size="11" font-weight="700" text-anchor="middle" fill="#fff" font-family="Segoe UI,Arial">tf</text>',
    internet: '<circle cx="24" cy="24" r="18" fill="none" stroke="#6b7a8f" stroke-width="2.5"/><path d="M6 24h36M24 6c-7 7-7 29 0 36M24 6c7 7 7 29 0 36" stroke="#6b7a8f" stroke-width="2" fill="none"/>',
    sharepoint: '<circle cx="20" cy="16" r="11" fill="#036c70"/><circle cx="31" cy="26" r="9" fill="#1a9ba1"/><circle cx="20" cy="34" r="8" fill="#37c6d0"/><rect x="4" y="16" width="18" height="18" rx="2" fill="#03787c"/><text x="13" y="30" font-size="12" font-weight="700" text-anchor="middle" fill="#fff" font-family="Segoe UI,Arial">S</text>',
    approval: '<circle cx="24" cy="24" r="18" fill="#107c10"/><path d="M15 24l6 6 12-13" stroke="#fff" stroke-width="4" fill="none"/>',
    lock: '<rect x="10" y="20" width="28" height="22" rx="3" fill="#6b7a8f"/><path d="M16 20v-6a8 8 0 0116 0v6" stroke="#6b7a8f" stroke-width="4" fill="none"/><circle cx="24" cy="31" r="3" fill="#fff"/>',
    cost: '<rect x="6" y="8" width="36" height="32" rx="4" fill="#107c10"/><text x="24" y="31" font-size="18" font-weight="700" text-anchor="middle" fill="#fff" font-family="Segoe UI,Arial">$</text>',
    clock: '<circle cx="24" cy="24" r="18" fill="#fff" stroke="#0078d4" stroke-width="3"/><path d="M24 13v12l8 5" stroke="#0078d4" stroke-width="3" fill="none"/>',
    tag: '<path d="M6 6h18l18 18-18 18L6 24z" fill="#0078d4"/><circle cx="15" cy="15" r="4" fill="#fff"/>',
    doc: '<path d="M10 4h20l10 10v30H10z" fill="#fff" stroke="#6b7a8f" stroke-width="2.5"/><path d="M16 20h16M16 27h16M16 34h10" stroke="#6b7a8f" stroke-width="2"/>',
    exemption: '<path d="M10 4h20l10 10v30H10z" fill="#fff" stroke="#c27a00" stroke-width="2.5"/><circle cx="25" cy="28" r="8" fill="none" stroke="#c27a00" stroke-width="2.5"/><path d="M19 34l12-12" stroke="#c27a00" stroke-width="2.5"/>',
  };
  function injectSprite() {
    const ns = "http://www.w3.org/2000/svg";
    const s = document.createElementNS(ns, "svg");
    s.setAttribute("width", "0"); s.setAttribute("height", "0"); s.style.position = "absolute";
    s.innerHTML = Object.entries(I).map(([k, v]) => `<symbol id="i-${k}" viewBox="0 0 48 48">${v}</symbol>`).join("");
    document.body.prepend(s);
  }
  window.AIC_ICONS = Object.keys(I);

  // ---------------------------------------------------------------- packets along flows
  const state = { playing: true, speed: 1, active: null, last: 0 };
  let packets = [];
  function buildPackets(svg) {
    const layer = svg.querySelector("g.pkts") || svg.appendChild(document.createElementNS("http://www.w3.org/2000/svg", "g"));
    layer.setAttribute("class", "pkts");
    svg.querySelectorAll("path.flow").forEach((p) => {
      if (p.classList.contains("static")) return;
      const len = p.getTotalLength();
      if (!len) return;
      const kind = ["data", "dns", "log", "mgmt", "egress", "peer", "id"].find((k) => p.classList.contains(k)) || "data";
      const n = Math.max(1, Math.min(4, Math.round(len / 260)));
      const speed = parseFloat(p.dataset.speed || "70"); // px per second
      const two = p.dataset.both === "1";
      for (let i = 0; i < n; i++) {
        const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        c.setAttribute("r", kind === "peer" ? "3.50" : "4");
        c.setAttribute("class", "pkt " + kind);
        layer.appendChild(c);
        packets.push({ c, p, len, off: (len / n) * i, speed, rev: two && i % 2 === 1, id: p.id, main: svg.dataset.main === "1" });
      }
    });
  }
  function tick(ts) {
    const dt = state.last ? (ts - state.last) / 1000 : 0;
    state.last = ts;
    for (const k of packets) {
      if (state.playing) {
        k.off = (k.off + dt * k.speed * state.speed) % k.len;
        const d = k.rev ? k.len - k.off : k.off;
        const pt = k.p.getPointAtLength(d);
        k.c.setAttribute("cx", pt.x.toFixed(1));
        k.c.setAttribute("cy", pt.y.toFixed(1));
      }
      // packets of flows outside the current step are hidden even while paused
      const show = !k.main || !state.active || state.active.has(k.id);
      k.c.style.display = show ? "" : "none";
    }
    requestAnimationFrame(tick);
  }

  // ---------------------------------------------------------------- tooltip + details
  function parseProps(el) {
    try { return el.dataset.props ? JSON.parse(el.dataset.props) : []; } catch (e) { return []; }
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
  let tipEl = null;
  function setupInteract(svg) {
    if (!tipEl) { tipEl = document.createElement("div"); tipEl.className = "tip"; document.body.appendChild(tipEl); }
    const tip = tipEl;
    const details = document.getElementById("details");
    svg.addEventListener("mousemove", (e) => {
      const el = e.target.closest("[data-title]");
      if (!el) { tip.style.display = "none"; return; }
      const props = parseProps(el).slice(0, 4);
      tip.innerHTML = `<b>${esc(el.dataset.title)}</b>` + props.map(([k, v]) => `<div><span class="k">${esc(k)}:</span> <span class="m">${esc(v)}</span></div>`).join("");
      tip.style.display = "block";
      const x = Math.min(e.clientX + 14, window.innerWidth - 350);
      tip.style.left = x + "px"; tip.style.top = (e.clientY + 14) + "px";
    });
    svg.addEventListener("mouseleave", () => (tip.style.display = "none"));
    svg.addEventListener("click", (e) => {
      const el = e.target.closest("[data-title]");
      if (!el || !details) return;
      const props = parseProps(el);
      details.innerHTML = `<div class="d-title">${esc(el.dataset.title)}</div><div class="d-kind">${esc(el.dataset.kind || "")}</div>` +
        (props.length ? `<table>${props.map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join("")}</table>` : `<div class="hint">No values recorded.</div>`);
    });
  }

  // ---------------------------------------------------------------- walkthrough (one implementation for every diagram page)
  // Controls in the side panel: ◀ Previous / Next ▶, "Step 3 of 9", a click on a step in the list, ▶ Play (auto-advance),
  // Show all. Keyboard: ← → step, Esc shows all. The URL hash #step-3 restores a step (and links can point at one).
  // Only the step's elements stay lit; everything else dims; the step's explanation is shown in the panel.
  function setupScenario(svg) {
    const data = document.getElementById("scenario");
    const list = document.getElementById("steps");
    if (!data || !list) return;
    const steps = JSON.parse(data.textContent);
    const n = steps.length;
    const now = document.getElementById("wt-now"), count = document.getElementById("wt-count");
    const prev = document.getElementById("wt-prev"), next = document.getElementById("wt-next");
    const play = document.getElementById("btn-tour"), reset = document.getElementById("btn-all");
    const overview = now ? now.innerHTML : "";
    let cur = -1, timer = null;
    list.innerHTML = steps.map((s, i) => `<li><button type="button" data-i="${i}"><span class="n">${i + 1}</span>${esc(s.title)}</button></li>`).join("");
    const items = [...list.children];
    const all = [...svg.querySelectorAll("[data-id]")];
    const boxes = all.filter((el) => el.classList.contains("hit"));
    // Text and badges drawn on top of a box (no id of their own) fade together with that box.
    const loose = [...svg.children].filter((el) => ["text", "g"].includes(el.tagName.toLowerCase()) && !el.dataset.id && !el.classList.contains("flows") && !el.classList.contains("pkts") && !el.classList.contains("keep"));
    const owner = new Map();
    function rectOf(el) {
      const r = el.querySelector && el.querySelector(":scope > rect");
      return r ? { x: +r.getAttribute("x"), y: +r.getAttribute("y"), width: +r.getAttribute("width"), height: +r.getAttribute("height") } : null;
    }
    function paint(i) {
      if (i < 0) {
        all.forEach((el) => el.classList.remove("dim", "focus"));
        loose.forEach((el) => el.classList.remove("dim"));
        state.active = null; return;
      }
      const s = steps[i];
      const focus = new Set([...(s.focus || []), ...(s.flows || [])]);
      // Contents of a highlighted box stay readable (not for management groups, subscriptions and the tenant,
      // which hold almost everything).
      const open = all.filter((el) => focus.has(el.dataset.id) && el.classList.contains("hit") && !/^(Management group|Subscription|Entra tenant|Azure region)$/.test(el.dataset.kind || "")).map(rectOf).filter(Boolean);
      const inside = (el) => {
        if (el.tagName.toLowerCase() === "path") return false;
        const r = rectOf(el) || el.getBBox();
        const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
        return open.some((o) => cx > o.x && cx < o.x + o.width && cy > o.y && cy < o.y + o.height);
      };
      all.forEach((el) => {
        const on = focus.has(el.dataset.id);
        el.classList.toggle("dim", !on && !el.classList.contains("keep") && !inside(el));
        el.classList.toggle("focus", on);
      });
      loose.forEach((el) => {
        if (!owner.has(el)) {
          const b = el.getBBox(), cx = b.x + Math.min(b.width / 2, 8), cy = b.y + b.height / 2;
          let best = null, area = Infinity;
          boxes.forEach((c) => {
            const q = rectOf(c);
            if (q && cx > q.x && cx < q.x + q.width && cy > q.y && cy < q.y + q.height && q.width * q.height < area) { best = c; area = q.width * q.height; }
          });
          owner.set(el, best);
        }
        const c = owner.get(el);
        el.classList.toggle("dim", !c || c.classList.contains("dim"));
      });
      state.active = new Set(s.flows || []);
    }
    function setHash(i) {
      const url = location.pathname + location.search + (i < 0 ? "" : "#step-" + (i + 1));
      try { history.replaceState(null, "", url); } catch (e) { /* file:// in some browsers: keep the old hash */ }
    }
    function show(i, keepHash) {
      cur = Math.max(-1, Math.min(n - 1, i));
      items.forEach((li, j) => { li.classList.toggle("active", j === cur); li.firstChild.setAttribute("aria-current", j === cur ? "step" : "false"); });
      paint(cur);
      if (count) count.textContent = cur < 0 ? n + " steps" : "Step " + (cur + 1) + " of " + n;
      if (prev) prev.disabled = cur < 0;
      if (next) next.disabled = cur >= n - 1;
      if (now) {
        if (cur < 0) now.innerHTML = overview;
        else {
          const s = steps[cur];
          now.innerHTML = `<b>${cur + 1} · ${esc(s.title)}</b>${esc(s.text)}` +
            (s.link ? `<a class="wt-link" href="${esc(s.link)}">${esc(s.linkText || "Read more below ↓")}</a>` : "");
        }
      }
      document.body.classList.toggle("walking", cur >= 0);
      if (!keepHash) setHash(cur);
    }
    function stop() { if (timer) { clearInterval(timer); timer = null; } if (play) { play.classList.remove("on"); play.textContent = "▶ Play"; } }
    function go(i) { stop(); show(i); }
    list.addEventListener("click", (e) => { const b = e.target.closest("button[data-i]"); if (b) go(+b.dataset.i === cur ? -1 : +b.dataset.i); });
    if (prev) prev.addEventListener("click", () => go(cur - 1));
    if (next) next.addEventListener("click", () => go(cur + 1));
    if (reset) reset.addEventListener("click", () => go(-1));
    if (play) play.addEventListener("click", () => {
      if (timer) { stop(); return; }
      play.classList.add("on"); play.textContent = "❚❚ Stop";
      show(cur < 0 || cur >= n - 1 ? 0 : cur + 1);
      timer = setInterval(() => { if (cur + 1 >= n) stop(); else show(cur + 1); }, 5000);
    });
    // Keyboard: only while the diagram is on screen and nobody is typing.
    const layout = svg.closest("main.layout") || svg;
    document.addEventListener("keydown", (e) => {
      if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      const t = e.target, tag = (t.tagName || "").toLowerCase();
      if (tag === "input" || tag === "textarea" || tag === "select" || t.isContentEditable) return;
      const r = layout.getBoundingClientRect();
      if (r.bottom < 60 || r.top > innerHeight - 60) return;
      if (e.key === "ArrowRight") { e.preventDefault(); go(cur + 1); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); go(cur - 1); }
      else if (e.key === "Escape" && cur >= 0) { e.preventDefault(); go(-1); }
    });
    function fromHash() {
      const m = /^#step-(\d+)$/.exec(location.hash);
      if (m && +m[1] >= 1 && +m[1] <= n) { stop(); show(+m[1] - 1, true); return true; }
      return false;
    }
    addEventListener("hashchange", fromHash);
    if (!fromHash()) show(-1, true);
  }

  // ---------------------------------------------------------------- toolbar
  function setupToolbar() {
    const play = document.getElementById("btn-play");
    if (play) play.addEventListener("click", () => { state.playing = !state.playing; play.textContent = state.playing ? "❚❚ Pause flows" : "▶ Play flows"; });
    const speed = document.getElementById("rng-speed");
    if (speed) speed.addEventListener("input", () => (state.speed = parseFloat(speed.value)));
    const vals = document.getElementById("btn-vals");
    if (vals) vals.addEventListener("click", () => { document.body.classList.toggle("novals"); vals.classList.toggle("on", !document.body.classList.contains("novals")); });
    const fit = document.getElementById("btn-fit");
    if (fit) fit.addEventListener("click", () => { const st = document.querySelector(".stage"); st.classList.toggle("actual"); fit.textContent = st.classList.contains("actual") ? "Fit to width" : "Actual size"; });
    const theme = document.getElementById("btn-theme");
    if (theme) theme.addEventListener("click", () => {
      const r = document.documentElement;
      const dark = r.dataset.theme ? r.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
      r.dataset.theme = dark ? "light" : "dark";
      try { localStorage.setItem("aic-theme", r.dataset.theme); } catch (e) { /* storage unavailable */ }
    });
    try { const t = localStorage.getItem("aic-theme"); if (t) document.documentElement.dataset.theme = t; } catch (e) { /* ignore */ }
  }

  // ---------------------------------------------------------------- navigation bar: top link + current-section crumb
  function setupNav() {
    const bar = document.querySelector("nav.bar");
    if (!bar) return;
    const setH = () => document.documentElement.style.setProperty("--barh", bar.offsetHeight + "px");
    setH();
    addEventListener("resize", setH);
    document.querySelectorAll('a[href="#top"]').forEach((a) => a.addEventListener("click", (e) => {
      e.preventDefault();
      scrollTo({ top: 0, behavior: "smooth" });
    }));
    const toc = document.querySelector("nav.toc");
    const sect = document.getElementById("bar-sect");
    if (!toc || !sect) return;
    const items = [...toc.querySelectorAll('a[href^="#"]')]
      .map((a) => [a, document.getElementById(decodeURIComponent(a.getAttribute("href").slice(1)))])
      .filter((x) => x[1]);
    let last = null, pending = false;
    function spy() {
      pending = false;
      const y = bar.offsetHeight + 24;
      let cur = null;
      for (const [a, el] of items) { if (el.getBoundingClientRect().top <= y) cur = a; else break; }
      if (cur === last) return;
      if (last) last.classList.remove("cur");
      last = cur;
      bar.classList.toggle("in-sect", !!cur);
      sect.hidden = !cur;
      sect.textContent = "";
      if (!cur) return;
      cur.classList.add("cur");
      const link = document.createElement("a");
      link.href = cur.getAttribute("href");
      link.textContent = cur.textContent;
      link.title = "Current section: " + cur.textContent;
      sect.appendChild(link);
      // keep the highlighted entry visible in a scrolling sidebar (never scroll the page itself)
      if (getComputedStyle(toc).position === "sticky" && toc.scrollHeight > toc.clientHeight) {
        const t = cur.offsetTop, b = t + cur.offsetHeight;
        if (t < toc.scrollTop + 30 || b > toc.scrollTop + toc.clientHeight - 30) toc.scrollTop = t - toc.clientHeight / 3;
      }
    }
    addEventListener("scroll", () => { if (!pending) { pending = true; requestAnimationFrame(spy); } }, { passive: true });
    spy();
  }

  document.addEventListener("DOMContentLoaded", () => {
    injectSprite();
    setupToolbar();
    setupNav();
    const svgs = [...document.querySelectorAll("svg.dg")];
    if (!svgs.length) return;
    const main = document.getElementById("scenario") ? svgs[0] : null;
    if (main) main.dataset.main = "1";
    svgs.forEach((svg) => { buildPackets(svg); setupInteract(svg); });
    if (main) setupScenario(main);
    requestAnimationFrame(tick);
  });
})();
