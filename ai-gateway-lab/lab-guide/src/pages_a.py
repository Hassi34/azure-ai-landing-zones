"""Pages 02 personas and repos, 03 architecture, 08 onboarding an app (diagram pages)."""
from lib import D, page, ESC
from data import (LAB, TENANT, SUB, ADO, PERSONAS, REPOS, NET, DNS, RES, SHARED, PIPELINES, ADO_ENVS, ENTRA_APPS,
                  PIPELINE_IDS, RUNTIME_IDS, POLICY, ONBOARDING_YAML, COMPROMISES, TESTS, PROJECT_OF, RELEASE, PII)
from kit import pg, adr, term, test_link, table, call, check, talk, labprod, pill, cmd, kv, steps_ol, figure


# ------------------------------------------------------------------ helpers
def card(d, id_, x, y, w, icon, label, val=None, lines=(), props=None, kind="Resource", bold=True):
    """Node with the icon on the left and up to several text lines: label (t-label), val (t-val), lines (t-small)."""
    rows = [("t-label", label)] + ([("t-val", val)] if val else []) + [("t-small", s) for s in lines]
    h = max(28, 11 + 13 * len(rows))
    d.box[id_] = (x, y, w, h)
    g = [f'<g {D._attrs(id_, label, kind, props, "node")}>',
         f'<rect class="tile" x="{x}" y="{y}" width="{w}" height="{h}" rx="5"/>',
         f'<use href="#i-{icon}" x="{x + 6}" y="{y + 6}" width="22" height="22"/>']
    for i, (cls, s) in enumerate(rows):
        wt = ' font-weight="600"' if (i == 0 and bold) else ""
        g.append(f'<text class="{cls}" x="{x + 32}" y="{y + 15 + 13 * i}"{wt}>{ESC(s)}</text>')
    g.append("</g>")
    d.front.append("".join(g))
    return h


def hline(d, x1, x2, y):
    d.raw(f'<path class="wire" d="M{x1},{y} H{x2}" stroke-dasharray="2 4" opacity=".55"/>', layer="back")


def vline(d, x, y1, y2):
    d.raw(f'<path class="wire" d="M{x},{y1} V{y2}" stroke-dasharray="3 5" opacity=".45"/>', layer="back")


PERS = {p[0]: p for p in PERSONAS}
PIPE = {p[0]: p for p in PIPELINES}
ENVS = dict(ADO_ENVS)
REPO = {r["key"]: r for r in REPOS}
# A repo's pipelines, read from PIPELINES (the source of truth: lab-up / lab-down, each with environment dev | prod).
REPO_PIPES = {r["key"]: [p[0] for p in PIPELINES if p[1] == r["name"]] for r in REPOS}
# Short triggers for the diagram rows (the full trigger is in the hover details and the table below the diagram).
PIPE_SHORT = {"lab-up": "manual · dev|prod · platformOnly", "lab-down": "02:00 + manual · both|dev|prod",
              "agent-staff-assistant-up": "after lab-up · auto|dev|prod",
              "agent-staff-assistant-down": "01:30 + manual · both|dev|prod"}
# The two Azure DevOps projects (ADR-047), by name.
PRJ = {p_["name"]: p_ for p_ in ADO["projects"]}
# The twelve pipeline identities (PIPELINE_IDS also has a last row "(all twelve)" for the right they share).
PIDS = [p for p in PIPELINE_IDS if not p[0].startswith("(")]
PIDS_ALL = [p for p in PIPELINE_IDS if p[0].startswith("(")]
# The gateway's private address: an IP of its private endpoint in hub snet-pe, new at every lab-up (the template's
# input gateway_subnet_cidr is that subnet, because the IP changes).
GW_SNET = {e: NET[e]["hub"]["subnets"][1][1] for e in ("dev", "prod")}
GW_IP = {e: f"an IP in {GW_SNET[e]}" for e in ("dev", "prod")}
# not in data.py yet: the real top-level layout of the three repositories (folders as in the code, release v1.0.0).
LAYOUT = {
    "platform": [("bootstrap/", "run from your laptop (once, then to vend a workload): resource groups, state, 12 pipeline "
                                "identities and their rights, registry, the platform's Azure DevOps project and one per agent workload "
                                "(ADR-047, ADR-052), connections, environments, pipelines"),
                 ("stacks/", "governance (shared) · network · monitoring · identity · ai-services · gateway — one state each"),
                 ("modules/", "11 modules: naming, network-hub, private-dns, monitoring, usage-pipeline, foundry, deid-service, apim-gateway, "
                              f"gateway-entra-app, governance, agent-landing-zone (naming and the template are released by the tag {RELEASE})"),
                 ("functions/", "usage-ledger: the optional usage pipeline's function (ADR-051)"),
                 ("pipelines/", "this repo's CI, CD, lab-up, lab-down + the shared templates (templates/stages, jobs, steps)"),
                 ("environments/", "dev/ and prod/ <stack>.tfvars, shared/governance.tfvars: non-secret values only"),
                 ("scripts/", "Python pipeline scripts (terraform_stack.py, lab_state.py, …) and the T2, T7, T9–T13 checks"),
                 ("docs/adr/", "ADR-028 to ADR-036, ADR-047, ADR-049 to ADR-053")],
    "gwcfg": [("onboarding/", "dev/ and prod/: landing-zones/<landing_zone>.yaml (one per landing zone) and one <app>.yaml per "
                              "agent · schema.json, landing-zone.schema.json · examples/ (landing-zones/sta.yaml, staff-assistant.yaml, "
                              "staff-assistant-foundry.yaml)"),
              ("stacks/", "landing-zone (one state per landing zone per env: peerings, DNS links) · onboarding (one state per "
                          "agent per env: its fragment and its gateway key) · apis (one state per env)"),
              ("policies/", "policy XML templates (API policy, app fragment, caller registry) + shared fragments/"),
              ("apis/", "azure-openai/: the published contract (chat completions and embeddings, 2024-10-21)"),
              ("modules/", "policy-fragment, apim-backend, apim-api, app-onboarding, landing-zone-attachment"),
              ("environments/", "dev/ and prod/: apis.tfvars, onboarding.tfvars, landing-zone.tfvars"),
              ("scripts/", "check_onboarding.py (the CI check of onboarding files), offline_override.py, check_repo_rules.sh, tests/"),
              ("pipelines/", "CI, CD and stages/deploy.yml (also used by lab-up and lab-down)"),
              ("docs/adr/", "ADR-037 to ADR-041, ADR-048")],
    "agent": [("agents/", "one folder per container agent; staff-assistant/: Dockerfile, data/policies.yaml (12 snippets), "
                          "staff_assistant/ (the Python app), smoke/ (the in-VNet test job: python -m smoke), tests/ (pytest, fakes only)"),
              ("infra/", f"the workload root: the landing zone once (template module at {RELEASE}) and, from the agents map in "
                         "agents.tf, one Container App and test job per container agent (container-agents.tf)"),
              ("tests/", "test_workload.py: keeps infra/agents.tf, the pipelines' agent lists and the agents/ folders in step"),
              ("pipelines/", "CI, CD, up (after lab-up), down (01:30 UTC); stages/build.yml, deploy.yml and smoke-test.yml run "
                             "for every agent"),
              ("docs/adr/", "ADR-042 to ADR-046")],
}
# not in data.py yet: the pipeline files (paths in each repository).
PIPE_FILE = {"aiplz-platform-ci": "pipelines/aiplz-platform-ci.yml", "aiplz-platform-cd": "pipelines/aiplz-platform-cd.yml",
             "lab-up": "pipelines/lab-up.yml", "lab-down": "pipelines/lab-down.yml",
             "aiplz-gateway-config-ci": "pipelines/aiplz-gateway-config-ci.yml",
             "aiplz-gateway-config-cd": "pipelines/aiplz-gateway-config-cd.yml",
             "agent-staff-assistant-ci": "pipelines/agent-staff-assistant-ci.yml",
             "agent-staff-assistant-cd": "pipelines/agent-staff-assistant-cd.yml",
             "agent-staff-assistant-up": "pipelines/agent-staff-assistant-up.yml",
             "agent-staff-assistant-down": "pipelines/agent-staff-assistant-down.yml"}


# =====================================================================================================
def p02():
    d = D(1770, 985)

    def Y(y):
        """Layout y of a row, with room for the two Azure DevOps project boxes (ADR-047): +33 in the platform project's
        band, +85 in the agent project's band, +90 for the strip below them."""
        return y + (33 if y < 505 else 85 if y < 690 else 90)

    # ---- people
    d.container("entra", 10, 20, 280, 950, "zone", "Microsoft Entra ID", icon="entra", val="persona groups (security groups)",
                props=[("Tenant", f"{TENANT['name']} · {TENANT['domain']}"), ("Licence", TENANT["licence"]),
                       ("Groups", ", ".join(p[1] for p in PERSONAS))])
    people = [("pe", 110, "AI platform engineer"), ("sec", 262, "Security & compliance"), ("op", 360, "Gateway operator"),
              ("app", 560, "App team (agent developer)"), ("fin", 807, "FinOps")]
    for pid, y, name in people:
        p = PERS[name]
        card(d, pid, 20, Y(y), 260, "group", name, val=p[1], lines=[f"played by: {p[2]}"], kind="Persona",
             props=[("Persona", name), ("Entra group", p[1]), ("Played by", p[2]), ("Does", p[3]), ("Repo rights", p[4])])

    # ---- Azure DevOps: the organisation, then one project per team (ADR-047)
    pp, pa = PRJ[ADO["project"]], PRJ[ADO["agent_project"]]
    d.container("ado", 306, 20, 939, 865, "plain", f"Azure DevOps · {ADO['org']}", icon="devops",
                val="Azure Repos · Pipelines · Environments · Microsoft-hosted agents · one project per team (ADR-047)",
                props=[("Organisation", ADO["url"]), ("Projects", " · ".join(f"{p_['name']} ({p_['team']})" for p_ in ADO["projects"])),
                       ("Agents", ADO["agents"]), ("Grant", ADO["grant"]), ("Fallback", ADO["self_hosted"]),
                       ("Across projects", f"{ADO['build_identity']} is a Reader of {pp['name']}: templates, module sources, lab-up")])
    for pid, prj, y, h in (("proj-p", pp, 64, 470), ("proj-a", pa, 546, 229)):
        d.container(pid, 314, y, 923, h, "zone", f"Project {prj['name']} · {prj['team']}",
                    val=(f"{' + '.join(prj['repos'])} · {prj['pipelines']} pipelines · {prj['connections']} connections · "
                         f"{prj['environments']} environments · {prj['how']}"),
                    props=[("Project", prj["name"]), ("Team", prj["team"]), ("Repositories", ", ".join(prj["repos"])),
                           ("Pipelines", prj["pipelines"]), ("Service connections", prj["connections"]),
                           ("Environments", prj["environments"]), ("Variable groups", "vg-aiplz-common, vg-aiplz-dev, vg-aiplz-prod (same names in every project)"),
                           ("Created", prj["how"]), ("People", prj["people"]), ("Decision", "ADR-047")])
    d.text(320, Y(82), "Repositories · owner · branch policy", "t-cap")
    d.text(708, Y(82), "Pipelines · trigger", "t-cap")
    d.text(985, Y(82), "Environments · approvers", "t-cap")

    # The real top-level folders (full list: LAYOUT, in the hover details and the table below the diagram).
    short = {
        "platform": ["bootstrap/ — from your laptop: once, then to vend a team", "stacks/ — governance, network, monitoring, identity,",
                     "      ai-services, gateway · environments/ (tfvars)",
                     f"modules/ — 11, released by the tag {RELEASE}",
                     "pipelines/ — templates + 4 pipelines · scripts/"],
        "gwcfg": ["onboarding/<env>/ — landing-zones/, one file per agent", "stacks/landing-zone, onboarding — a state per file",
                  "stacks/apis — the API, backends, caller registry",
                  "policies/ · apis/ · modules/ · scripts/ · pipelines/"],
        "agent": ["agents/<name>/ — one folder per container agent", f"infra/ — the landing zone once ({RELEASE}) + agents map",
                  "tests/test_workload.py · pipelines/ (every agent)"],
    }
    badge_txt = {"platform": ("monthly", "blast: every workload", "amber"), "gwcfg": ("weekly", "blast: one agent", "amber"),
                 "agent": ("daily", "blast: this workload only", "green")}
    bands = {"platform": ("repo-p", Y(95)), "gwcfg": ("repo-g", Y(310)), "agent": ("repo-a", Y(511))}
    for key, (rid, y) in bands.items():
        r = REPO[key]
        rpipes = REPO_PIPES[key]
        n = len(short[key])
        h = 125 + 14 * n
        d.container(rid, 320, y, 355, h, "plain", r["name"], icon="repo", val=f"owner {r['group']}",
                    props=[("Project", r["project"]), ("Owner", f"{r['persona']} · {r['group']}"),
                           ("Top-level folders", " | ".join(f for f, _ in LAYOUT[key])),
                           ("Pipelines", ", ".join(rpipes)), ("State container", f"{r['state']} in {SHARED['state_sa']}"),
                           ("Cadence", r["cadence"]), ("Blast radius", r["blast"]), ("Reviewers", r["reviewers"])])
        d.lines(332, y + 58, short[key], "t-small", gap=14)
        yp = y + 58 + 14 * n + 6
        d.text(332, yp, "Branch policy on main", "t-label", weight="600")
        d.text(332, yp + 14, "Reviewers: " + r["reviewers"], "t-small")
        d.text(332, yp + 28, "Build validation: " + rpipes[0], "t-small")
        bx = 332
        cad, blast, col = badge_txt[key]
        for s, c in ((r["state"], ""), (cad, "grey"), (blast, col)):
            bx += d.badge(bx, yp + 36, s, c) + 6

    # pipelines
    prow = [("pl-p-ci", "aiplz-platform-ci", 100), ("pl-p-cd", "aiplz-platform-cd", 143), ("pl-up", "lab-up", 186),
            ("pl-down", "lab-down", 229), ("pl-g-ci", "aiplz-gateway-config-ci", 315), ("pl-g-cd", "aiplz-gateway-config-cd", 358),
            ("pl-a-ci", "agent-staff-assistant-ci", 516), ("pl-a-cd", "agent-staff-assistant-cd", 559),
            ("pl-a-up", "agent-staff-assistant-up", 602), ("pl-a-down", "agent-staff-assistant-down", 645)]
    for pid, name, y in prow:
        p = PIPE[name]
        d.row(pid, 708, Y(y), "pipeline", name, val=PIPE_SHORT.get(name, p[2]), w=245,
              props=[("Pipeline", name), ("Repository", f"{PROJECT_OF[name]}/{p[1]}"), ("Trigger", p[2]), ("Does", p[3])])
        if not pid.endswith("-cd"):
            d.wire([(675, Y(y) + 17), (708, Y(y) + 17)])
    # environments
    erow = [("env-p-dev", "aiplz-platform-dev", 143), ("env-p-prod", "aiplz-platform-prod", 186),
            ("env-g-dev", "aiplz-gateway-config-dev", 358), ("env-g-prod", "aiplz-gateway-config-prod", 401),
            ("env-a-dev", "agent-staff-assistant-dev", 559), ("env-a-prod", "agent-staff-assistant-prod", 602)]
    for eid, name, y in erow:
        appr = ENVS[name]
        d.row(eid, 985, Y(y), "approval", name, val=("no approval" if appr == "none" else appr.replace(" (grp-agent-sta-devs)", "")), w=258,
              props=[("Environment", name), ("Project", PROJECT_OF[name]),
                     ("Approval check", "none — dev applies straight after merge" if appr == "none" else appr),
                     ("Glossary", "Environment approval (page 16)")])

    # bottom strip
    d.container("bp", 320, Y(700), 355, 80, "note", "Branch policy on main (every repo)", icon="branch",
                props=[("Rule", "Azure Repos branch policy on main"), ("Pull request", "required — no direct pushes"),
                       ("Build validation", "the repo's CI pipeline must pass"), ("Path reviewers", "Security on network/ and onboarding/"),
                       ("Promotion", "trunk-based: merge applies dev; prod waits for approval (ADR-016)")])
    d.lines(332, Y(738), ["Changes reach main only by pull request", "Build validation: the repo's CI pipeline must pass",
                          "Path reviewers: Security on network/ and onboarding/"], "t-small", gap=14)
    d.row("agents", 708, Y(700), "pool", "Microsoft-hosted agents", val="ubuntu-latest · 1 parallel job", w=245,
          props=[("Agents", ADO["agents"]), ("Grant", ADO["grant"]), ("Shared by", "both projects: one job at a time"),
                 ("Reaches Azure through", "the public Azure Resource Manager API (ADR-010)")])
    d.row("sc", 708, Y(744), "uami", "Service connections", val="plan + apply per repo per env", w=245,
          props=[("Type", "Azure Resource Manager · workload identity federation (no secrets)"),
                 ("Pattern", "sc-<repo>-<env>-plan | -apply, in the repository's own project"),
                 ("Identities", ", ".join(p[0] for p in PIDS)), ("Resource group", SHARED["rg_cicd"])])
    d.container("env-note", 985, Y(700), 258, 80, "note", "Environment approvals", icon="approval",
                props=[("dev", "no approval: applies right after merge"), ("prod", "waits for the approvers listed above, only if its plan changed (ADR-033)"),
                       ("While an environment is down", "a gate reads lab-state and skips it before any approval (ADR-029); lab-up applies the latest main"),
                       ("lab-up", PIPE["lab-up"][3]), ("lab-down", PIPE["lab-down"][3]),
                       ("agent-staff-assistant-up", PIPE["agent-staff-assistant-up"][3]),
                       ("agent-staff-assistant-down", PIPE["agent-staff-assistant-down"][3])])
    d.lines(997, Y(738), ["dev: applies right after merge", "prod: waits for the approvers above", "teardown never waits (ADR-028)"],
            "t-small", gap=14)

    # ---- targets
    d.container("sub", 1263, 20, 492, 950, "sub", SUB["name"], icon="sub", cap="Subscription · Free Trial · East US 2", val=SUB["id"],
                props=[("Subscription ID", SUB["id"]), ("Offer", SUB["offer"]), ("Region", f"{SUB['region']} ({SUB['region_code']})"),
                       ("Landing zones", "resource groups stand in for landing-zone subscriptions (ADR-003)")])
    d.badge(1273, Y(70), "dev · on demand · nightly teardown", "amber")
    d.badge(1515, Y(70), "prod · on demand · nightly teardown", "amber")
    for env, x in (("dev", 1273), ("prod", 1515)):
        n, r = NET[env], RES[env]
        d.container(f"t-p-{env}", x, Y(95), 230, 205, "plain", f"AI hub · {env}", icon="vnet", val="aiplz-platform stacks",
                    props=[("Deployed by", f"aiplz-platform-cd → environment aiplz-platform-{env}; lab-up {env} on demand"),
                           ("Resource groups", f"{r['rg_net']}, {r['rg_mon']}, {r['rg_ai']}, {r['rg_gw']} (created by bootstrap)"),
                           ("APIM", f"{r['apim']} · {r['apim_sku']}"), ("Gateway's Entra app", f"{r['entra_app']} (identity stack)"),
                           ("Uptime", r["uptime"]), ("Foundry", r["foundry"]), ("Monitoring", f"{r['law']} · {r['appi']}")])
        d.row(f"t-p-{env}-net", x + 10, Y(135), "rg", r["rg_net"], val=f"hub VNet {n['hub']['cidr']}", w=210,
              props=[("Resource group", r["rg_net"]), ("Holds", f"{n['hub']['vnet']} {n['hub']['cidr']}, private DNS zones"),
                     ("Tag", SHARED["lab_state_tag"])])
        d.row(f"t-p-{env}-mon", x + 10, Y(174), "loganalytics", r["rg_mon"], val="workspace + App Insights", w=210,
              props=[("Resource group", r["rg_mon"]), ("Log Analytics", r["law"]), ("App Insights", r["appi"]),
                     ("Stack", "stacks/monitoring")])
        d.row(f"t-p-{env}-ai", x + 10, Y(213), "foundry", r["rg_ai"], val="Foundry account · 2 models", w=210,
              props=[("Resource group", r["rg_ai"]), ("Foundry account", r["foundry"]),
                     ("Models", ", ".join(m[0] for m in r["models"])), ("Stack", "stacks/ai-services")])
        d.row(f"t-p-{env}-gw", x + 10, Y(252), "apim", r["rg_gw"], val="APIM Standard v2", w=210,
              props=[("Resource group", r["rg_gw"]), ("APIM", r["apim"]), ("SKU", r["apim_sku"]), ("Mode", r["apim_mode"]),
                     ("Uptime", r["uptime"]), ("Stack", "stacks/gateway (lab-up applies it, lab-down destroys it)")])

        d.container(f"t-g-{env}", x, Y(310), 230, 181, "plain", f"Gateway config · {env}", icon="apim", val="aiplz-gateway-config",
                    props=[("Deployed by", f"aiplz-gateway-config-cd → aiplz-gateway-config-{env}; lab-up {env} after the platform"),
                           ("Order", "every landing-zone state → every agent state → apis → destroy the agent states, then the "
                                     "landing-zone states whose file is gone (ADR-037, ADR-038, ADR-052)"),
                           ("Changes", "the API and shared policy in the APIM; per agent: its fragment app-<app> (allow-list, token "
                                       "limits) and its gateway key (product and subscription aiplz-<app>, ADR-053); per landing "
                                       "zone: peering, DNS links")])
        d.row(f"t-g-{env}-api", x + 10, Y(352), "apim", "APIs + policies", val="azure-openai at /openai", w=210,
              props=[("API", "azure-openai · /openai"), ("Operations", "chat/completions, embeddings"), ("In", r["apim"]),
                     ("Gateway keys", "each agent's product linked to the API of its kind; APIM's built-in all-access "
                                      "subscription suspended (ADR-053)"),
                     ("State", f"{env}/apis.tfstate (stacks/apis): API, backends, shared fragments, caller registry")])
        d.row(f"t-g-{env}-on", x + 10, Y(392), "yaml", "Agent file", val="allow-list · limits · key", w=210,
              props=[("File", f"onboarding/{env}/staff-assistant.yaml (landing_zone: sta)"),
                     ("State", f"{env}/onboarding/staff-assistant.tfstate (stacks/onboarding): one per agent per environment"),
                     ("Fragment", "app-staff-assistant: caller allow-list, models, token limit; the API policy includes it"),
                     ("Gateway key", f"product and subscription aiplz-staff-assistant; secret aiplz-gateway-key-staff-assistant in "
                                     f"{r['key_vault']}, the landing zone's Key Vault (ADR-053)")])
        d.row(f"t-g-{env}-net", x + 10, Y(432), "vnet", "Peering + DNS link", val="hub ↔ landing zone · DNS", w=210,
              props=[("File", f"onboarding/{env}/landing-zones/sta.yaml: once per landing zone"),
                     ("Peering", f"{n['hub']['vnet']} ↔ {n['app']['vnet']} (both sides)"),
                     ("DNS", DNS[env][0][0] + " and privatelink.vaultcore.azure.net linked to the landing zone VNet; the "
                             "Key Vault's A record"),
                     ("State", f"{env}/landing-zones/sta.tfstate (stacks/landing-zone)")])

        d.container(f"t-a-{env}", x, Y(511), 230, 167, "rg", n["app"]["rg"], icon="rg", val=f"agent landing zone · {env}",
                    props=[("Deployed by", f"agent-staff-assistant-cd → agent-staff-assistant-{env} (project {ADO['agent_project']}); "
                                           f"brought up by agent-staff-assistant-up after lab-up {env}"),
                           ("Resource group", n["app"]["rg"] + " (created by bootstrap)"),
                           ("Agents", f"the staff assistant: {r['app']}, its test job {r['test_job']} (infra/agents.tf, ADR-052)"),
                           ("Identities", f"{r['app_identity']} (per agent) · {r['probe_identity']} (probe, T4)"),
                           ("Log Analytics", f"{r['app_law']} (its own workspace, ADR-031)"),
                           ("Key Vault", f"{r['key_vault']}: private, its agents' gateway keys, written by aiplz-gateway-config "
                                         f"(ADR-053)"),
                           ("Container Apps infrastructure RG", r["cae_infra_rg"])])
        d.row(f"t-a-{env}-vnet", x + 10, Y(553), "vnet", n["app"]["vnet"], val=n["app"]["cidr"], w=210,
              props=[("VNet", n["app"]["vnet"]), ("Address space", n["app"]["cidr"])])
        d.row(f"t-a-{env}-cae", x + 10, Y(593), "containerapps", r["aca_env"], val="agents + test jobs", w=210,
              props=[("Environment", r["aca_env"] + " (internal; only while runtime_enabled = true)"),
                     ("Agents", f"one Container App per container agent: {r['app']}"),
                     ("Test job", r["test_job"]), ("Logs", r["app_law"]),
                     ("Runtime off", "agent-staff-assistant-down, nightly 01:30 UTC (before lab-down)")])
        d.row(f"t-a-{env}-id", x + 10, Y(633), "uami", r["app_identity"], val="per agent · probe: T4", w=210,
              props=[("Identity", r["app_identity"]), ("Rights", RUNTIME_IDS[1][1]),
                     ("Probe identity", f"{r['probe_identity']}: {RUNTIME_IDS[2][1]} — {RUNTIME_IDS[2][2]}")])

    d.container("shared", 1273, Y(700), 472, 92, "plain", "Shared by dev and prod", icon="rg",
                props=[("State", f"{SHARED['rg_state']} · {SHARED['state_sa']} · containers {', '.join(SHARED['state_containers'])}"),
                       ("Registry", f"{SHARED['rg_app_shared']} · {SHARED['acr']} · {SHARED['acr_sku']}"),
                       ("Pipeline identities", f"{SHARED['rg_cicd']} (the 12 managed identities, created by bootstrap)")])
    d.row("sh-state", 1283, Y(742), "state", SHARED["rg_state"], val=f"{SHARED['state_sa']} · {len(SHARED['state_containers'])} containers", w=228,
          props=[("Storage account", SHARED["state_sa"]), ("Containers", ", ".join(SHARED["state_containers"])), ("Key", SHARED["state_key"])])
    d.row("sh-acr", 1519, Y(742), "acr", SHARED["rg_app_shared"], val=f"{SHARED['acr']} · ACR Basic", w=216,
          props=[("Registry", SHARED["acr"]), ("SKU", SHARED["acr_sku"])])
    d.row("showback", 1273, Y(815), "cost", "Showback workbook · Cost Management", val="token metrics per app (App Insights) · budget alerts",
          w=472, props=[("Workbook", "token totals per app, model and env (llm-emit-token-metric, ADR-017)"), ("Budget", SHARED["budget"]),
                        ("FinOps access", PERS["FinOps"][4])])

    # ---- flows
    d.flow("f-pe-own", [(280, Y(135)), (320, Y(135))], "id", props=[("Relation", "owns aiplz-platform; approves prod")])
    d.flow("f-sec-p", [(280, Y(277)), (320, Y(277))], "id", props=[("Relation", "required reviewer on network/")])
    d.flow("f-sec-g", [(280, Y(300)), (298, Y(300)), (298, Y(330)), (320, Y(330))], "id",
           props=[("Relation", "required reviewer on onboarding/")])
    d.flow("f-op-own", [(280, Y(385)), (320, Y(385))], "id", props=[("Relation", "owns aiplz-gateway-config; merges onboarding PRs")])
    d.flow("f-app-own", [(280, Y(590)), (320, Y(590))], "id",
           props=[("Relation", f"owns agent-staff-assistant (Contributors in {ADO['agent_project']})")])
    d.flow("f-app-pr", [(280, Y(572)), (298, Y(572)), (298, Y(470)), (320, Y(470))], "id",
           props=[("Relation", f"opens onboarding PRs in aiplz-gateway-config/onboarding (a Reader of {ADO['project']})")])
    for k, yc in (("p", Y(160)), ("g", Y(375)), ("a", Y(576))):
        d.flow(f"f-{k}-dev", [(675, yc), (1273, yc)], "mgmt", speed=90, props=[("Path", "merge → CD pipeline → dev environment → dev resources")])
        gap = {"p": Y(305), "g": Y(501), "a": Y(688)}[k]
        top = {"p": Y(300), "g": Y(491), "a": Y(678)}[k]
        d.flow(f"f-{k}-prod", [(953, yc + 5), (969, yc + 5), (969, yc + 43), (1250, yc + 43), (1250, gap), (1630, gap), (1630, top)],
               "mgmt", speed=90, props=[("Path", "same run, after the prod approval → prod resources")])
    d.flow("f-fin", [(1273, Y(832)), (280, Y(832))], "log", label="reads token usage per app and budget alerts", lx=780, ly=Y(826),
           props=[("Reader", "FinOps (Cost Management Reader + showback workbook)")])

    steps = [
        {"title": "Platform engineer builds the hub", "text": "The AI platform engineer merges to main in aiplz-platform. aiplz-platform-cd "
         "applies governance (subscription-wide; prod approval only if it changes), then dev at once: network, monitoring, identity, "
         "ai-services and gateway, each its own state, in "
         "four resource groups (rg-aiplz-net / -mon / -ai / -gw). A new gateway is created open; pass 2 closes it, or keeps public access on for the Foundry entrance where foundry_agents_enabled, as in dev and prod (ADR-035, ADR-050). Prod follows after "
         "approval. A gate reads the lab-state tag and skips a down environment before any approval (ADR-029).",
         "focus": ["pe", "repo-p", "pl-p-cd", "env-p-dev", "env-p-prod", "t-p-dev", "t-p-prod"], "flows": ["f-pe-own", "f-p-dev", "f-p-prod"]},
        {"title": "Two Azure DevOps projects", "text": f"The platform team's project {pp['name']} holds aiplz-platform and "
         f"aiplz-gateway-config with their six pipelines. The staff assistant workload's team works in its own project, {pa['name']}, "
         "which the bootstrap vends from one entry in agent_workloads: repository, four pipelines, four connections, two environments "
         f"(ADR-047, ADR-052). Agent developers are Contributors there and Readers in {pp['name']}; platform engineers and Security are "
         f"Readers in {pa['name']}. A second workload is a second project, with no change to the platform's.",
         "focus": ["proj-p", "proj-a", "ado", "repo-p", "repo-g", "repo-a"]},
        {"title": "The workload team builds its landing zone", "text": f"The team works in agent-staff-assistant, the workload's "
         f"repository in its project {pa['name']}: infra/ calls the platform's template at the tag {RELEASE}, read across projects, and "
         "agents/ holds one folder per container agent (agents/staff-assistant/, the Python agent). The first dev apply creates the "
         "landing zone once (its VNet, the probe identity for T4, its own Log Analytics workspace and a private Key Vault for its "
         "agents' gateway keys) and one identity per agent; the "
         "Container Apps environment exists while the runtime is on. Another agent of the same workload is a folder and an entry in "
         "infra/agents.tf, not another landing zone.",
         "focus": ["app", "proj-a", "repo-a", "pl-a-ci", "pl-a-cd", "env-a-dev", "t-a-dev"], "flows": ["f-app-own", "f-a-dev"]},
        {"title": "The team asks for gateway access", "text": "It opens a pull request in aiplz-gateway-config, in the platform "
         "project where it is a Reader, adding onboarding/dev/landing-zones/sta.yaml (the landing zone's VNet, owner and data boundary, "
         "once) and onboarding/dev/staff-assistant.yaml (the agent's object ID, models and token limits), both filled from the infra's "
         "Terraform outputs. aiplz-gateway-config-ci runs scripts/check_onboarding.py and plans dev and prod.",
         "focus": ["app", "repo-g", "pl-g-ci"], "flows": ["f-app-pr"]},
        {"title": "Security reviews", "text": "Security is a required reviewer on onboarding/ (aiplz-gateway-config) and the network paths of "
         "aiplz-platform. It reads the change, approves or rejects, but has no write access to any repo.",
         "focus": ["sec", "repo-g", "repo-p", "bp"], "flows": ["f-sec-p", "f-sec-g"]},
        {"title": "Gateway operator merges: the agent is attached", "text": "The gateway operator merges. aiplz-gateway-config-cd "
         "applies dev: the landing-zone state (hub ↔ landing zone peering and the DNS links, once), the agent's onboarding state (its "
         "policy fragment app-staff-assistant with the allow-list and token limits, and its gateway key: an APIM product and "
         "subscription, the key written to the landing zone's Key Vault), then the apis state, whose API policy includes that "
         "fragment and which links the product to the agent's API (ADR-053). Page 08 walks through it.",
         "focus": ["op", "repo-g", "pl-g-cd", "env-g-dev", "t-g-dev"], "flows": ["f-op-own", "f-g-dev"]},
        {"title": "Prod needs approval; up and down on demand", "text": "Every repo's prod environment has named approvers; the same run continues to "
         "prod only after they agree, and only if the prod plan has changes (ADR-033). Both environments run on demand: lab-up builds the "
         "platform and gateway-config of dev or prod (option platformOnly for the first build), and its last stage starts "
         "agent-staff-assistant-up in the agent project. At night agent-staff-assistant-down turns the agents off at 01:30 UTC and lab-down "
         "takes both gateways down at 02:00, with plain jobs that never wait for approval (ADR-028).",
         "focus": ["env-p-prod", "env-g-prod", "env-a-prod", "t-p-prod", "t-g-prod", "t-a-prod", "pl-up", "pl-down", "pl-a-up", "pl-a-down",
                   "env-note"],
         "flows": ["f-p-prod", "f-g-prod", "f-a-prod"]},
        {"title": "FinOps reads showback", "text": "FinOps has no repo. It reads token usage per app, model and environment in the showback "
         "workbook and gets the subscription budget alerts ($150; 50 / 80 / 100 % actual, 100 % forecast).", "focus": ["fin", "showback"], "flows": ["f-fin"]},
    ]
    return page("02-personas-and-repos.html", "Personas & repos",
                "Who does what: five personas and their Entra groups, the three repositories they own in two Azure DevOps projects, the "
                "pipelines and approval gates between a merge and Azure, and the resource groups each pipeline changes.",
                d, steps, boxes=("sub", "rg", "zone"), flows=("mgmt", "id", "log"), notes=_p02_notes(), below=_p02_below(),
                learn=[f"The five personas of an AI platform team and the Entra group each one maps to",
                       f"Why there are three repositories, split by owner, cadence and blast radius ({adr(2)})",
                       f"Why each agent workload has its own Azure DevOps project, vended by the bootstrap ({adr(47)}, {adr(52)})",
                       "Which pipeline changes which resource group, and where prod waits for approval",
                       "A RACI matrix you can reuse to explain responsibilities in an interview"],
                sources="data.py: PERSONAS, REPOS, PIPELINES, ADO, ADO_ENVS, NET, RES, SHARED. Code: the three repository folders "
                        "(top-level layout, pipelines/, aiplz-platform/bootstrap/devops-project.tf, devops-branch-policies.tf). "
                        "Decisions ADR-002, 003, 016, 021, 022, 025, 028, 029, 033, 047, 052, 053.")


def _p02_notes():
    return (f"<p>Three repos because the three owners change things at different speeds and with different blast radius: the platform "
            f"rarely and for every workload, gateway config weekly and for one agent, the workload daily and only for itself ({adr(2)}). "
            f"One {term('branch policy')} shape for all three; {term('trunk-based development', 'trunk-based')} promotion ({adr(16)}).</p>"
            f"<p>Two Azure DevOps projects ({adr(47)}): the platform team's <code>{ADO['project']}</code> holds aiplz-platform and "
            f"aiplz-gateway-config; the staff assistant workload's team works in <code>{ADO['agent_project']}</code>, which the "
            f"bootstrap vends ({term('workload vending')}, {adr(52)}). The team sees and changes only its own pipelines, connections "
            f"and approvals; it still opens "
            f"onboarding pull requests in the platform project, where it is a Reader.</p>"
            + talk(f"A hospital has the same split: a central AI platform team, a gateway (API) team, workload teams, Security and FinOps.",
                   f"Workload teams never get write access to the gateway: they ask by pull request, and Security reviews ({pg('08')}).",
                   f"Prod approval is an {term('environment approval')} in Azure DevOps, so the audit trail is the pipeline run.",
                   f"In the lab you play the platform engineer and the gateway operator; test users stand in for the rest.",
                   f"Each agent workload gets its own project from one vending request, and a workload's further agents need none, "
                   f"so the platform team's work does not grow with the number of agents ({adr(47)}, {adr(52)}).")
            + f"<p>Next: {pg('03')}</p>")


def _p02_below():
    pt = table(["Persona", "Entra group", "Played by (lab)", "Does", "Repo rights"],
               [[f"<b>{p[0]}</b>", f"<code>{p[1]}</code>", p[2], p[3], p[4]] for p in PERSONAS])
    cols = ["AI platform engineer", "Gateway operator", "App team", "Security", "FinOps"]
    raci = [
        ("Build and change the AI hub (network, models, APIM)", "A/R", "C", "I", "C", "I"),
        ("Publish an API or policy", "C", "A/R", "I", "C", "–"),
        ("Onboard an app (PR in onboarding/)", "I", "A", "R", "C", "I"),
        ("Approve a prod deployment", "A/R", "R", "R", "R", "–"),
        ("Change the network (CIDRs, peering, DNS, NSGs)", "A/R", "C", "I", "C", "–"),
        ("Read usage and cost (showback, budget)", "C", "C", "I", "–", "A/R"),
        ("Handle an incident on the gateway", "A", "R", "I", "C", "–"),
        ("Rotate an agent's gateway key, retire its identity or offboard it", "I", "A", "R", "C", "I"),
        ("Add an agent to an existing workload (folder, map entry, onboarding file)", "I", "A", "R", "C", "I"),
        ("Vend a new agent workload (its project, pipelines, landing zone)", "A/R", "C", "C", "C", "I"),
    ]
    rt = table(["Activity"] + cols, [[a] + [f"<b>{c}</b>" if "A" in c or "R" in c else c for c in cells] for a, *cells in raci])
    repo_rows = []
    for r in REPOS:
        repo_rows.append([f"<b>{r['name']}</b><br>{r['persona']}", f"<code>{r['project']}</code>",
                          "<br>".join(f"<code>{p}</code>" for p in REPO_PIPES[r["key"]]),
                          f"<code>{r['state']}</code>", r["cadence"], r["blast"], r["reviewers"]])
    repot = table(["Repository · owner", "Azure DevOps project", "Pipelines", "State container", "Cadence", "Blast radius", "Reviewers"],
                  repo_rows)
    prjt = table(["Project", "Team", "Repositories", "Pipelines · connections · environments", "Created", "People"],
                 [[f"<code>{p_['name']}</code>", p_["team"], ", ".join(f"<code>{x}</code>" for x in p_["repos"]),
                   f"{p_['pipelines']} · {p_['connections']} · {p_['environments']}", p_["how"], p_["people"]] for p_ in ADO["projects"]])
    layout = "".join(
        f"<h3>{r['name']}</h3>" + table(["Folder", "What is in it"], [[f"<code>{ESC(f)}</code>", ESC(w)] for f, w in LAYOUT[r["key"]]])
        for r in REPOS)
    pipet = table(["Pipeline", "File (project/repository/path)", "Trigger", "What it does"],
                  [[f"<code>{p[0]}</code>", f"{PROJECT_OF[p[0]]}/{p[1]}/<code>{PIPE_FILE[p[0]]}</code>", p[2], p[3]] for p in PIPELINES])
    envt = table(["Azure DevOps environment", "Project", "Approvers"],
                 [[f"<code>{e}</code>", f"<code>{PROJECT_OF[e]}</code>", "none (applies after merge)" if a == "none" else a]
                  for e, a in ADO_ENVS])
    bp = steps_ol(
        "<b>main is protected</b> in every repo: changes arrive only by pull request (no direct pushes).",
        "<b>Build validation</b>: the repo's CI pipeline (<code>*-ci</code>) must pass — format, validate, lint, tests and a plan.",
        "<b>Required reviewers</b>: the owning group for the whole repo; Security added automatically on <code>/onboarding/*</code> "
        "(aiplz-gateway-config) and on the network paths of aiplz-platform (<code>/stacks/network/*</code>, "
        "<code>/environments/*/network.tfvars</code>, <code>/modules/network-hub/*</code>, <code>/modules/private-dns/*</code>, "
        "<code>/modules/agent-landing-zone/*</code>). One approval is enough and comments must be resolved.",
        f"<b>Merge applies dev</b>; the same run waits on the prod {term('environment approval')} ({adr(16)}), and only when the prod plan "
        f"has changes ({adr(33)}). No develop branch. Both environments run on demand: a gate reads the <code>lab-state</code> tag and skips "
        f"a down environment before any approval ({adr(29)}); the next <code>lab-up</code> applies the latest main ({adr(25)}).",
        "<b>Lab shortcut</b>: one person plays two personas, so the test users exist to make reviews and approvals real; you may approve "
        "your own pull request (not Security's paths). The bootstrap writes these policies "
        "(<code>aiplz-platform/bootstrap/devops-branch-policies.tf</code>) once <code>enable_branch_policies = true</code>, "
        f"after the first push ({pg('12', 'setup step 2.4', 's2-4')}). A team vended later into a running lab gets them once "
        f"its new, empty repository has had its first push (its own <code>branch_policies</code> switch, {adr(47)}).")
    return ("<h2>Personas</h2>" + pt
            + "<h2>Who is responsible (RACI)</h2>"
            + "<p>R = does the work · A = answerable (one per row where possible) · C = consulted · I = informed. Proposed for the lab; "
              "it mirrors a typical hospital AI platform team.</p>" + rt
            + call("“Approve a prod deployment” has several R's because each repo has its own approvers: platform prod = Platform engineers + "
                   "Security; gateway-config prod = Gateway operators + Security; agent prod = App team (grp-agent-sta-devs) + Platform engineers (in the "
                   "agent's own project).")
            + "<h2>Azure DevOps projects</h2>"
            + f"<p>One project for the platform team and one per agent workload, each created by the bootstrap ({adr(47)}, "
              f"{adr(52)}). The "
              f"agent project's pipelines run with the job scope limited to their project; their build identity, "
              f"<i>{ADO['build_identity']}</i>, is a Reader of <code>{ADO['project']}</code>, so they can read the shared templates "
              f"and module sources and follow lab-up ({term('project build identity')}, {term('pipeline completion trigger')}).</p>"
            + prjt
            + "<h2>Repositories</h2>" + repot
            + "<h3>Pipelines</h3>" + pipet
            + "<h3>Environments and approvals</h3>" + envt
            + "<h2>What is in each repository</h2>"
            + "<p>The top-level folders of the code (besides <code>Makefile</code> and <code>README.md</code> in each). "
              f"Pipeline details: {pg('09')}.</p>" + layout
            + "<h2>Branch policy summary</h2>" + bp
            + f"<p>Next: {pg('03')} — the whole lab on one canvas.</p>")


# =====================================================================================================
def _env_block(d, env, x0, y0):
    """One environment of the lab (dev or prod) at (x0, y0), 868 x 782. Ids end with -<env>."""
    n, r, z = NET[env], RES[env], DNS[env]
    e = "-" + env
    hub, app = n["hub"], n["app"]
    d.container("blk" + e, x0, y0, 868, 782, "plain", f"{env} environment", val=f"{n['block']} · on demand · nightly lab-down",
                props=[("Address block", n["block"]), ("Uptime", r["uptime"]), ("Cost", r["cost_day"]), ("Next app /22", n["next_app"]),
                       ("Up or down", f"tag lab-state on {r['rg_net']} (ADR-029)")])
    # A: the agent landing zone's resource group: its own workspace and the probe identity sit beside its VNet.
    d.text(x0 + 12, y0 + 52, f"also in {app['rg']}", "t-small")
    d.row("lawa" + e, x0 + 12, y0 + 58, "loganalytics", r["app_law"], val="landing zone logs · ADR-031", w=222,
          props=[("Log Analytics workspace", r["app_law"]), ("Resource group", app["rg"]),
                 ("Holds", "Container Apps console and system logs of every agent of the workload"),
                 ("Why", "the workload team needs no rights on the platform's workspace (ADR-031)"), ("Created by", "the agent landing zone template")])
    d.row("probe" + e, x0 + 12, y0 + 96, "uami", r["probe_identity"], val="never onboarded · T4", w=222,
          props=[("Managed identity", r["probe_identity"]), ("Rights", RUNTIME_IDS[2][1]), ("Used by", RUNTIME_IDS[2][2]),
                 ("Created by", "the agent landing zone template")])
    # A: the landing zone VNet (one per workload, ADR-052)
    sn = {s[0]: s for s in app["subnets"]}
    nsg_aca = f"nsg-agent-sta-aca-{env}-eus2"
    d.container("vapp" + e, x0 + 12, y0 + 136, 250, 402, "vnet", app["vnet"], icon="vnet", val=app["cidr"], sub=app["rg"],
                props=[("Address space", app["cidr"]), ("Resource group", app["rg"]),
                       ("Peered with", hub["vnet"] + " (when its landing-zone file is onboarded: once, whatever the number of agents)"),
                       ("DNS", "Azure-provided; the gateway and Key Vault zones linked here by the landing-zone attachment")])
    d.snet("saca" + e, x0 + 22, y0 + 192, 230, 246, "snet-aca", sn["snet-aca"][1], note="delegated: Microsoft.App",
           props=[("Holds", sn["snet-aca"][2]),
                  ("NSG", f"{nsg_aca}: out 443 to hub snet-pe {GW_SNET[env]} (the gateway) and to the landing zone's snet-pe "
                          f"{sn['snet-pe'][1]} (its Key Vault) + Microsoft service tags; deny Internet")])
    d.container("cae" + e, x0 + 32, y0 + 244, 210, 184, "plain", r["aca_env"], icon="containerapps", val="internal · private IP only",
                props=[("Environment", r["aca_env"]), ("Ingress", "internal: private IP in snet-aca, no public IP"), ("Plan", "Consumption, scale to zero"),
                       ("Logs", f"{r['app_law']} (ADR-031)"), ("Infrastructure RG", r["cae_infra_rg"]),
                       ("Exists", "only while runtime_enabled = true (agent-staff-assistant-down sets false, nightly 01:30 UTC)")])
    d.node("ca" + e, x0 + 42, y0 + 286, "containerapps", r["app"], val="staff assistant", w=190,
           props=[("Container app", r["app"] + " (the staff assistant; one per container agent, ADR-052)"),
                  ("Runs", "Python agent (Microsoft Agent Framework), agents/staff-assistant/"), ("Identity", r["app_identity"] + " (its own)"),
                  ("Calls", "gpt-5-mini + text-embedding-3-small through the gateway, with its token and its gateway key"),
                  ("Gateway key", f"read at run time from {r['key_vault']} (GATEWAY_KEY_SECRET_URI, its own identity, the private "
                                  "endpoint), kept in memory, sent as the api-key header (ADR-053)"),
                  ("Image", f"{SHARED['acr']} (digest promoted dev → prod)")])
    d.node("caj" + e, x0 + 42, y0 + 356, "test", r["test_job"], val="T1, T3–T6, T8, T11, T14", w=190,
           props=[("Container Apps job", r["test_job"] + " (one per container agent)"),
                  ("Started by", "the smoke stage of agent-staff-assistant-cd and -up, through ARM"),
                  ("Runs", "python -m smoke, the agent's own image (ADR-044), inside the landing zone VNet (page 13)"),
                  ("Identities", f"{r['app_identity']} and {r['probe_identity']} (T4)"),
                  ("Gateway key", "reads the agent's key once from the landing zone's Key Vault; T14 calls without it, T3 with the "
                                  "key and no token, T4 with the probe's token and the agent's key"),
                  ("From outside instead", "T2 (lab-up, without a key: 401 subscription_key_missing on both entrances), T7, T9, "
                                           "T10, T11's log check, T12 (your az login) and T13 (usage pipeline only): scripts in "
                                           "aiplz-platform/scripts")])
    d.snet("sape" + e, x0 + 22, y0 + 448, 230, 80, "snet-pe", sn["snet-pe"][1],
           props=[("Holds", sn["snet-pe"][2]), ("NSG", f"nsg-agent-sta-pe-{env}-eus2: in 443 from snet-aca only")])
    # The landing zone's Key Vault (ADR-053): its agents' gateway keys, reached only through this private endpoint.
    d.row("kvpe" + e, x0 + 46, y0 + 484, "keyvault", r["key_vault_pe"], val=f"→ {r['key_vault']}", w=196, kind="Private endpoint",
          props=[("Private endpoint", f"{r['key_vault_pe']} in the landing zone's snet-pe (no DNS zone group)"),
                 ("Key Vault", f"{r['key_vault']} in {app['rg']}: Standard, RBAC only, public network access off, purge "
                               "protection, soft delete 7 days, firewall Deny"),
                 ("Holds", "aiplz-gateway-key-<agent>: one secret per onboarded container agent, written by aiplz-gateway-config "
                           "over the ARM management plane, never by the workload"),
                 ("Readers", "each agent's identity: Key Vault Secrets User on its own secret only"),
                 ("DNS", "privatelink.vaultcore.azure.net (hub), linked to this VNet; the A record is written by the "
                         "landing-zone attachment"),
                 ("Uptime", "always on: kept by lab-down, like the VNet and the identities"), ("Decision", "ADR-053")])
    # B: hub VNet + gateway (dev and prod are built the same way: Standard v2, private endpoint in, VNet integration out)
    hs = {s[0]: s for s in hub["subnets"]}
    hub_h = 444
    d.container("vhub" + e, x0 + 282, y0 + 136, 290, hub_h, "vnet", hub["vnet"], icon="vnet", val=hub["cidr"], sub=hub["rg"],
                props=[("Address space", hub["cidr"]), ("Resource group", hub["rg"]), ("Subnets", ", ".join(f"{a} {b}" for a, b, _ in hub["subnets"])),
                       ("Peered with", app["vnet"])])
    d.node("apim" + e, x0 + 282, y0 + 48, "apim", r["apim"], val="Standard v2 · 1 unit · 99.95% SLA", sub="PaaS: PE in, VNet integration out", w=290,
           props=[("Name", r["apim"]), ("SKU", r["apim_sku"]), ("Mode", r["apim_mode"]), ("Hostname", r["apim_host"]),
                  ("Gateway keys", "a key on every call, both entrances: one product and subscription per onboarded agent "
                                   "(aiplz-<app>), linked to the API of its kind; the built-in all-access subscription suspended "
                                   "(ADR-053)"),
                  ("Reached at", f"its private endpoint {r['pe'][0]} in hub snet-pe ({GW_IP[env]}, new at every lab-up)"),
                  ("Resource group", r["rg_gw"]), ("Cost", r["apim_cost"]), ("Uptime", r["uptime"]), ("Create time", r["apim_create"]),
                  ("Two-pass apply", "an existence probe decides: a new gateway is created open; an existing one gets the public access "
                                     "foundry_agents_enabled asks for: kept on for the Foundry entrance (dev and prod), closed without it; "
                                     "the apply job re-plans and applies again (ADR-035, ADR-050)"), ("Identity", RUNTIME_IDS[0][1])])
    d.snet("sout" + e, x0 + 292, y0 + 192, 270, 124, "snet-apim-out", hs["snet-apim-out"][1], note="delegated: Microsoft.Web · nsg-apim-out",
           props=[("Holds", hs["snet-apim-out"][2]),
                  ("NSG", f"nsg-aiplz-apim-out-{env}-eus2: out 443 to the Foundry private endpoint and to the AzureKeyVault, "
                          "AzureActiveDirectory and AzureMonitor service tags; Internet denied"),
                  ("Optional", "with usage_pipeline_enabled (off in the lab): out 443 and 5671–5672 to the Event Hubs private "
                               "endpoint (rule 140, ADR-051)")])
    d.node("int" + e, x0 + 302, y0 + 244, "route", "VNet integration", val="APIM outbound → snet-pe", w=250,
           props=[("What", "APIM Standard v2 sends its backend calls from this delegated subnet"), ("Glossary", "VNet integration")])
    d.snet("spe" + e, x0 + 292, y0 + 326, 270, 194, "snet-pe", hs["snet-pe"][1], note="APIM inbound + Foundry · nsg-pe",
           props=[("Holds", hs["snet-pe"][2]),
                  ("NSG", f"nsg-aiplz-pe-{env}-eus2: in 443 from the env's app range ({n['block']}) → APIM PE (ASG asg-aiplz-apim-pe-{env}-eus2), "
                          f"from snet-apim-out → Foundry PE (ASG asg-aiplz-aif-pe-{env}-eus2); deny the rest"),
                  ("Optional", f"with usage_pipeline_enabled (off in the lab): pe-evhns-aiplz-{env}, the usage pipeline's Event Hubs "
                               "namespace (zone privatelink.servicebus.windows.net, hub only), and snet-func for its usage ledger "
                               "function (ADR-051)"),
                  ("Optional too", f"with deid_enabled (off in the lab): pe-deid-aiplz-{env}, the de-identification service "
                                   "(its own zone, hub only; nsg-pe rule 120, ADR-048)")])
    d.node("peaif" + e, x0 + 302, y0 + 378, "pep", r["pe"][1], val="→ Foundry account", w=250,
           props=[("Private endpoint", r["pe"][1]), ("Target", r["foundry"]), ("Resource group", r["rg_ai"]),
                  ("DNS", "privatelink.cognitiveservices / openai / services.ai zones (hub VNet only)")])
    d.node("peapim" + e, x0 + 302, y0 + 448, "pep", r["pe"][0], val="inbound → APIM gateway", w=250,
           props=[("Private endpoint", r["pe"][0]), ("Target", r["apim"] + " (gateway)"), ("Private IP", f"{GW_IP[env]} (new at every lab-up)"),
                  ("DNS", "privatelink.azure-api.net, linked to the hub and each landing zone VNet")])
    d.snet("sfree" + e, x0 + 292, y0 + 530, 270, 40, "(free)", hs["(free)"][1], off=True, props=[("Reserved", hs["(free)"][2])])
    # C: monitoring + Foundry
    d.row("appi" + e, x0 + 592, y0 + 48, "appinsights", r["appi"], val="App Insights · token metrics", w=264,
          props=[("App Insights", r["appi"]), ("Resource group", r["rg_mon"]),
                 ("Receives", "llm-emit-token-metric (app, model, env, entrance), APIM + app telemetry (Entra auth, local auth off), the "
                              "gateway's masked prompt and completion traces"),
                 ("Ingestion", "public endpoint via the AzureMonitor service tag (lab compromise)")])
    d.row("law" + e, x0 + 592, y0 + 88, "loganalytics", r["law"], val="Log Analytics workspace", w=264,
          props=[("Workspace", r["law"]), ("Resource group", r["rg_mon"]),
                 ("Holds", "App Insights data and APIM logs (no raw bodies; prompts and completions only masked); Container Apps "
                           f"logs go to the landing zone's own {r['app_law']} (ADR-031)"),
                 ("Optional", "with usage_pipeline_enabled (off in the lab): AiplzUsage_CL, one usage row per gateway call, fed "
                              "through Event Hubs by the usage ledger function (ADR-051)")])
    d.text(x0 + 592, y0 + 136, f"both in {r['rg_mon']}", "t-small")
    d.container("aif" + e, x0 + 592, y0 + 250, 264, 190, "plain", r["foundry"], icon="foundry", val=f"AIServices · {r['rg_ai']}",
                props=[("Account", r["foundry"]), ("Kind", "AIServices (Foundry)"), ("Resource group", r["rg_ai"]),
                       ("Public network access", "disabled — only through the private endpoint"),
                       ("Callers", "APIM's managed identity only (Cognitive Services OpenAI User for the models, Cognitive Services "
                                   "User for Content Safety and PII detection)")])
    for i, (m, typ, cap, use) in enumerate(r["models"]):
        d.row(f"m{i}" + e, x0 + 602, y0 + 294 + 40 * i, "model", m, val=f"{typ} · {cap}K TPM", w=244,
              props=[("Deployment", m), ("Type", typ), ("Capacity", f"{cap}K tokens per minute"), ("Use", use)])
    d.row("cs" + e, x0 + 602, y0 + 374, "safety", "Content Safety", val="Prompt Shields", w=244,
          props=[("Used by", "llm-content-safety policy in APIM (ADR-018)"), ("Auth", "APIM managed identity")])
    d.text(x0 + 604, y0 + 428, "public access off · private endpoint only", "t-small")
    # DNS strip
    d.container("dns" + e, x0 + 12, y0 + 600, 844, 166, "plain", f"Private DNS zones · {env}", icon="dnszone",
                props=[("Zones", ", ".join(q[0] for q in z)), ("Decision", "ADR-014")])
    pos = [(x0 + 22, y0 + 642, 410), (x0 + 442, y0 + 642, 404), (x0 + 22, y0 + 682, 410), (x0 + 442, y0 + 682, 404),
           (x0 + 22, y0 + 722, 410)]
    if len(z) > len(pos):
        raise ValueError(f"p03: {len(z)} DNS zones in {env}, room for {len(pos)}")
    for i, ((zone, linked, rec, why), (zx, zy, zw)) in enumerate(zip(z, pos)):
        d.row(f"z{i}" + e, zx, zy, "dnszone", zone, val=f"linked: {linked}", w=zw,
              props=[("Zone", zone), ("Linked to", linked), ("Records", rec)] + ([("Why", why)] if why else []))

    # flows
    d.flow("fid" + e, [(x0 + 240, y0 + 136), (x0 + 240, 240), (880 if env == "dev" else 1320, 240), (880 if env == "dev" else 1320, 146)], "id",
           label=f"token for api://{r['entra_app']}", lx=(580 if env == "dev" else 1235), ly=236,
           props=[("From", r["app_identity"]), ("To", "Microsoft Entra ID"), ("Scope", f"api://{r['entra_app']}/.default"),
                  ("Audience in the token", f"{r['entra_app']}'s client ID (v2 token, ADR-027)")])
    d.flow("fdnsa" + e, [(x0 + 232, y0 + 538), (x0 + 232, y0 + 642)], "dns", both=True,
           props=[("Question", f"{r['apim_host']}?"), ("Public record", "CNAME → ….privatelink.azure-api.net"),
                  ("Answer", f"the APIM private endpoint's IP ({GW_IP[env]}) from the linked privatelink.azure-api.net zone")])
    hb = y0 + 136 + hub_h
    d.flow("fdnsh" + e, [(x0 + 500, hb), (x0 + 500, y0 + 642)], "dns", both=True, props=[("Question", f"{r['foundry']}.cognitiveservices.azure.com?"), ("Answer", "pe IP via privatelink zone")])
    d.flow("fpeer" + e, [(x0 + 262, y0 + 500), (x0 + 282, y0 + 500)], "peer", both=True, speed=45,
           props=[("Peering", f"{app['vnet']} ↔ {hub['vnet']}"), ("Created by", "aiplz-gateway-config onboarding")])
    d.flow("fd1" + e, [(x0 + 232, y0 + 317), (x0 + 268, y0 + 317), (x0 + 268, y0 + 485), (x0 + 302, y0 + 485)], "data", speed=80,
           props=[("Hop", "app → APIM private endpoint, 443"), ("Header", "Authorization: Bearer <managed identity token>"),
                  ("And", "api-key: <its gateway key> (ADR-053)")])
    d.flow("fkv" + e, [(x0 + 232, y0 + 335), (x0 + 247, y0 + 335), (x0 + 247, y0 + 501), (x0 + 242, y0 + 501)], "data", speed=60,
           props=[("Hop", f"app → {r['key_vault_pe']} → {r['key_vault']}, 443"),
                  ("Reads", "its secret aiplz-gateway-key-<agent>, with its own identity (token for https://vault.azure.net)"),
                  ("When", "at run time, and again after a 401 subscription_key_invalid (a rotated key)")])
    d.flow("fd1b" + e, [(x0 + 302, y0 + 462), (x0 + 276, y0 + 462), (x0 + 276, y0 + 85), (x0 + 282, y0 + 85)], "data", speed=80,
           props=[("Hop", "private endpoint → APIM Standard v2 (Microsoft backbone)")])
    d.flow("fd2" + e, [(x0 + 525, y0 + 122), (x0 + 525, y0 + 244)], "data", speed=80, props=[("Hop", "APIM → its VNet integration subnet")])
    d.flow("fd2b" + e, [(x0 + 525, y0 + 306), (x0 + 525, y0 + 378)], "data", speed=80, props=[("Hop", "snet-apim-out → Foundry private endpoint")])
    d.flow("flog" + e, [(x0 + 572, y0 + 65), (x0 + 592, y0 + 65)], "log", speed=60, props=[("Sends", "token metrics, gateway logs and masked content traces; no raw bodies")])
    d.flow("fd3" + e, [(x0 + 552, y0 + 409), (x0 + 592, y0 + 409)], "data", speed=80, props=[("Hop", "private endpoint → Foundry deployment")])
    # The optional Foundry project of the landing zone (ADR-050): its prompt agents reach the gateway's Foundry entrance from
    # Microsoft's managed agent inference plane, not through the VNet.
    d.row("fpa" + e, x0 + 592, y0 + 204, "foundry", r["foundry_project"], val="prompt agents · optional",
          w=264, kind="Foundry project",
          props=[("Project", f"{r['foundry_project']} in aif-agent-sta-{env}-eus2-<sfx> ({app['rg']}): one project per Foundry "
                             f"agent of the workload, in the landing zone's one Foundry resource (ADR-052)"),
                 ("Agents", "Foundry Agent Service v2 prompt agents; model aiplz-gateway/gpt-5-mini (a connected model)"),
                 ("Path", "Microsoft's managed agent inference plane → the gateway's public /foundry/openai, guarded by "
                          "identity and gateway key, not by the network"),
                 ("Gateway key", "the project's connection aiplz-gateway sends it as its api-key header; written by the "
                                 "project's onboarding state (ADR-053)"),
                 ("Then", "the same policies as a container agent; the gateway → model hop stays private"),
                 ("In the lab", "none unless the team adds a Foundry agent to infra/agents.tf (page 07); T12 proves it"),
                 ("Decision", "ADR-050, ADR-052")])
    d.flow("ffa" + e, [(x0 + 592, y0 + 221), (x0 + 580, y0 + 221), (x0 + 580, y0 + 92), (x0 + 572, y0 + 92)], "data", speed=60,
           props=[("Call", "POST https://<apim>.azure-api.net/foundry/openai/deployments/gpt-5-mini/chat/completions"),
                  ("From", "Microsoft's managed agent inference plane, over the internet (the one named exception, ADR-050)"),
                  ("Token", f"the project's managed identity, audience api://app-aigw-{env}"),
                  ("Key", "the project's gateway key, header api-key of its connection aiplz-gateway (ADR-053)"),
                  ("Checked by", "gateway key, token, caller registry (kind foundry-project), key binding, limits, PII step: "
                                 "identity and key, not network")])


def p03():
    d = D(1810, 1163)
    # ---- top band: Azure DevOps, ARM, Entra
    d.container("ado", 20, 20, 600, 150, "plain", f"Azure DevOps · {ADO['org']}", icon="devops",
                val="2 projects (ADR-047) · Terraform · plan → approve → apply",
                props=[("Organisation", ADO["url"]), ("Projects", " · ".join(f"{p_['name']} ({p_['team']})" for p_ in ADO["projects"])),
                       ("Grant", ADO["grant"])])
    # The two projects (ADR-047) as dashed frames behind their repositories; hover names them.
    for fid, prj, fx, fw in (("prj-p", PRJ[ADO["project"]], 30, 390), ("prj-a", PRJ[ADO["agent_project"]], 420, 195)):
        d.raw(f'<g {D._attrs(fid, "Project " + prj["name"], "Azure DevOps project", [("Team", prj["team"]), ("Repositories", ", ".join(prj["repos"])), ("Pipelines", prj["pipelines"]), ("Created", prj["how"])], "hit")}>'
              f'<rect class="c-zone" x="{fx}" y="61" width="{fw}" height="44" rx="5"/></g>', layer="back")
    for i, key in enumerate(("platform", "gwcfg", "agent")):
        rp = REPO[key]
        d.row(f"repo-{key}", 35 + 195 * i, 66, "repo", rp["name"], val=f"project {rp['project']}", w=185,
              props=[("Repository", rp["name"]), ("Project", rp["project"]), ("Owner", rp["persona"]),
                     ("Pipelines", ", ".join(REPO_PIPES[key])), ("State", rp["state"])])
    d.row("pipes", 35, 112, "pipeline", f"{len(PIPELINES)} pipelines", val="CI on PR · CD on merge to main", w=280,
          props=[(p[0], f"{PROJECT_OF[p[0]]} · {p[2]}: {p[3]}") for p in PIPELINES])
    d.row("agents", 325, 112, "pool", "Microsoft-hosted agents", val="ubuntu-latest · 1 parallel job", w=285,
          props=[("Agents", ADO["agents"]), ("Grant", ADO["grant"]), ("Network", "on the internet, outside our VNets (ADR-010)")])
    d.node("arm", 640, 70, "monitor", "Azure Resource Manager", val="public control plane", sub="management.azure.com", w=200,
           props=[("What", "Azure's management API: every create, change and delete goes through it"),
                  ("Reached from", "Microsoft-hosted agents over the internet, with Entra tokens from federated service connections"),
                  ("Private?", "No — the control plane is public; the data plane (app → gateway → model) is private (ADR-010, ADR-013)")])
    d.container("entra", 860, 20, 932, 150, "zone", f"Microsoft Entra ID · {TENANT['name']}", icon="entra",
                val=f"{TENANT['domain']} · {TENANT['licence']}", props=[("Tenant ID", TENANT["id"]), ("Licence", TENANT["licence"])])
    ents = [("e-app-dev", 875, 66, "app", "app-aigw-dev", "scope api://app-aigw-dev/.default", ENTRA_APPS[0]),
            ("e-id-dev", 875, 112, "uami", RES["dev"]["app_identity"], "agent identity · dev (+ probe, T4)", None),
            ("e-app-prod", 1178, 66, "app", "app-aigw-prod", "scope api://app-aigw-prod/.default", ENTRA_APPS[1]),
            ("e-id-prod", 1178, 112, "uami", RES["prod"]["app_identity"], "agent identity · prod (+ probe, T4)", None),
            ("e-apim", 1481, 66, "uami", "APIM system identities", "Cognitive Services roles on Foundry", None),
            ("e-pipe", 1481, 112, "uami", "Pipeline identities", f"12 · federated · {SHARED['rg_cicd']}", None)]
    for eid, x, y, icon, label, val, ea in ents:
        if ea:
            pr = [("App registration", ea[0]), ("Role", ea[1]), ("Notes", ea[2]),
                  ("Accepted audience", "its client ID (v2 tokens) or its App ID URI (v1), ADR-027")]
        elif eid.startswith("e-id"):
            env = eid.rsplit("-", 1)[1]
            pr = [("Managed identity", label), ("Rights", RUNTIME_IDS[1][1]), ("Uses", RUNTIME_IDS[1][2]),
                  ("Probe identity", f"{RES[env]['probe_identity']}: {RUNTIME_IDS[2][1]} — {RUNTIME_IDS[2][2]}")]
        elif eid == "e-apim":
            pr = [("Identity", RUNTIME_IDS[0][0]), ("Rights", RUNTIME_IDS[0][1]), ("Uses", RUNTIME_IDS[0][2])]
        else:
            pr = [(p[0], p[2]) for p in PIPELINE_IDS] + [("Resource group", f"{SHARED['rg_cicd']} (created by bootstrap)"),
                                                          ("Decision", "ADR-022, ADR-030")]
        d.row(eid, x, y, icon, label, val=val, w=296, props=pr)

    # ---- subscription
    d.container("sub", 20, 190, 1772, 958, "sub", SUB["name"], icon="sub", cap="Subscription · Free Trial · East US 2",
                val=f"{SUB['id']} · budget $150 with alerts",
                props=[("Subscription ID", SUB["id"]), ("Offer", SUB["offer"]), ("Region", SUB["region"]), ("Budget", SHARED["budget"])])
    _env_block(d, "dev", 36, 248)
    _env_block(d, "prod", 914, 248)
    d.container("rg-state", 36, 1046, 560, 90, "rg", SHARED["rg_state"], icon="rg", val="Terraform state · public endpoint, Entra-only",
                props=[("Account", SHARED["state_sa"]), ("Containers", ", ".join(SHARED["state_containers"])), ("Key", SHARED["state_key"]),
                       ("Decision", "ADR-011")])
    d.row("st", 48, 1088, "state", SHARED["state_sa"],
          val=f"{len(SHARED['state_containers'])} containers: " + " · ".join(c.replace("tfstate-", "") for c in SHARED["state_containers"]), w=536,
          props=[("Shared keys", "off (Entra only)"), ("Reached by", "the pipelines over the public endpoint (lab compromise)")])
    d.container("rg-shared", 612, 1046, 560, 90, "rg", SHARED["rg_app_shared"], icon="rg", val="shared by dev and prod",
                props=[("Registry", SHARED["acr"]), ("SKU", SHARED["acr_sku"]), ("Decision", "ADR-012: build once, promote the digest")])
    d.row("acr", 624, 1088, "acr", SHARED["acr"], val="ACR Basic · public endpoint, Entra-only, admin off", w=536,
          props=[("Push", "agent-staff-assistant-cd (AcrPush; one repository per container agent)"),
                 ("Pull", "the agent identities (AcrPull), via the AzureContainerRegistry tag")])
    d.container("guard", 1188, 1046, 590, 90, "note", "Cost guardrails", icon="budget", props=[("Budget", SHARED["budget"]), ("Decision", "ADR-021")])
    d.lines(1200, 1088, [SHARED["budget"], "nightly lab-down 02:00 UTC of both environments"], "t-small", gap=15)

    # ---- deploy flows
    d.flow("fm1", [(610, 129), (640, 129)], "mgmt", speed=60, props=[("Hop", "pipeline job → ARM with a federated Entra token")])
    d.flow("fm2", [(740, 144), (740, 190)], "mgmt", speed=60, props=[("Hop", "ARM creates and changes every resource in sub-platform")])
    d.flow("fstate", [(28, 170), (28, 1091), (36, 1091)], "mgmt", speed=90, props=[("Hop", "Terraform reads and writes state over the public endpoint")])

    # ---- callouts (shown only in their step)
    X0, X1, Y0 = 36, 914, 248
    d.callout("c1", X0 + 14, Y0 + 52, 228, 1, ["Token and gateway key", "Entra token for api://app-aigw-dev",
                                              "key from its Key Vault (private)"], kind="id")
    d.callout("c2", X0 + 14, Y0 + 546, 212, 2, ["Name → private IP", "privatelink.azure-api.net is", "linked: A → the APIM PE IP"], kind="dns")
    d.callout("c3", X0 + 598, Y0 + 140, 252, 3, ["Across the peering", "landing zone → pe-apim in snet-pe;", "nsg-pe allows the env's range"], kind="data")
    d.callout("c4", X0 + 598, Y0 + 140, 252, 4, ["Key, then policies", "key → private source → token →",
                                                  "allow-list + key binding → limit →", "PII mask → content safety"], kind="data")
    d.callout("c5", X0 + 598, Y0 + 140, 252, 5, ["APIM's own identity", "token for Cognitive Services; out", "via snet-apim-out → pe-aif"], kind="data")
    d.callout("c6", X0 + 598, Y0 + 140, 252, 6, ["Answer + token metric", "response back the same way;", "tokens per app → App Insights"], kind="data")
    d.callout("c7", X1 + 598, Y0 + 140, 252, 7, ["Prod: built the same way", "pe-apim in, snet-apim-out out;", "own ranges, 300K TPM, approvals"], kind="data")
    d.callout("c8", 920, 196, 390, 8, ["Deploy: public control plane", "agents → ARM; state and images: public endpoints, Entra-only"], kind="id")

    steps = [
        {"title": "Token and gateway key first", "text": "The staff assistant (ca-agent-sta-asst-dev) asks its managed identity "
         "id-agent-sta-asst-dev-eus2 for an Entra token for the scope api://app-aigw-dev/.default; the v2 token carries "
         "app-aigw-dev's client ID as its audience (ADR-027). It also reads its gateway key, the secret "
         f"aiplz-gateway-key-staff-assistant, from the landing zone's Key Vault {RES['dev']['key_vault']} through its private "
         "endpoint in snet-pe. Badge and door code: the token says who calls, the key which door is the agent's, and the gateway "
         "wants both, from the same agent (ADR-053). The app holds the secret's URI, never a stored key; the identities stay "
         "keyless towards Azure.",
         "focus": ["ca-dev", "e-id-dev", "e-app-dev", "kvpe-dev", "c1"], "flows": ["fid-dev", "fkv-dev"]},
        {"title": "Name → private IP", "text": "The app resolves the gateway hostname. Azure DNS reads its public record, a CNAME to "
         "….privatelink.azure-api.net, and answers from that private zone, which onboarding linked to the landing zone VNet: the private IP of "
         "pe-apim-aiplz-dev in hub snet-pe (10.60.0.64/26; the IP is new at every lab-up), never a public one.",
         "focus": ["ca-dev", "vapp-dev", "dns-dev", "z0-dev", "c2"], "flows": ["fdnsa-dev"]},
        {"title": "Across the peering", "text": "The HTTPS call, with the token and the api-key header, leaves snet-aca (nsg-agent-sta-aca-dev-eus2 allows data only to hub snet-pe on "
         "443) and crosses the hub ↔ landing zone peering to the APIM private endpoint (nsg-aiplz-pe-dev-eus2 allows the dev range on 443, to the "
         "endpoint's application security group). The private endpoint hands it to APIM over the Microsoft backbone.",
         "focus": ["ca-dev", "vapp-dev", "vhub-dev", "spe-dev", "peapim-dev", "apim-dev", "c3"], "flows": ["fpeer-dev", "fd1-dev", "fd1b-dev"]},
        {"title": "Gateway policies", "text": "Before any policy, APIM checks the gateway key → else 401 subscription_key_missing "
         "or subscription_key_invalid. /openai then checks that the call came from the platform's network (through the private "
         "endpoint or from the dev block) → else 403 private_access_only. APIM validates the token (audience, tenant) → 401 if wrong; the "
         "API policy includes one fragment per onboarded agent, which matches the token's object ID → else 403, and checks the key "
         "is that agent's own (the key binding) → else 403 subscription_mismatch; the agent's fragment applies its token limit → 429; the PII step "
         "replaces names, phone numbers and record numbers with placeholders such as [[PERSON_1]] (ADR-048); content safety "
         "(Prompt Shields) checks the masked text → 403.",
         "focus": ["apim-dev", "c4"], "flows": ["fd1-dev", "fd1b-dev"]},
        {"title": "Managed identity to Foundry", "text": "The agent's key is removed first; the backend carries APIM's own "
         "credentials: its system identity (Cognitive Services "
         "OpenAI User) gets a token for Cognitive Services and calls gpt-5-mini, out through VNet integration in snet-apim-out to pe-aif-aiplz-dev. "
         "nsg-aiplz-apim-out-dev-eus2 allows that endpoint and three Microsoft service tags (Key Vault, Entra, Azure Monitor) and denies the "
         "internet. The private IP comes from privatelink zones linked to the hub only.",
         "focus": ["apim-dev", "sout-dev", "int-dev", "peaif-dev", "aif-dev", "m0-dev", "z1-dev", "e-apim", "c5"],
         "flows": ["fd2-dev", "fd2b-dev", "fd3-dev", "fdnsh-dev"]},
        {"title": "Answer and token metric", "text": "The completion returns the same way; the gateway puts the personal values back in "
         "place of the placeholders. llm-emit-token-metric records prompt, completion and total tokens per app, model, env and "
         "entrance in App Insights (showback). Raw bodies are never logged: only the gateway's masked prompt and completion reach App Insights, as "
         "traces (page 11).",
         "focus": ["apim-dev", "appi-dev", "law-dev", "ca-dev", "c6"], "flows": ["fd1-dev", "fd1b-dev", "fd2-dev", "fd2b-dev", "fd3-dev", "flog-dev"]},
        {"title": "Prod: built the same way", "text": "Dev and prod are built the same way: in through the private endpoint pe-apim-aiplz-prod, out "
         "through VNet integration in snet-apim-out to pe-aif-aiplz-prod. Azure rejects creating APIM closed, so the gateway stack checks "
         "whether APIM exists: a new one is created open and the same run applies again, which sets public access as foundry_agents_enabled "
         "says: kept on for the Foundry entrance in both environments (ADR-035, ADR-050). Only the values differ: address ranges, model "
         "capacity (300K TPM), prod approvals, app-aigw-prod.",
         "focus": ["apim-prod", "peapim-prod", "int-prod", "sout-prod", "peaif-prod", "aif-prod", "ca-prod", "z0-prod", "c7"],
         "flows": ["fd1-prod", "fd1b-prod", "fd2-prod", "fd2b-prod", "fd3-prod", "fpeer-prod"]},
        {"title": "The landing zone's own logs, vault and probe", "text": "Beside its VNet, rg-agent-sta-dev-eus2 holds the landing "
         "zone's own Log Analytics workspace log-agent-sta-dev-eus2: Container Apps logs stay with the workload team (ADR-031); agent "
         "telemetry still goes to the platform's App Insights in rg-aiplz-mon-dev-eus2. Its Key Vault "
         f"{RES['dev']['key_vault']} holds the agents' gateway keys and is reached only through "
         f"{RES['dev']['key_vault_pe']} in snet-pe; privatelink.vaultcore.azure.net in the hub answers for it (ADR-053). The "
         "probe identity id-agent-sta-probe-dev-eus2 is never onboarded: the test job uses it to prove a stranger gets 403, even "
         "with the agent's key (T4).",
         "focus": ["lawa-dev", "probe-dev", "vapp-dev", "cae-dev", "caj-dev", "sape-dev", "kvpe-dev", "z3-dev", "appi-dev",
                   "law-dev", "e-id-dev"], "flows": []},
        {"title": "Foundry prompt agents: a second, public door", "text": "A workload may also have Foundry agents: Agent "
         "Service v2 prompt agents, each in its own Foundry project in the landing zone's one Foundry resource (new Microsoft Foundry, "
         "no model deployment of its own). "
         "Their model calls come from Microsoft's managed agent inference plane, not from the VNet, so they reach the gateway's public "
         "/foundry/openai entrance with the project's managed identity token and the agent's gateway key, which the project's "
         "connection aiplz-gateway sends as its api-key header. Identity and key guard this door, not the network; the same "
         "policies run, and the gateway → model hop stays private. A project's key opens /foundry/openai only, an app's key "
         "/openai only, and /openai still answers only the private path (403 private_access_only otherwise). Both gateways keep "
         "public access for this entrance (ADR-050, ADR-053, T12).",
         "focus": ["fpa-dev", "fpa-prod", "apim-dev", "apim-prod", "peaif-dev", "aif-dev"], "flows": ["ffa-dev", "ffa-prod", "fd2-dev", "fd2b-dev", "fd3-dev"]},
        {"title": "Deploy path", "text": "Pipelines run on Microsoft-hosted agents on the internet and deploy through Azure Resource Manager, the public "
         "control plane, as the 12 pipeline identities in rg-aiplz-cicd-eus2. Terraform state and container images also use public endpoints "
         "with Entra-only access. The workload's data plane stays private.",
         "focus": ["ado", "pipes", "agents", "arm", "e-pipe", "rg-state", "st", "rg-shared", "acr", "c8"], "flows": ["fm1", "fm2", "fstate"]},
    ]
    notes = (f"<p>Everything in one subscription, two environments side by side, built the same way. Each has an AI hub VNet (the gateway's "
             f"integration subnet and private endpoints) and one {term('agent workload')}'s landing zone VNet, joined by "
             f"{term('VNet peering')} once its {term('landing-zone attachment')} is onboarded, whatever the number of its agents "
             f"({adr(15)}, {adr(52)}). "
             f"Both gateways run on demand ({adr(25)}). Values on the canvas come from the code (release {RELEASE}); the first build creates dev, then prod ({pg('12', '12 · Setup guide', 'build')}).</p>"
             + talk(f"Say it in one line: “{LAB['rule']}” Then show the hops: token and {term('gateway key')}, DNS, peering, "
                    f"policies, managed identity, private endpoint.",
                    f"Be explicit about what is not private: the control plane and build agents ({adr(10)}, {adr(13)}); in the hospital they move "
                    f"into the VNet (Managed DevOps Pool, private endpoints, AMPLS).",
                    f"Dev and prod are built the same way (Standard v2, private endpoint in, VNet integration out, two-pass apply) and run the "
                    f"same code with different values: address ranges, model capacity, approvals, Entra resource app ({adr(4)}, {adr(5)}, {adr(6)}). "
                    f"Keeping dev and prod on one pattern is standard practice; a hospital's prod would run 2+ units across zones, or Premium "
                    f"with VNet injection for full network control (not used here).")
             + f"<p>Next: {pg('04')}</p>")
    return page("03-architecture.html", "Architecture",
                "The whole lab on one canvas: Azure DevOps and Entra ID on top, sub-platform below with dev and prod side by side, built the same "
                "way — the gateway with its hub VNet, the agent's VNet and Key Vault, Foundry behind a private endpoint, private DNS and "
                "monitoring — and the "
                "shared state and registry.",
                d, steps, boxes=("sub", "rg", "vnet", "snet", "zone"), flows=("data", "dns", "peer", "id", "log", "mgmt"), notes=notes,
                below=_p03_below(),
                learn=["Every resource of the lab, with its name, address range and tier",
                       f"The end-to-end request hop by hop: token and {term('gateway key')} (from the landing zone's "
                       f"{term('Key Vault')}), DNS, peering, policies, managed identity, private endpoint ({adr(53)})",
                       f"How apps reach the gateway privately in both environments ({term('private endpoint')} in, {term('VNet integration')} "
                       f"out, {term('two-pass apply')}), and its one public entrance for Foundry prompt agents, guarded by identity "
                       f"and a gateway key, not by the network",
                       f"What is private and what is deliberately not ({term('lab compromise', 'lab compromises')})"],
                sources="data.py: NET, DNS, RES, SHARED, ENTRA_APPS, RUNTIME_IDS, PIPELINES, COMPROMISES, NSG, ASGS. "
                        "Code: aiplz-platform modules/agent-landing-zone (key-vault.tf), aiplz-gateway-config "
                        "modules/app-onboarding (gateway-key.tf). Decisions ADR-004–006, 010–015, 021, 025, 027, 029, 031, 035, 047, "
                        "050, 053.")


def _gw_subnets(env):
    s = NET[env]["hub"]["subnets"]
    return f"snet-apim-out {s[0][1]} (out, VNet integration) + snet-pe {s[1][1]} (inbound private endpoint)"


def _approvals(env):
    ap = [(e, a) for e, a in ADO_ENVS if e.endswith("-" + env)]
    if all(a == "none" for _, a in ap):
        return "none: every stage applies right after merge"
    return "<br>".join(f"<code>{e}</code>: {a}" for e, a in ap)


def _p03_below():
    dv, pr = RES["dev"], RES["prod"]
    rgs = lambda r: "<br>".join(f"<code>{r[k]}</code> ({w})" for k, w in (("rg_net", "hub network, DNS, lab-state tag"),
                                                                            ("rg_mon", "Log Analytics, App Insights"),
                                                                            ("rg_ai", "Foundry"), ("rg_gw", "APIM")))
    rows = [
        ("Platform resource groups", rgs(dv), rgs(pr)),
        ("Hub VNet", f"<code>{NET['dev']['hub']['vnet']}</code> {NET['dev']['hub']['cidr']}", f"<code>{NET['prod']['hub']['vnet']}</code> {NET['prod']['hub']['cidr']}"),
        ("App VNet", f"<code>{NET['dev']['app']['vnet']}</code> {NET['dev']['app']['cidr']}", f"<code>{NET['prod']['app']['vnet']}</code> {NET['prod']['app']['cidr']}"),
        ("APIM", f"<code>{dv['apim']}</code>", f"<code>{pr['apim']}</code>"),
        ("APIM tier", dv["apim_sku"], pr["apim_sku"]),
        ("Network pattern", dv["apim_mode"], pr["apim_mode"]),
        ("Gateway subnets", _gw_subnets("dev"), _gw_subnets("prod")),
        ("Gateway private IP", f"<code>{dv['pe'][0]}</code> · {GW_IP['dev']} (hub snet-pe), new at every lab-up",
         f"<code>{pr['pe'][0]}</code> · {GW_IP['prod']} (hub snet-pe), new at every lab-up"),
        ("Gateway DNS zone", f"<code>{DNS['dev'][0][0]}</code>", f"<code>{DNS['prod'][0][0]}</code>"),
        ("Public access", f"on (foundry_agents_enabled): only for the Foundry entrance /foundry/openai, guarded by token and "
                          f"gateway key; /openai answers 403 private_access_only outside the private endpoint and "
                          f"{NET['dev']['block']} ({adr(35)}, {adr(50)}, {adr(53)}); {test_link('T9')} checks the switch, "
                          f"{test_link('T2')} the refusal",
         f"on (foundry_agents_enabled): only for the Foundry entrance /foundry/openai, guarded by token and gateway key; "
         f"/openai answers 403 private_access_only outside the private endpoint and {NET['prod']['block']} ({adr(35)}, "
         f"{adr(50)}, {adr(53)}); {test_link('T9')} checks the switch, {test_link('T2')} the refusal"),
        ("Create time · cost", f"{dv['apim_create']} · {dv['apim_cost']}", f"{pr['apim_create']} · {pr['apim_cost']}"),
        ("Foundry account", f"<code>{dv['foundry']}</code>", f"<code>{pr['foundry']}</code>"),
        ("Models (TPM)", "<br>".join(f"{m} {t} {c}K" for m, t, c, _ in dv["models"]), "<br>".join(f"{m} {t} {c}K" for m, t, c, _ in pr["models"])),
        ("Private endpoints", ", ".join(dv["pe"]) + f" (optional: pe-deid-aiplz-dev, pe-evhns-aiplz-dev); in the landing zone "
         f"{dv['key_vault_pe']}",
         ", ".join(pr["pe"]) + f" (optional: pe-deid-aiplz-prod, pe-evhns-aiplz-prod); in the landing zone {pr['key_vault_pe']}"),
        ("Monitoring", f"<code>{dv['law']}</code> · <code>{dv['appi']}</code>", f"<code>{pr['law']}</code> · <code>{pr['appi']}</code>"),
        ("Container Apps", f"<code>{dv['aca_env']}</code>: {dv['app']}, {dv['test_job']}", f"<code>{pr['aca_env']}</code>: {pr['app']}, {pr['test_job']}"),
        ("Landing zone logs", f"<code>{dv['app_law']}</code> ({adr(31)})", f"<code>{pr['app_law']}</code> ({adr(31)})"),
        ("Landing zone Key Vault", f"<code>{dv['key_vault']}</code>: the agents' {term('gateway key', 'gateway keys')}, private, "
                                   f"always on ({adr(53)})",
         f"<code>{pr['key_vault']}</code>: the agents' gateway keys, private, always on ({adr(53)})"),
        ("App identity · Entra app", f"<code>{dv['app_identity']}</code> · {dv['entra_app']}", f"<code>{pr['app_identity']}</code> · {pr['entra_app']}"),
        ("Probe identity (T4)", f"<code>{dv['probe_identity']}</code>: never onboarded", f"<code>{pr['probe_identity']}</code>: never onboarded"),
        ("Approvals", _approvals("dev"), _approvals("prod")),
        ("Uptime · cost", f"{dv['uptime']} · {dv['cost_day']}", f"{pr['uptime']} · {pr['cost_day']}"),
    ]
    cmp_ = table(["", '<span class="pill lab">dev</span>', '<span class="pill prod">prod</span>'], [list(r) for r in rows])
    same = call(f"<b>Dev and prod are built the same way</b>: APIM Standard v2, {term('private endpoint')} in, {term('VNet integration')} "
                f"out, {term('two-pass apply')}, same code, both on demand ({adr(4)}, {adr(5)}, {adr(6)}). What still differs is values only: "
                f"address ranges, model capacity (dev {dv['models'][0][2]}K TPM, prod {pr['models'][0][2]}K), approvals (prod stages wait for "
                f"approvers) and the Entra resource app ({dv['entra_app']} / {pr['entra_app']}).")
    shared = kv([("State resource group", f"<code>{SHARED['rg_state']}</code>"), ("State account", f"<code>{SHARED['state_sa']}</code>"),
                 ("State containers", ", ".join(f"<code>{c}</code>" for c in SHARED["state_containers"])), ("State key", f"<code>{ESC(SHARED['state_key'])}</code>"),
                 ("Registry resource group", f"<code>{SHARED['rg_app_shared']}</code>"), ("Registry", f"<code>{SHARED['acr']}</code> · {SHARED['acr_sku']}"),
                 ("Pipeline identities", f"<code>{SHARED['rg_cicd']}</code>: the 12 plan and apply identities ({adr(30)})"),
                 ("Name suffix", f"{SHARED['suffix']} ({adr(32)})"),
                 ("Up or down", SHARED["lab_state_tag"]),
                 ("Budget", SHARED["budget"])])
    notpriv = [c for c in COMPROMISES if c[0] in ("Build agents", "Terraform state", "Container images", "Telemetry", "Tokens, image pulls",
                                                  "Public Foundry entrance", "Secrets")]
    return ("<h2>Dev and prod side by side</h2>" + same + cmp_
            + "<h2>Shared by both environments</h2>" + shared
            + "<h2>The one rule</h2>" + call(f"<b>{LAB['rule']}</b> Proven by {test_link('T1')}, {test_link('T2')} and {test_link('T8')}; "
                                                      f"the exception by {test_link('T12')}.")
            + "<h2>What is not private (on purpose)</h2>"
            + f"<p>The workload's data plane is private, with one named exception: the gateway's {term('Foundry entrance')}, public and "
              f"guarded by identity and a {term('gateway key')} ({adr(50)}, {adr(53)}). These paths use public endpoints with Entra-only access — each one is a "
              f"{term('lab compromise')} with its production alternative ({adr(10)}, {adr(13)}). Full list: {pg('11')}.</p>"
            + labprod(notpriv)
            + f"<p>Next: {pg('04')} — every address, subnet, NSG rule and DNS zone.</p>")


# =====================================================================================================
# not in data.py yet: aiplz-gateway-config/onboarding/examples/landing-zones/sta.yaml and examples/staff-assistant.yaml,
# copied verbatim from the code.
LZ_EXAMPLE_YAML = """\
# Example only (not deployed: pipelines read onboarding/<env>/landing-zones/*.yaml). One agent workload's landing zone
# (aiplz-platform ADR-052): copy it to onboarding/dev/landing-zones/<landing_zone>.yaml and replace the all-zero
# placeholder; CI refuses it in onboarding/dev and onboarding/prod. One file per landing zone, however many agents run
# in it: its state peers the VNet with the hub and links it to privatelink.azure-api.net, once. Each agent then gets
# its own file, onboarding/<env>/<app>.yaml, which names this landing zone.
#   vnet_id: the workload infra's Terraform output vnet_id (its landing_zone_attachment output holds this whole file).
landing_zone: sta              # = file name; the workload code (aiplz-platform bootstrap agent_workloads key)
env: dev
owner_group: grp-agent-sta-devs   # the workload's one owner: every agent file naming sta repeats it
data_boundary: non-phi         # phi (its agents handle highly_confidential data) | non-phi (everything else)
network:
  vnet_id: /subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2
"""
EXAMPLE_YAML = """\
# Example only (not deployed: pipelines read onboarding/<env>/*.yaml). One agent of a workload: copy it to
# onboarding/dev/<app>.yaml and replace the all-zero placeholder; CI refuses it in onboarding/dev and onboarding/prod.
#   object_id:    the agent identity's object (principal) ID from the workload infra's Terraform output (its onboarding
#                 output holds this whole file), not its client ID (guide page 08, common mistakes).
#   landing_zone: the workload code of the landing zone the agent runs in; its own file,
#                 onboarding/dev/landing-zones/<landing_zone>.yaml, attaches the VNet once for all its agents (ADR-052).
# Onboarding also gives the agent its gateway key (ADR-053): the secret aiplz-gateway-key-<app> in the landing zone's
# Key Vault, which the agent reads at run time and sends as the api-key header next to its token.
app: staff-assistant
kind: app                      # optional: app (default, a container agent in a landing zone) | foundry-project
landing_zone: sta              # required; same owner_group and same side of the PHI boundary as sta
env: dev
owner_group: grp-agent-sta-devs
data_origin: synthetic         # made-up data only in the lab, whatever the classification below
callers:                       # object IDs of the agent's managed identities
  - name: id-agent-sta-asst-dev-eus2
    object_id: 00000000-0000-0000-0000-000000000000
models: [gpt-5-mini, text-embedding-3-small]
limits:
  tokens_per_minute: 5000
  tokens_per_month: 500000
content_safety:
  prompt_shields: true
data_protection:                     # required (ADR-048)
  data_classification: confidential  # public | general | confidential | highly_confidential: decides the PII mode
  pii_mode: anonymize                # optional: confidential's default (also allowed: block; detect in dev only)
  detector: language                 # optional: language (default) | deid where the platform runs de-identification
  extra_categories: []               # opt-in: Age, Date; with deid also Hospital, Organization, Profession
  log_content: true                  # masked prompt and completion in the traces; false = sizes and counts only
# key_generation: 2                # optional (ADR-053): raise it to roll the gateway key now (keys also roll every 60 days)
"""
# not in data.py yet: excerpts of aiplz-gateway-config/policies (each kept line is verbatim; … marks lines left out).
FRAGMENT_XML = """\
<fragment>
    …
    <choose>
        <when condition="@{
            var oid = context.Variables.GetValueOrDefault<string>("caller-oid", "");
            return !context.Variables.ContainsKey("caller-app") && context.Variables.GetValueOrDefault<string>("aiplz-entrance", "") == "${entrance}" && (${join(" || ", [for object_id in object_ids : "oid == \\"${object_id}\\""])});
        }">
            <set-variable name="caller-app" value="${app}" />
            <set-variable name="caller-kind" value="${kind}" />
            <set-variable name="content-safety" value="@(${prompt_shields})" />
            <set-variable name="data-classification" value="${data_classification}" />
            <set-variable name="pii-mode" value="${pii_mode}" />
            <set-variable name="pii-detector" value="${detector}" />
            <set-variable name="pii-extra-categories" value="@("${extra_categories}")" />
            <set-variable name="log-content" value="@(${log_content})" />
            <choose>
                <when condition="@(context.Variables.GetValueOrDefault<string>("aiplz-subscription", "") != "${subscription}")">
                …
                        <set-body>{"error": {"code": "subscription_mismatch", "message": "This gateway key belongs to another app."}}</set-body>
                …
            </choose>
            <choose>
                …
                        <set-body>{"error": {"code": "model_not_allowed", "message": "This app may not call this model deployment."}}</set-body>
                …
            </choose>
            <set-variable name="aiplz-stage" value="token-limit" />
            <llm-token-limit counter-key="${app}" tokens-per-minute="${tokens_per_minute}" token-quota="${tokens_per_month}" token-quota-period="Monthly" estimate-prompt-tokens="false" retry-after-variable-name="aiplz-retry-after"%{ if usage_event != "" } tokens-consumed-variable-name="aiplz-tokens-consumed"%{ endif } />
        </when>
    </choose>
</fragment>"""
REGISTRY_XML = """\
%{ for app in apps ~}
<include-fragment fragment-id="app-${app}" />
%{ endfor ~}"""
API_POLICY_XML = """\
    <inbound>
        <base />
        <set-variable name="aiplz-entrance" value="${entrance}" />
        <!-- The subscription and product of the gateway key APIM accepted (ADR-053), by their IDs' last segment: the
             app fragment checks the subscription is the caller's own, the usage event records both. Never the key. -->
        <set-variable name="aiplz-subscription" value="@{
        …
%{ if entrance == "private" ~}
        <!-- 0. Private sources only (ADR-050): the gateway also has a public entrance for Foundry, so this API proves
        …
%{ endif ~}
        <include-fragment fragment-id="aiplz-validate-token" />
        ${indent(8, registry)}
        …
        <choose>
            <when condition="@(!context.Variables.ContainsKey("caller-app") || context.Variables.GetValueOrDefault<string>("caller-kind", "") != "${caller_kind}")">
        …
        <include-fragment fragment-id="aiplz-pii-anonymize" />
        <include-fragment fragment-id="aiplz-content-safety" />
        <!-- The gateway key stays at the gateway: APIM passes it to the backend by default (ADR-053). -->
        <set-header name="${key_header}" exists-action="delete" />
        <set-query-parameter name="${key_header}" exists-action="delete" />
    …"""


def p08():
    dv, pr = RES["dev"], RES["prod"]
    gw_zone = DNS["dev"][0][0]  # privatelink.azure-api.net (the same zone name in both environments)
    kv_zone = next(z[0] for z in DNS["dev"] if "vaultcore" in z[0])  # privatelink.vaultcore.azure.net, the hub's
    pol = {p_[0]: p_ for p_ in POLICY}
    W, H = 1780, 1180
    d = D(W, H)
    lanes = [  # id, x, w, icon, title, val, kind
        ("ln-app", 40, 270, "user", "App team", PERS["App team (agent developer)"][1], "plain"),
        ("ln-repo", 318, 250, "repo", "Azure Repos", REPO["gwcfg"]["name"], "plain"),
        ("ln-sec", 576, 230, "lock", "Security & compliance", PERS["Security & compliance"][1], "plain"),
        ("ln-pipe", 814, 270, "pipeline", "Pipelines", "aiplz-gateway-config-ci / -cd", "plain"),
        ("ln-az", 1092, 410, "sub", "Azure · sub-platform", "VNets · DNS · APIM · Key Vault", "sub"),
        ("ln-test", 1510, 260, "test", "Test job", dv["test_job"], "plain"),
    ]
    L = {}
    for lid, x, w, icon, title, val, kind in lanes:
        d.container(lid, x, 20, w, H - 35, kind, title, icon=icon, val=val, cls="keep",
                    props=[("Lane", title), ("Who / what", val)])
        L[lid] = (x, w)
        vline(d, x + w / 2, 62, H - 23)
    cx = {k: x + w / 2 for k, (x, w) in L.items()}

    def act(id_, lane, y, icon, title, lines, props):
        x, w = L[lane]
        return card(d, id_, x + 10, y, w - 20, icon, title, lines=lines, props=props, kind="Step")

    def below(y, *heights):
        """Top of the next row: 16 px under the tallest card of this one (the row's divider sits in the middle)."""
        return y + max(heights) + 16

    rows = []  # (n, y)
    # 1 first apply: the landing zone, its Key Vault and the agents' identities
    y = 75
    h1 = act("b1a", "ln-app", y, "pipeline", "First apply (landing zone)", ["agent-staff-assistant-cd, dev", f"template module at {RELEASE}"],
             [("Pipeline", f"agent-staff-assistant-cd (project {ADO['agent_project']}; later also agent-staff-assistant-up)"),
              ("Applies", "infra/ with dev values: the landing zone once, then each agent of infra/agents.tf"),
              ("Identity", "id-agent-sta-apply-dev")])
    h2 = act("b1b", "ln-az", y, "vnet", "Landing zone, Key Vault + identities",
             [f"{NET['dev']['app']['vnet']} · {NET['dev']['app']['cidr']}", "id-aiplz-gwcfg-apply-dev: Network Contributor on it",
              f"Key Vault {dv['key_vault']}, private endpoint in snet-pe",
              f"{dv['app_identity']} (the staff assistant)", f"{dv['probe_identity']} (never onboarded)"],
             [("VNet", f"{NET['dev']['app']['vnet']}: the landing zone's, once for all its agents"),
              ("Key Vault", f"{dv['key_vault']}: Standard, RBAC only, public network access off, purge protection, firewall Deny; "
                            f"its private endpoint {dv['key_vault_pe']} in the landing zone's snet-pe. No secret yet: each agent's "
                            "onboarding writes its gateway key there (ADR-053)"),
              ("Per agent", f"one user-assigned identity per container agent ({dv['app_identity']}); a Foundry agent's project "
                            "has its own system-assigned identity (ADR-052)"),
              ("Probe identity", f"{dv['probe_identity']} (T4)"),
              ("Role assignment", "Network Contributor → id-aiplz-gwcfg-apply-dev on the VNet (template input gateway_config_principal_id)"),
              ("Allowed by", "id-agent-sta-apply-dev's RBAC Administrator, conditioned to AcrPull and Network Contributor, plus the Foundry standard setup's store roles (ADR-026, ADR-030, ADR-050)"),
              ("Outputs for the files", "landing_zone_attachment (the landing-zone file's values) and onboarding (one agent file's values per agent)")])
    d.flow("f1", [(300, y + 27), (1102, y + 27)], "mgmt", speed=90, label="first apply (dev)", lx=692, ly=y + 22)
    rows.append((1, y))
    # 2 onboarding file + PR
    y = below(y, h1, h2)
    h1 = act("b2a", "ln-app", y, "yaml", "Write the two files", ["landing-zones/sta.yaml (once)", "staff-assistant.yaml (per agent)",
                                                                  "values: terraform output -json", "classification → PII mode"],
             [("Landing-zone file", "onboarding/dev/landing-zones/sta.yaml (file name = the workload code): the VNet ID, owner_group "
                                    "and data_boundary phi | non-phi, once per landing zone"),
              ("Agent file", "onboarding/dev/staff-assistant.yaml (file name = the agent): landing_zone: sta and no network block; "
                             "callers, models, limits, data protection; optional key_generation (ADR-053)"),
              ("Values", "agent-staff-assistant/infra: terraform output -json landing_zone_attachment and terraform output -json onboarding"),
              ("Start from", "onboarding/examples/landing-zones/sta.yaml and onboarding/examples/staff-assistant.yaml (all-zero placeholders, "
                             "which CI refuses in dev/ and prod/)"),
              ("data_protection", "required: data_classification public | general | confidential | highly_confidential, which "
                                  "decides pii_mode (block · block · anonymize · off by default; another mode only if the class "
                                  "allows it) and must be on the landing zone's side of the PHI boundary · detector language (default) | "
                                  "deid where the platform runs it · extra_categories Age, Date (+ Hospital, Organization, Profession with "
                                  "deid) · log_content true | false (ADR-048, ADR-052)"),
              ("Format", "onboarding/landing-zone.schema.json and onboarding/schema.json (below the diagram)")])
    h2 = act("b2b", "ln-repo", y, "branch", "Pull request to main", ["branch policy: CI must pass", "required reviewer: Security"],
             [("Repository", REPO["gwcfg"]["name"]), ("Reviewers", REPO["gwcfg"]["reviewers"]), ("Security path", "/onboarding/*")])
    d.flow("f2", [(300, y + 27), (328, y + 27)], "mgmt", speed=60)
    rows.append((2, y))
    # 3 CI
    y = below(y, h1, h2)
    h1 = act("b3", "ln-pipe", y, "pipeline", "aiplz-gateway-config-ci", ["check_onboarding.py · validate", "gate → plan dev → gate → plan prod",
                                                                         "plans shown on the pull request"],
             [("Pipeline", "aiplz-gateway-config-ci"), ("Does", PIPE["aiplz-gateway-config-ci"][3]),
              ("Check", "scripts/check_onboarding.py onboarding: landing-zone files, agent files and the rules between them "
                        "(below the diagram)"),
              ("Identity", "id-aiplz-gwcfg-plan-<env> (read-only)"), ("Gate", "a down environment's plan is skipped with a warning (ADR-029)")])
    d.flow("f3", [(cx["ln-repo"], y + 27), (824, y + 27)], "mgmt", speed=80, label="build validation", lx=700, ly=y + 22)
    rows.append((3, y))
    # 4 Security review
    y = below(y, h1)
    h1 = act("b4", "ln-sec", y, "lock", "Required review", ["reviews the network attach,", "limits and classification", "approves the pull request"],
             [("Reviewer", PERS["Security & compliance"][1]), ("Rights", PERS["Security & compliance"][4]),
              ("Checks", "the landing zone's address range and data boundary, each agent's limits and data classification"),
              ("Rule", "Security's approval must come from Security, not from the author")])
    d.flow("f4", [(cx["ln-repo"], y + 20), (586, y + 20)], "id", speed=60)
    d.flow("f4b", [(586, y + 46), (cx["ln-repo"], y + 46)], "id", speed=60, label="approval", lx=530, ly=y + 41)
    rows.append((4, y))
    # 5 merge -> CD dev: landing-zone state (peering, DNS links) -> agent state (fragment, key) -> apis (include, product link)
    y = below(y, h1)
    h1 = act("b5a", "ln-repo", y, "branch", "Gateway operator merges", ["merge to main", "starts aiplz-gateway-config-cd"],
             [("Who", PERS["Gateway operator"][1]), ("Rule", "Security approval + green CI first")])
    h2 = act("b5b", "ln-pipe", y, "pipeline", "aiplz-gateway-config-cd · dev", ["landing zones → agents → apis", "→ removed agents → removed zones",
                                                                               "as id-aiplz-gwcfg-apply-dev"],
             [("Pipeline", "aiplz-gateway-config-cd"), ("Environment", "aiplz-gateway-config-dev (no approval)"), ("Rights", PIDS[3][2]),
              ("Order", "landing-zone states → agent states → apis → removed agents → removed landing zones (ADR-037, ADR-052)"),
              ("Each state", "planned and saved by the plan identity, applied only if it changed (ADR-033)"),
              ("While dev is down", "the gate skips it with a warning; the next lab-up dev applies the latest main (ADR-029)")])
    hc = act("b5c", "ln-az", y, "vnet", "Peering, both sides", [f"{NET['dev']['hub']['vnet']} ↔ {NET['dev']['app']['vnet']}",
                                                                 "peer-hub-to-agent-sta · peer-agent-sta-to-hub"],
             [("Hub side", NET["dev"]["hub"]["vnet"]), ("Landing zone side", NET["dev"]["app"]["vnet"]),
              ("State", "dev/landing-zones/sta.tfstate (stacks/landing-zone)"),
              ("Once per", "landing zone: a second agent in it adds no peering"), ("Decision", "ADR-015, ADR-052")])
    yd = y + hc + 6
    hd = act("b5d", "ln-az", yd, "dnszone", "DNS zone links", [f"{gw_zone} · link-agent-sta",
                                                              f"{kv_zone} · link + vault's A record",
                                                              f"→ {NET['dev']['app']['vnet']}"],
             [("Zones", f"{gw_zone} and {kv_zone}, both in the hub; the landing zone's VNet is linked to each as link-agent-sta"),
              ("Records", f"{DNS['dev'][0][2]}; A {dv['key_vault']} → the Key Vault's private endpoint, written by this state "
                          "(the endpoint has no DNS zone group)"),
              ("State", "dev/landing-zones/sta.tfstate"), ("Decision", "ADR-014, ADR-052, ADR-053")])
    ye = yd + hd + 6
    he = act("b5e", "ln-az", ye, "apim", "APIM: fragment app-staff-assistant", ["oid allow-list · models · 5,000 tokens/min",
                                                                              "key binding: only aiplz-staff-assistant's key",
                                                                              "data-classification · pii-mode · log-content",
                                                                              "included in the API policy by apis (ADR-038)"],
             [("Policy", pol["2"][2]), ("Limit", pol["3"][2]),
              ("Key binding", "right after the caller match: the gateway key's subscription must be aiplz-staff-assistant, "
                              "else 403 subscription_mismatch (ADR-053)"),
              ("Data protection", "data-classification and the pii-mode it decides, pii-extra-categories and log-content from "
                                  "data_protection, read by the PII step (ADR-048)"),
              ("In", dv["apim"]),
              ("State", "the fragment: dev/onboarding/staff-assistant.tfstate, one per agent; the include: dev/apis.tfstate (ADR-037, ADR-038)")])
    d.flow("f5a", [(558, y + 27), (824, y + 27)], "mgmt", speed=80, label="merge", lx=691, ly=y + 22)
    d.flow("f5c", [(1074, y + 20), (1102, y + 20)], "mgmt", speed=60)
    d.flow("f5d", [(1074, y + 38), (1096, y + 38), (1096, yd + hd / 2), (1102, yd + hd / 2)], "mgmt", speed=60)
    d.flow("f5e", [(1074, y + 56), (1088, y + 56), (1088, ye + he / 2), (1102, ye + he / 2)], "mgmt", speed=60)
    rows.append((5, y))
    # 6 the agent's gateway key: product + subscription, delivery, rotation (ADR-053)
    y = below(y, h1, h2, ye + he - y)
    yk = y
    h1 = act("kga", "ln-app", y, "clock", "Rotate now (optional)", ["raise key_generation: 1 → 2", "in the agent's file, by pull request",
                                                                    "otherwise every 60 days on its own"],
             [("Field", "key_generation in onboarding/<env>/<app>.yaml: optional integer, default 1"),
              ("Rotate now", "raise it (1 → 2) on a branch, open a pull request, merge: the gateway-config CD applies that agent's "
                             "state, which regenerates the key and delivers the new one"),
              ("On its own", "every 60 days (time_rotating), at the next gateway-config apply of that agent's state"),
              ("Then", "the agent's next call gets one 401 subscription_key_invalid; it reads the secret again and retries: "
                       "no restart, no new revision"),
              ("How to", "page 12 · Rotate a gateway key")])
    h2 = act("kgb", "ln-pipe", y, "pipeline", "Agent state: its gateway key", ["product + subscription aiplz-<app>",
                                                                               "regenerates the key when it is due",
                                                                               "key read ephemerally: never in state"],
             [("State", "dev/onboarding/staff-assistant.tfstate (stacks/onboarding; modules/app-onboarding/gateway-key.tf)"),
              ("Creates", "product aiplz-staff-assistant (subscription required, no approval, published) and subscription "
                          "aiplz-staff-assistant scoped to it (state active, tracing off)"),
              ("Rotation", "time_rotating (60 days) or a higher key_generation replaces terraform_data.key_roll, which runs "
                           "regeneratePrimaryKey"),
              ("Reads the key", "an ephemeral listSecrets; it writes the key only to write-only arguments, so it is never in "
                                "state, plan, outputs or pipeline logs"),
              ("Rights", "id-aiplz-gwcfg-apply-dev: API Management Service Contributor on the APIM; on the workload's resource "
                         "group aiplz Gateway Key Writer and RBAC Administrator conditioned to Key Vault Secrets User (bootstrap)"),
              ("Decision", "ADR-053")])
    hc = act("kgc", "ln-az", y, "apim", "APIM: product + subscription", ["aiplz-staff-assistant: its primary key = the gateway key",
                                                                         "apis links the product to azure-openai (/openai) only",
                                                                         "built-in all-access subscription suspended"],
             [("Product", "aiplz-staff-assistant: subscription required, no approval, published"),
              ("Subscription", "aiplz-staff-assistant, scoped to the product; its primary key is the agent's gateway key, sent as "
                               "the api-key header (or query parameter)"),
              ("Linked to", "azure-openai (/openai) only, by the apis state: a key opens one entrance; a foundry-project's "
                            "product is linked to azure-openai-foundry (/foundry/openai)"),
              ("Checked", "by APIM before any policy: no key → 401 subscription_key_missing; a wrong, rotated or other "
                          "entrance's key → 401 subscription_key_invalid"),
              ("All-access subscription", "APIM's built-in one is suspended by the apis state (its ID master: confirm on your "
                                          "first build)"),
              ("In", dv["apim"])])
    yd = y + hc + 6
    hd = act("kgd", "ln-az", yd, "keyvault", "Key Vault secret (kind app)",
             [f"aiplz-gateway-key-staff-assistant in {dv['key_vault']}", "written over the ARM management plane, write-only",
              "expires 90 days after its rotation (exp)", "Secrets User for its callers, on this secret only"],
             [("Secret", "aiplz-gateway-key-staff-assistant"),
              ("Key Vault", f"{dv['key_vault']} in {NET['dev']['app']['rg']} (the landing zone's, created by the template)"),
              ("Written", "by the agent's state: a PUT of Microsoft.KeyVault/vaults/secrets on the ARM management plane, which "
                          "the vault's firewall does not apply to; the value in a write-only body (confirm on your first build "
                          "that the PUT works from a Microsoft-hosted agent)"),
              ("Expiry", "exp = rotation time + 90 days; each rotation writes a new version"),
              ("Readers", f"Key Vault Secrets User for each caller of the file (here {dv['app_identity']}), on this secret only"),
              ("Read by", "the agent at run time (GATEWAY_KEY_SECRET_URI, its own identity, through the private endpoint), and "
                          "the smoke job the same way"),
              ("Offboarding", "the secret stays and expires: the management plane cannot delete it; re-onboarding overwrites it")])
    ye = yd + hd + 6
    he = act("kge", "ln-az", ye, "foundry", "Foundry project: connection aiplz-gateway", ["kind foundry-project, instead of a secret",
                                                                                      "project's token + the key as api-key header",
                                                                                      "rewritten whenever the key changes"],
             [("Connection", "aiplz-gateway on the Foundry project (category ApiManagement), target /foundry/openai"),
              ("Auth", "ProjectManagedIdentity for api://app-aigw-<env>, plus a custom header api-key holding the key (write-only)"),
              ("Created by", "the project's onboarding state, not the landing-zone template: the key exists only there"),
              ("Rewritten", "whenever the key or the rest of the connection changes"),
              ("Confirm", "on your first build: the custom header reaches the gateway from the managed agent inference plane"),
              ("Decision", "ADR-050, ADR-053")])
    d.flow("fk0", [(300, y + 27), (824, y + 27)], "mgmt", speed=80, label="PR: key_generation raised", lx=691, ly=y + 22,
           props=[("Path", "pull request → CI → Security → merge → gateway-config CD (that agent's state only)")])
    d.flow("fk1", [(1074, y + 20), (1102, y + 20)], "mgmt", speed=60, props=[("Hop", "the agent's state → APIM: product, subscription, key regeneration")])
    d.flow("fk2", [(1074, y + 38), (1096, y + 38), (1096, yd + hd / 2), (1102, yd + hd / 2)], "mgmt", speed=60,
           props=[("Hop", "the agent's state → ARM management plane → the secret (kind app)")])
    d.flow("fk3", [(1074, y + 56), (1088, y + 56), (1088, ye + he / 2), (1102, ye + he / 2)], "mgmt", speed=60,
           props=[("Hop", "the project's state → its gateway connection (kind foundry-project)")])
    kgd_mid = yd + hd / 2
    rows.append((6, y))
    # 7 test job
    y = below(y, h1, h2, ye + he - y)
    h1 = act("b6", "ln-test", y, "test", "Smoke test job runs", ["reads the key from Key Vault", "T1 token + key → 200",
                                                                  "T14 token, no key → 401", "T4 probe identity → 403",
                                                                  "T5 over the limit → 429"],
             [("Job", dv["test_job"]), ("Runs inside", NET["dev"]["app"]["vnet"]),
              ("Tests", "T1, T3, T4, T5, T6, T8, T11, T14 (page 13)"),
              ("Gateway key", "read once from the landing zone's Key Vault with the agent's identity; never in the job's report"),
              ("Started by", "the smoke stage of agent-staff-assistant-cd and -up (aiplz-gateway-config-cd has none), or by you"),
              ("Identities", f"{dv['app_identity']}; {dv['probe_identity']} for T4")])
    d.flow("f6a", [(cx["ln-pipe"], y + 18), (1520, y + 18)], "mgmt", speed=80, label="the agent's CD / -up start it through ARM",
           lx=1300, ly=y + 13)
    d.flow("f6c", [(1520, y + 33), (1506, y + 33), (1506, kgd_mid), (1492, kgd_mid)], "data", speed=60,
           props=[("Read", "the secret, with the agent's identity, through the Key Vault's private endpoint (data plane)"),
                  ("Also", "the agent itself reads it the same way at run time and keeps it in memory")])
    d.flow("f6b", [(1520, y + 48), (cx["ln-az"], y + 48)], "data", speed=80, label="calls with token + key, privately", lx=1400, ly=y + 43)
    rows.append((7, y))
    # 8 approval -> prod
    y = below(y, h1)
    h1 = act("b7a", "ln-sec", y, "approval", "Approve prod", ["aiplz-gateway-config-prod", "Gateway operators + Security"],
             [("Environment", "aiplz-gateway-config-prod"), ("Approvers", ENVS["aiplz-gateway-config-prod"]),
              ("Asked", "only when a prod plan has changes (ADR-033)")])
    h2 = act("b7b", "ln-pipe", y, "pipeline", "cd · prod (after approval)", ["prod files: landing-zones/sta.yaml", "and staff-assistant.yaml",
                                                                             "identity: id-aiplz-gwcfg-apply-prod"],
             [("Environment", "aiplz-gateway-config-prod"),
              ("Files", "onboarding/prod/landing-zones/sta.yaml and onboarding/prod/staff-assistant.yaml"),
              ("Needs", "the prod landing zone VNet, its Key Vault and the agent identities to exist (agent prod applied)"),
              ("While prod is down", "the gate skips it before any approval; the next lab-up prod applies the latest main (ADR-029)")])
    h3 = act("b7c", "ln-az", y, "apim", "Prod attach", [f"peering to {NET['prod']['hub']['vnet']}", f"links in {DNS['prod'][0][0]} and the vault zone",
                                                        "fragment app-staff-assistant in the prod APIM",
                                                        f"a prod key of its own, in {pr['key_vault']}"],
             [("Peering", f"{NET['prod']['hub']['vnet']} ↔ {NET['prod']['app']['vnet']}"), ("DNS", f"{DNS['prod'][0][0]}, {kv_zone}"),
              ("APIM", pr["apim"]),
              ("Gateway key", f"product and subscription aiplz-staff-assistant in {pr['apim']}; secret "
                              f"aiplz-gateway-key-staff-assistant in {pr['key_vault']}"),
              ("State", "prod/landing-zones/sta.tfstate (peering, links) · prod/onboarding/staff-assistant.tfstate (fragment, key)")])
    d.flow("f7a", [(824, y + 20), (796, y + 20)], "id", speed=50)
    d.flow("f7b", [(1074, y + 27), (1102, y + 27)], "mgmt", speed=60)
    rows.append((8, y))
    # 9 offboarding
    y = below(y, h1, h2, h3)
    h1 = act("b8a", "ln-app", y, "yaml", "Offboard: delete the file", ["PR deletes the agent's file:", "onboarding/dev/staff-assistant.yaml",
                                                                        "Security reviews as before"],
             [("Then", "the same for onboarding/prod/…"),
              ("Last agent gone", "the landing-zone file may go too, in the same or a later pull request; CI refuses it while any "
                                  "agent file still names it")])
    h2 = act("b8b", "ln-pipe", y, "pipeline", "cd removes the agent", ["apis first: include and link go", "then its state is destroyed",
                                                                       "landing zone last, if its file went"],
             [("Stages", "removed agents (<env>), then removed landing zones (<env>): a destroy plan per state whose file is gone"),
              ("Removes", "apis: the include and the product's link; the agent's state: its fragment, product and subscription"),
              ("Container", REPO["gwcfg"]["state"]),
              ("Preview", "aiplz-platform/scripts/list_orphan_states.py lists the states CD would destroy")])
    h3 = act("b8c", "ln-az", y, "lock", "Attachment removed", ["fragment, product, subscription gone: 401 / 403",
                                                               "the Key Vault secret stays and expires",
                                                               "landing-zone file gone too: DNS links, peerings",
                                                               "then the workload may destroy its landing zone"],
             [("Gateway key", "its subscription is gone, so APIM refuses the old key at once (401 subscription_key_invalid); "
                              "the secret cannot be deleted over the management plane, so it stays and expires (exp)"),
              ("Result", "no private path: the gateway name resolves to its public address only, which nsg-agent-sta-aca blocks "
                         "and /openai would refuse (403 private_access_only)"),
              ("Other agents", "an agent's removal touches only its own fragment and key; the landing zone and its other agents stay attached")])
    d.flow("f8a", [(300, y + 27), (824, y + 27)], "mgmt", speed=80, label="PR reviewed and merged", lx=691, ly=y + 22)
    d.flow("f8b", [(1074, y + 27), (1102, y + 27)], "mgmt", speed=60)
    rows.append((9, y))
    bottom = y + max(h1, h2, h3)
    if bottom > H - 27:
        raise ValueError(f"p08: the last row ends at {bottom}, below the lanes")

    for n, yy in rows:
        d.pin(22, yy + 16, n)
        if n > 1:
            hline(d, 14, 1770, yy - 8)

    steps = [
        {"title": "The landing zone exists first", "text": "The workload's first dev apply creates its landing zone once: "
         f"vnet-agent-sta-dev-eus2, the probe identity and the Key Vault {dv['key_vault']}, private, with its private endpoint "
         "in snet-pe and no secret yet. It also creates one identity per container agent: id-agent-sta-asst-dev-eus2 for the "
         "staff assistant. The template gives the gateway-config apply identity Network Contributor on that VNet, so the gateway "
         "side can peer to it; the workload's apply identity may grant that role (RBAC Administrator with a condition that allows only "
         "AcrPull, Network Contributor and the Foundry standard setup's store roles, ADR-026). Its outputs hold the values of the "
         "files below.",
         "focus": ["b1a", "b1b"], "flows": ["f1"]},
        {"title": "Two kinds of file", "text": "The landing-zone file onboarding/dev/landing-zones/sta.yaml attaches the VNet once "
         "for every agent of the workload: the VNet ID, the owner group and the data boundary (phi or non-phi). Each agent has its own "
         "file, onboarding/dev/staff-assistant.yaml, which names landing_zone: sta and has no network block: its callers, models, "
         "token limits and data protection. The team fills both from terraform output -json landing_zone_attachment and "
         "terraform output -json onboarding in agent-staff-assistant/infra, and opens a pull request to main.",
         "focus": ["b2a", "b2b"], "flows": ["f2"]},
        {"title": "data_protection: the data classification decides", "text": "The agent's file says how sensitive its data is "
         "(ADR-048): data_classification public, general, confidential or highly_confidential, Microsoft Purview's label names. "
         "The class picks what the gateway does with personal data: public and general block it (403 pii_blocked), confidential "
         "anonymizes it (masked before the model, restored in the answer; streaming refused), highly_confidential leaves it off, "
         "because a clinical assistant needs the real values. pii_mode may name another mode the class allows; detect (count and "
         "log masked, forward the original) only in dev, in prod only for highly_confidential. The staff assistant is "
         "confidential, so anonymize. detector picks who finds the data: Language, or the de-identification service where the "
         "platform runs it. extra_categories opts in to Age and Date; log_content false keeps sizes and counts only. "
         "After the merge they are variables in the agent's fragment, which the PII step reads.",
         "focus": ["b2a", "b5e"]},
        {"title": "The workload's boundaries", "text": "An agent joins a landing zone only with the landing zone's owner_group and from "
         "its side of the PHI boundary: highly_confidential agents only in a phi landing zone, every other classification only in a "
         "non-phi one. CI refuses the mix with the reason in words, and Terraform refuses it again at plan time. A different owner or "
         "data side is a different workload with its own landing zone (ADR-052).",
         "focus": ["b2a", "b3", "b4"]},
        {"title": "The pull request: CI and Security", "text": "aiplz-gateway-config-ci runs scripts/check_onboarding.py (both "
         "schemas, names, limits, models, the landing zone each agent names, one object ID per environment, one landing-zone file "
         "per VNet), validates the Terraform and plans dev and prod with the read-only plan identity; the plans show on the pull "
         "request. Security is a required reviewer on onboarding/. It checks the landing zone's address range and data boundary, "
         "each agent's limits and data classification (a highly_confidential agent sends patient data to the model unmasked by "
         "default) and approves; it cannot change the repo.",
         "focus": ["b2b", "b3", "b4"], "flows": ["f3", "f4", "f4b"]},
        {"title": "Merge: dev is attached", "text": "The gateway operator merges. aiplz-gateway-config-cd applies dev in a fixed order: "
         f"each landing-zone state (peering on both sides; the DNS links to {gw_zone} and {kv_zone} and the vault's A record; once "
         "per landing zone), each agent's state (its fragment app-staff-assistant with the allow-list, the key binding and the "
         "token limits, and its gateway key), then apis, whose API policy includes every agent's fragment and which links each "
         "agent's product to its API, then it destroys the agent states and then the landing-zone states whose file is gone. So a "
         "landing zone is attached before its agents are admitted, and a fragment and a product exist before apis uses them "
         "(ADR-037, ADR-038, ADR-052).",
         "focus": ["b5a", "b5b", "b5c", "b5d", "b5e"], "flows": ["f5a", "f5c", "f5d", "f5e"]},
        {"title": "The agent's gateway key", "text": "The agent's state also gives it a gateway key: product and subscription "
         "aiplz-staff-assistant in APIM, whose primary key is the key; apis links the product to /openai only. Think of a staff "
         "badge and a door code: the token says who calls, the key which door is the agent's, and the gateway opens only when both "
         "are valid and belong to the same agent (the key binding, ADR-053). The state writes the key as the secret "
         f"aiplz-gateway-key-staff-assistant in {dv['key_vault']} over the ARM management plane, as a write-only value: never in "
         "state, plan or logs. Only the agent's identity may read it. APIM regenerates the key every 60 days, or at once when the "
         "file raises key_generation; the agent reads it again after one 401 subscription_key_invalid.",
         "focus": ["kga", "kgb", "kgc", "kgd"], "flows": ["fk0", "fk1", "fk2"], "link": "#gateway-key",
         "linkText": "The agent's gateway key ↓"},
        {"title": "Prove it in dev", "text": "The staff assistant's in-VNet test job caj-agent-sta-asst-test-dev reads the agent's "
         "key from the Key Vault with the agent's identity, then proves it: T1 (token and key) must return 200, T14 (token, no "
         "key) 401 subscription_key_missing, T3 (key, no token) 401 unauthorized, T4 (the probe identity, never onboarded, with "
         "the agent's key) 403, T5 (above the per-minute limit) 429. Its smoke stage runs in agent-staff-assistant-cd and "
         "agent-staff-assistant-up (project agent-sta), one smoke job per container agent; aiplz-gateway-config-cd has none.",
         "focus": ["b6", "b5b", "kgd"], "flows": ["f6a", "f6c", "f6b"]},
        {"title": "Approval, then prod", "text": "The run waits on aiplz-gateway-config-prod when a prod plan has changes. After "
         "Gateway operators and Security approve, the same steps apply in prod from onboarding/prod/landing-zones/sta.yaml and "
         "onboarding/prod/staff-assistant.yaml. Prod gets a key of its own: product and subscription in the prod APIM, secret in "
         f"{pr['key_vault']}.",
         "focus": ["b7a", "b7b", "b7c"], "flows": ["f7a", "f7b"]},
        {"title": "A second agent in the same landing zone", "text": "Another agent of the workload needs one more agent file that names "
         "landing_zone: sta: its own state, fragment, callers, limits and gateway key (its own product, subscription and secret in "
         "the same Key Vault). The landing-zone state does not change, so there is no second peering and no second DNS link; a "
         "gateway-config test proves that two agents on one landing zone make one peering. A second landing-zone file for the same "
         "VNet is refused.",
         "focus": ["b2a", "b5c", "b5d", "b5e", "kgc", "kgd"], "flows": ["f5e"]},
        {"title": "Offboarding", "text": "Deleting an agent's file is the whole request. The pipeline re-applies apis first, so the include "
         "and the product's link go, then destroys only that agent's state: its fragment, product and subscription, so its key "
         "stops working at once. Its Key Vault secret stays and expires: the management plane cannot delete a secret, and the key "
         "opens nothing once its subscription is gone. The landing zone and its other agents are untouched. When the last agent has "
         "gone, deleting the landing-zone file removes the DNS links and both peerings, last; CI refuses that file's removal while "
         "an agent file still names it.",
         "focus": ["b8a", "b8b", "b8c"], "flows": ["f8a", "f8b"]},
        {"title": "A Foundry project: kind foundry-project", "text": "A Foundry agent's project is onboarded by its own file with kind: "
         "foundry-project and no network block: its prompt agents call from Microsoft's managed agent inference plane, so nothing is "
         "peered. The file names landing_zone: sta, whose Foundry resource holds the project, and exactly one caller, the project "
         "proj-agent-sta-fdry-dev with its identity's object ID; models, limits and data protection work as usual, and the owner "
         "and PHI-boundary rules apply. Instead of a secret, its state writes the project's gateway connection aiplz-gateway: the "
         "project's token plus the key as an api-key header, rewritten when the key changes. CI accepts the file only where the "
         "environment has the Foundry entrance; its fragment and its key open /foundry/openai only (ADR-050, ADR-053).",
         "focus": ["b2a", "b2b", "b3", "b5e", "kge"], "flows": ["fk3"], "link": "#foundry-project",
         "linkText": "The Foundry project's file ↓"},
    ]
    notes = (f"<p>The platform-engineer view of attaching an agent workload. Nothing here needs a ticket or portal clicks: one "
             f"landing-zone file per workload and one file per agent in each environment, a reviewed pull request, and a pipeline that "
             f"owns the change ({adr(15)}, {adr(8)}, {adr(37)}, {adr(52)}). The same pipeline gives each agent its own "
             f"{term('gateway key')}: every call carries the agent's token and its key ({adr(53)}).</p>"
             + talk("This is the “paved road”: workload teams self-serve through a pull request, and every attachment is code "
                    "with an owner, a reviewer and an audit trail; removal is just as easy (offboarding).",
                    f"One state per agent keeps a change to one agent, and one state per landing zone keeps the network attach in one "
                    f"place ({adr(2)}, {adr(37)}, {adr(52)}). In the hospital the allow-list becomes app roles through access packages "
                    f"({pg('11')}).",
                    "Controls follow the data: the agent declares its classification with Purview's label names, and the gateway's "
                    "personal data mode follows from it; a PHI agent never shares a landing zone with non-PHI ones. In the hospital the "
                    f"class would come from the Purview labels on the agent's data sources; here it is a declaration Security reviews "
                    f"({adr(48)}).",
                    "Two credentials, one caller: a leaked key alone opens nothing, because the token and the key binding still "
                    "apply. In the hospital, alert on 401 subscription_key_invalid and 403 subscription_mismatch per caller, and keep "
                    f"the rotation at 60 days or less ({adr(53)}).")
             + f"<p>Next: {pg('09')}</p>")
    return page("08-onboarding-an-app.html", "Onboarding an app",
                "How a workload team gets private access to the AI gateway: one file for its landing zone, one per agent, a reviewed pull "
                "request, a pipeline that peers the networks once, links DNS, adds each agent's policy fragment and gives each agent "
                "its own gateway key — and how to take it away again.",
                d, steps, boxes=("sub",), flows=("mgmt", "id", "data"), notes=notes, below=_p08_below(),
                learn=["The steps from “landing zone exists” to “agent attached in prod”, and who does each one",
                       "The landing-zone file and the agent file field by field, how the data classification decides the PII mode "
                       "and the PHI boundary, and the CI check that guards them",
                       "What the landing-zone and agent states hold, and why the order is landing zones → agents → apis → removed "
                       "agents → removed landing zones",
                       f"The agent's {term('gateway key')}: its {term('APIM product')} and {term('subscription key')}, the "
                       f"{term('key binding')}, its delivery to the landing zone's {term('Key Vault')} and its rotation ({adr(53)})",
                       f"How to prove an onboarding worked ({test_link('T1')}, {test_link('T14')}, {test_link('T4')}, "
                       f"{test_link('T5')}), how to offboard, and the mistakes that break onboarding most often"],
                sources="data.py: REPOS, PIPELINES, ADO_ENVS, PIPELINE_IDS, POLICY, PII, NET, DNS, RES, TESTS. Code: aiplz-gateway-config "
                        "(onboarding/, policies/, modules/app-onboarding/gateway-key.tf, stacks/apis, scripts/check_onboarding.py, "
                        "pipelines/stages/deploy.yml). Decisions ADR-002, 008, 014, 015, 025, 026, 033, 037, 038, 047, 048, 052, 053.")


def _classification_table():
    """The data classification decides the PII mode (data.py PII["classes"], ADR-048)."""
    rows = [[" or ".join(f"<code>{x.strip()}</code>" for x in cls.split(",")), meant, f"<code>{default}</code>",
             ", ".join(f"<code>{x.strip()}</code>" for x in also.split(","))] for cls, meant, default, also in PII["classes"]]
    return ('<h3 id="classification">The data classification decides the PII mode</h3>'
            "<p>Controls follow the data: the app declares how sensitive its data is, and the gateway derives what it does with "
            "personal data, as the Cloud Adoption Framework asks for AI data. AI Citadel's access contracts make masking an opt-in "
            "per use case; here protection is the default, and an app sends personal data unmasked only by declaring data that "
            f"needs it ({adr(48)}).</p>"
            + table(["<code>data_classification</code>", "Meant for", "Default <code>pii_mode</code>", "Also allowed"], rows)
            + f"<p><code>detect</code> forwards the original text and logs it masked: a dev diagnostic for any class, in prod for "
              f"<code>highly_confidential</code> only. A <code>highly_confidential</code> app on a {term('Global Standard')} "
              f"deployment gets a warning, not an error: production patient data belongs on {term('Data Zone Standard', 'Data Zone')} "
              f"or regional deployments, and the trial has no Data Zone chat quota ({pg('11', '11 · lab compromises', 'compromises')}).</p>")


# not in data.py yet: aiplz-gateway-config/onboarding/examples/staff-assistant-foundry.yaml (fields only).
FOUNDRY_YAML = """\
app: staff-assistant-foundry
kind: foundry-project
landing_zone: sta              # required: the landing zone whose Foundry resource holds the project
env: dev
owner_group: grp-agent-sta-devs
data_origin: synthetic         # made-up data only in the lab, whatever the classification below
callers:                       # exactly one: the Foundry project's system-assigned identity
  - name: proj-agent-sta-fdry-dev
    object_id: 00000000-0000-0000-0000-000000000000
models: [gpt-5-mini]           # the project connection lists these as <connection>/<deployment>
limits:
  tokens_per_minute: 5000
  tokens_per_month: 500000
content_safety:
  prompt_shields: true
data_protection:
  data_classification: confidential  # anonymize: the agents' prompts and tool calls are masked, answers restored"""


def _fig_gateway_key():
    """Two credentials, one caller (ADR-053): what the gateway checks, in order, before a call reaches a model."""
    d = D(1636, 190)
    d.text(16, 22, "Every call, on both entrances: the agent's token and its gateway key, checked in this order", "t-cap")
    cards = [
        ("gk-agent", "containerapps", "The agent", ["Entra token: the staff badge", "gateway key: the door code",
                                                   "header api-key, next to the token"],
         [("Token", "its managed identity's token for api://app-aigw-<env>"),
          ("Key", "its own subscription key, read at run time from the landing zone's Key Vault (kind app) or sent by the "
                  "project's connection (kind foundry-project)")]),
        ("gk-key", "apim", "Key check (APIM)", ["before any policy runs", "none: 401 subscription_key_missing",
                                               "wrong: 401 subscription_key_invalid"],
         [("Who", "API Management itself: the API requires a subscription key of a product linked to it"),
          ("Wrong", "an unknown, rotated or other entrance's key"), ("Errors", "reshaped by aiplz-errors (ADR-040, ADR-053)")]),
        ("gk-token", "entra", "Token", ["audience api://app-aigw-<env>", "else 401 unauthorized", "/openai: private source first"],
         [("Policy", "validate-azure-ad-token (aiplz-validate-token)"),
          ("/openai", "the private-source check runs before it: 403 private_access_only")]),
        ("gk-reg", "group", "Caller registry", ["token oid in fragment app-<app>", "on its own entrance only",
                                                "else 403 caller_not_onboarded"],
         [("Where", "one fragment per onboarded agent, included in the API policy (ADR-038)")]),
        ("gk-bind", "lock", "Key binding", ["key's subscription = aiplz-<app>", "the same agent as the token",
                                            "else 403 subscription_mismatch"],
         [("Where", "the agent's fragment, right after its caller match (ADR-053)")]),
        ("gk-model", "model", "Then the model", ["models, limits, PII, safety", "key removed before the call",
                                                 "APIM's own identity, no key"],
         [("Backend", "APIM calls Foundry with its managed identity; the api-key header and query parameter are deleted first")]),
    ]
    w, gap, y = 250, 20, 40
    for i, (cid, icon, label, lines, props) in enumerate(cards):
        card(d, cid, 16 + i * (w + gap), y, w, icon, label, lines=lines, props=props, kind="Check")
        if i:
            d.flow(f"gk-f{i}", [(16 + i * (w + gap) - gap, y + 31), (16 + i * (w + gap), y + 31)], "data", speed=50)
    d.lines(16, 134, ["Badge and door code: the token says who calls, the key which door is the agent's. The gateway opens only when "
                      "both are valid and belong to the same agent.",
                      "A key alone opens nothing (T3: 401 unauthorized). A token alone opens nothing (T14: 401 "
                      "subscription_key_missing). A stranger with the agent's key gets 403 (T4)."], "t-small", gap=18)
    return figure(d, "Two credentials, one caller: APIM checks the key, the policy checks the token, the caller and the key "
                     "binding (ADR-053).")


def _gateway_key_section():
    dv = RES["dev"]
    made = table(["What", "Name (staff assistant, dev)", "Where", "Created by"], [
        [f"{term('APIM product')}", "<code>aiplz-staff-assistant</code>: subscription required, no approval, published",
         f"<code>{dv['apim']}</code>", "the agent's onboarding state"],
        [f"Subscription: its primary key is the {term('gateway key')}", "<code>aiplz-staff-assistant</code>, scoped to the product, "
         "state active, tracing off", "the same APIM", "the agent's onboarding state"],
        ["Link from the product to one API", "<code>azure-openai</code> (<code>/openai</code>); for kind <code>foundry-project</code> "
         "<code>azure-openai-foundry</code> (<code>/foundry/openai</code>)", "the same APIM", "the <code>apis</code> state"],
        ["Secret (kind <code>app</code>)", "<code>aiplz-gateway-key-staff-assistant</code>, expiry 90 days after its rotation",
         f"<code>{dv['key_vault']}</code>, the landing zone's {term('Key Vault')}", "the agent's onboarding state, over the ARM "
         "management plane"],
        ["Read right on that secret", "Key Vault Secrets User for each caller of the file", "that one secret",
         "the agent's onboarding state"],
        ["Gateway connection (kind <code>foundry-project</code>)", "<code>aiplz-gateway</code>, the key as its <code>api-key</code> header",
         "the Foundry project, in the landing zone's Foundry resource", "the project's onboarding state"],
    ])
    return ('<h2 id="gateway-key">The agent\'s gateway key</h2>'
            + f"<p><b>The core fact.</b> Every call to the gateway, on both entrances, needs two credentials of the same onboarded "
              f"agent: its Entra token (who calls) and its {term('gateway key')}, an APIM {term('subscription key')} of its own "
              f"{term('APIM product')}, sent as the <code>api-key</code> header. Microsoft's guidance is that a subscription key on "
              f"its own is not strong authentication, so the key never replaces the token: the {term('key binding')} checks that "
              f"both belong to the same agent ({adr(53)}).</p>"
            + "<p><b>Think of it as a staff badge and a door code.</b> The badge says who you are; the code says which door is "
              "yours. The guard opens only when both are valid and belong to the same person: a code someone else learned does "
              "not lend them your badge, and your badge does not open a door you have no code for.</p>"
            + _fig_gateway_key()
            + "<h3>What onboarding creates for each agent</h3>" + made
            + "<p>The <code>apis</code> state also suspends APIM's built-in all-access subscription, so no key opens every API "
              "(its ID <code>master</code>: confirm on your first build).</p>"
            + "<h3>Never in Terraform state</h3>"
            + "<p>The agent's state reads the key with an ephemeral <code>listSecrets</code> and writes it only to write-only "
              "arguments: the secret's value, or the connection's header. So the key is never in state, plan, outputs or pipeline "
              "logs. The secret is written with a PUT on the ARM management plane, which the vault's firewall does not apply to: "
              "the vault stays private and the Microsoft-hosted pipeline needs no network path to it (that this works on a vault "
              "with public access off: confirm on your first build). The gateway's App Insights diagnostics hide the "
              "<code>api-key</code> header and query parameter.</p>"
            + "<h3>Rotation</h3>"
            + f"<p>Every 60 days the next gateway-config apply of the agent's state regenerates the key in APIM and writes it again: "
              f"a new secret version, expiring 90 days later, or a rewritten Foundry connection. To rotate now, raise "
              f"<code>key_generation</code> in the agent's file (1 → 2) by pull request ({pg('12', '12 · Rotate a gateway key', 'rotate-key')}). The "
              f"agent's next call gets one 401 <code>subscription_key_invalid</code>; it reads the secret again and retries, with no "
              f"restart and no new revision.</p>"
            + "<h3>At run time</h3>"
            + f"<p>A container agent gets <code>GATEWAY_KEY_SECRET_URI</code>, the secret's versionless URI, never the key. It reads "
              f"the secret with its own identity through the vault's private endpoint, keeps it in memory and sends it on every call. "
              f"Until its onboarding file merges, its calls fail with its own code <code>gateway_key_unavailable_404</code> "
              f"({pg('07')}). The smoke job reads the key the same way ({test_link('T1')}, {test_link('T14')}).</p>")


def _p08_below():
    fields = [
        ("app", "= file name; 2–40 lowercase letters, digits, single hyphens",
         "fragment <code>app-&lt;app&gt;</code>, product and subscription <code>aiplz-&lt;app&gt;</code>, secret "
         "<code>aiplz-gateway-key-&lt;app&gt;</code>, the token-limit counter key, the metric dimension <code>app</code>"),
        ("kind", "optional: <code>app</code> (default) or <code>foundry-project</code>, only where the environment has the "
         "Foundry entrance (<code>foundry_agents_enabled</code>)",
         f"the entrance its callers are admitted on: <code>/openai</code> (an app, peered) or <code>/foundry/openai</code> (a "
         f"{term('Foundry project')}'s prompt agents, no network; {adr(50)})"),
        ("landing_zone", "required for every kind: a workload code whose file "
         "<code>onboarding/&lt;env&gt;/landing-zones/&lt;landing_zone&gt;.yaml</code> exists",
         f"the landing zone the agent runs in, or whose Foundry resource holds the project: its owner and PHI side must match "
         f"({adr(52)}); the network is that file's. Where the key goes: its {term('Key Vault')} (kind <code>app</code>) or the "
         f"project's gateway connection (kind <code>foundry-project</code>, {adr(53)})"),
        ("env", "= folder (<code>dev</code> or <code>prod</code>)", "the environment the agent is attached to"),
        ("owner_group", "an Entra group name (<code>grp-…</code>), equal to its landing zone's",
         "shown in the fragment and in showback"),
        ("data_origin", "<code>synthetic</code> only",
         f"the lab handles made-up data only, whatever the classification below says ({LAB['data']})"),
        ("callers[].name, .object_id", "1–10 identities; lowercase object IDs, each in one file per environment; for a Foundry "
         "project exactly one, the project <code>proj-agent-&lt;landing_zone&gt;-&lt;agent code&gt;-&lt;env&gt;</code>",
         f"the token {term('object ID (oid)', 'oid')} allow-list — the object (principal) ID, not the client ID; each caller "
         f"may read the agent's key (Key Vault Secrets User on that one secret)"),
        ("models", "deployments of the environment", "any other model → 403 <code>model_not_allowed</code>"),
        ("limits.tokens_per_minute", "positive integer", f"llm-token-limit: over it, 429 with Retry-After ({test_link('T5')})"),
        ("limits.tokens_per_month", "integer, at least the per-minute limit", "monthly quota: used up, 403 <code>token_quota</code>"),
        ("content_safety.prompt_shields", "<code>true</code> or <code>false</code>",
         f"Prompt Shields and harm categories on chat calls ({test_link('T6')})"),
        ("data_protection.data_classification", "required: <code>public</code>, <code>general</code>, <code>confidential</code>, "
         "<code>highly_confidential</code> (Microsoft Purview's default label names)",
         f"the default <code>pii_mode</code> and the modes the app may choose (<a class=\"xref\" href=\"#classification\">table below</a>); "
         f"<code>data-classification</code> in the fragment, the content traces and the PII metric"),
        ("data_protection.pii_mode", "optional: the classification's default, or another mode it allows",
         f"the gateway's PII step ({adr(48)}): <code>anonymize</code> mask and restore (streaming refused with 400 "
         f"<code>streaming_not_supported</code>), <code>block</code> refuse with 403 <code>pii_blocked</code>, <code>detect</code> "
         f"count and log masked only, <code>off</code> nothing ({pg('11', '11 · step by step', 'privacy')})"),
        ("data_protection.detector", "optional: <code>language</code> (default) or <code>deid</code>, only where the environment "
         "runs the de-identification service",
         f"who finds the personal data: Azure AI Language, or Health Data Services de-identification, which knows the 18 HIPAA "
         f"identifiers ({pg('11', '11 · the two detectors', 'pii-detectors')})"),
        ("data_protection.extra_categories", "optional: <code>Age</code>, <code>Date</code>; with <code>deid</code> also "
         "<code>Hospital</code>, <code>Organization</code>, <code>Profession</code> (each once); default none",
         "detected on top of the defaults; they carry clinical meaning, so masking them is the app's choice"),
        ("data_protection.log_content", "optional: <code>true</code> (default) or <code>false</code>",
         f"masked prompt and completion in the gateway's traces, or sizes and counts only ({pg('10', '10 · masked traces', 'traces')})"),
        ("key_generation", "optional positive integer, default 1",
         f"raise it to roll the agent's {term('gateway key')} now: APIM regenerates the key and the agent's state delivers the "
         f"new one; keys also roll every 60 days on their own ({adr(53)}, <a class=\"xref\" href=\"#gateway-key\">below</a>)"),
    ]
    ft = table(["Field", "Rule", "Becomes"], [[f"<code>{a}</code>", b, c] for a, b, c in fields])
    lz_fields = [
        ("landing_zone", "= file name; the workload code (the bootstrap's <code>agent_workloads</code> key)",
         "the names <code>peer-hub-to-agent-&lt;landing_zone&gt;</code>, <code>peer-agent-&lt;landing_zone&gt;-to-hub</code> and "
         "<code>link-agent-&lt;landing_zone&gt;</code>"),
        ("env", "= the folder above <code>landing-zones/</code>", "the environment the landing zone is attached to"),
        ("owner_group", "an Entra group name (<code>grp-…</code>)", "every agent file that names this landing zone has the same one"),
        ("data_boundary", "<code>phi</code> or <code>non-phi</code>",
         "<code>phi</code>: its agents are <code>highly_confidential</code>; <code>non-phi</code>: any other classification"),
        ("network.vnet_id", f"ARM ID of the landing zone's VNet in the lab subscription, inside the env block (dev "
                            f"{NET['dev']['block']}, prod {NET['prod']['block']}), not overlapping the hub; one landing-zone file "
                            f"per VNet", "peerings both ways and the DNS zone link, once"),
    ]
    lzt = table(["Field", "Rule", "Becomes"], [[f"<code>{a}</code>", b, c] for a, b, c in lz_fields])
    order = table(["Order", "Stage (per environment)", "Terraform root", "State key in tfstate-gateway-config", "Runs once per"], [
        ["1", "landing zones", "<code>stacks/landing-zone</code>", "<code>&lt;env&gt;/landing-zones/&lt;landing_zone&gt;.tfstate</code>",
         "file <code>onboarding/&lt;env&gt;/landing-zones/*.yaml</code>: its peerings, its DNS links (gateway and Key Vault zones) "
         "and the Key Vault's A record"],
        ["2", "onboarding", "<code>stacks/onboarding</code>", "<code>&lt;env&gt;/onboarding/&lt;app&gt;.tfstate</code>",
         "agent file <code>onboarding/&lt;env&gt;/*.yaml</code>: its fragment <code>app-&lt;app&gt;</code>, product and subscription "
         "<code>aiplz-&lt;app&gt;</code> (its gateway key) and the key's delivery (secret or Foundry connection)"],
        ["3", "apis", "<code>stacks/apis</code>", "<code>&lt;env&gt;/apis.tfstate</code>",
         "environment: the APIs (<code>/openai</code>, and <code>/foundry/openai</code> where <code>foundry_agents_enabled</code>), "
         "backends, shared fragments, diagnostics and each API's caller registry (one include per agent file of its kind); each "
         "agent's product linked to the API of its kind; APIM's built-in all-access subscription suspended"],
        ["4", "removed agents", "<code>stacks/onboarding</code> (destroy)", "<code>&lt;env&gt;/onboarding/&lt;app&gt;.tfstate</code>",
         "agent state whose file is gone (an orphan): its fragment, product and subscription"],
        ["5", "removed landing zones", "<code>stacks/landing-zone</code> (destroy)",
         "<code>&lt;env&gt;/landing-zones/&lt;landing_zone&gt;.tfstate</code>",
         "landing-zone state whose file is gone; the stages <code>plan_gwcfg_&lt;env&gt;_landing_zone_orphans</code> and "
         "<code>apply_gwcfg_&lt;env&gt;_landing_zone_orphans</code> are the last"],
    ])
    dod = check(
        "Security's approval is on the pull request and it is merged; aiplz-gateway-config-cd applied dev without errors.",
        "Peering between the hub and the landing zone VNet shows <b>Connected</b> on both sides.",
        f"From the landing zone VNet the gateway name resolves (through its CNAME to ….privatelink.azure-api.net) to the APIM private endpoint's IP "
        f"in hub snet-pe ({GW_SNET['dev']} in dev, {GW_SNET['prod']} in prod), not a public one.",
        f"The landing zone's Key Vault shows the secret <code>aiplz-gateway-key-staff-assistant</code> with an expiry (portal; its "
        f"value is not readable from outside the VNet).",
        f"{test_link('T1')} (token and key) returns 200 with a completion; {test_link('T14')} (token, no key) returns 401 "
        f"<code>subscription_key_missing</code>; {test_link('T4')} (the probe identity) returns 403; {test_link('T5')} returns 429.",
        f"{test_link('T11')}: the synthetic name, record number and phone come back restored, and <code>t11_pii_logs.py</code> finds "
        f"placeholders only in the gateway's traces.",
        f"Token totals for <code>staff-assistant</code> appear in App Insights ({test_link('T7')}).",
        "Prod: the run's approval is given and the same checks pass while prod is up.")
    off = steps_ol(
        "Open a pull request that deletes the agent's file <code>onboarding/dev/staff-assistant.yaml</code> (and later the prod file).",
        "CI plans the removal; Security reviews.",
        "Merge: the CD pipeline re-applies <code>apis</code> (the include disappears from the caller registry), then its "
        "<i>removed agents</i> stage destroys that agent's onboarding state: its fragment, product and subscription, so its key "
        "stops working at once. Its Key Vault secret stays and expires: the management plane cannot delete a secret, and the key "
        "opens nothing once its subscription is gone; re-onboarding overwrites it. The landing zone and any other agent of the "
        "workload stay attached.",
        "After approval the same happens in prod.",
        "Check: a call from the removed agent fails with 401 <code>subscription_key_invalid</code> (its subscription is gone), and "
        "with 403 <code>caller_not_onboarded</code> even if it borrowed another agent's key (its fragment is gone). "
        "<code>aiplz-platform/scripts/list_orphan_states.py</code> shows beforehand which states CD would destroy (it needs "
        "Storage Blob Data Reader on <code>tfstate-gateway-config</code>).",
        "When no agent file names the landing zone any more, a pull request may delete "
        "<code>onboarding/&lt;env&gt;/landing-zones/sta.yaml</code>: the <i>removed landing zones</i> stage destroys its state, "
        "the DNS links, the Key Vault's record and both peerings. The gateway name then resolves only to its public address, which the landing zone's NSG "
        "blocks and <code>/openai</code> would refuse (403 <code>private_access_only</code>); the workload team may destroy its "
        "landing zone.")
    mistakes = table(["Symptom", "Cause", "Fix"], [
        ["CI fails in <code>check_onboarding.py</code>", "An all-zero placeholder left from the example, a file name that is not the "
         "<code>app</code> value, a model that is not deployed in that environment, or an object ID already in another file",
         "Fix the file as the check says; it names the file and the problem"],
        ["403 <code>caller_not_onboarded</code> on every call", "Wrong ID in <code>callers[].object_id</code> — often the client ID, or the ID "
         "from another environment", "Copy the object ID from <code>terraform output -json onboarding</code> in the workload's "
         "<code>infra/</code>; re-run the PR"],
        ["403 <code>model_not_allowed</code>", "The deployment the app calls is not in <code>models</code>", "Add it to the file (if the "
         "environment has it)"],
        ["Gateway name does not resolve (or resolves to a public address)", "The landing zone VNet is not linked to the gateway's "
         "DNS zone, <code>privatelink.azure-api.net</code> (the same zone name in dev and prod)",
         "Check <code>network.vnet_id</code> in the landing-zone file; re-apply its landing-zone state"],
        ["Peering fails to create", f"The landing zone VNet overlaps another range; each landing zone needs the next free /22 (dev "
         f"{NET['dev']['next_app']}, prod {NET['prod']['next_app']})",
         f"Fix the landing zone's address space first ({adr(19)}), then onboard"],
        ["401 <code>unauthorized</code>", "The token is not for app-aigw-&lt;env&gt; (scope <code>api://app-aigw-&lt;env&gt;/.default</code>) "
         "or comes from another tenant, or the call has a key and no token", f"Request the token for the gateway's scope ({adr(27)})"],
        ["401 <code>subscription_key_missing</code>", "The call carries no <code>api-key</code> header (or query parameter): the "
         "agent did not send its key", f"Check that the agent reads <code>GATEWAY_KEY_SECRET_URI</code> and sends the key on every call "
         f"({test_link('T14')} shows this answer on purpose)"],
        ["401 <code>subscription_key_invalid</code>", "The key was rotated and the agent still holds the old one, it is the other "
         "entrance's key (an app's key on <code>/foundry/openai</code>), or the agent was offboarded",
         "The agent reads the secret again and retries once; if it persists, check the secret's newest version and the entrance"],
        ["403 <code>subscription_mismatch</code>", "A valid key of another agent with this agent's token", "Each agent sends its own key, "
         "from its own secret <code>aiplz-gateway-key-&lt;app&gt;</code>"],
        ["The agent fails with its own code <code>gateway_key_unavailable_404</code>", "Key Vault has no secret for it yet: its onboarding "
         "file has not merged in that environment", "Merge the onboarding file; the agent reads the key on its next call"],
        ["Plan of the landing-zone state: <code>The private endpoint pe-kv-agent-sta-dev of the landing zone's Key Vault … apply "
         "the workload's repository (its landing zone) before its landing-zone file (ADR-053).</code>",
         "The landing-zone file merged before the workload's first apply created its Key Vault and private endpoint",
         "Run the workload's CD first, then the gateway-config CD again"],
        ["Apply fails with an authorisation error on the landing zone VNet", "The gateway-config apply identity lacks Network "
         "Contributor on the landing zone VNet",
         "The template grants it from <code>gateway_config_principal_id</code>; re-run the workload's apply"],
        ["400 <code>streaming_not_supported</code>", "The app asks for <code>\"stream\": true</code> while its <code>pii_mode</code> is "
         "<code>anonymize</code>: a streamed answer cannot be restored", "Call without streaming, or choose another mode in "
         "<code>data_protection</code> by a reviewed pull request"],
        ["CI: <code>'data_protection' is a required property</code> or <code>'data_classification' is a required property</code>",
         "The file does not say how sensitive the app's data is", "Add <code>data_protection.data_classification</code>; pick the class "
         "of the most sensitive data the app may receive"],
        ["CI: <code>data_protection/pii_mode: … is not allowed for … data</code>", "The mode is not one the classification allows "
         "(for example <code>off</code> for confidential data, or <code>detect</code> in prod)",
         "Remove <code>pii_mode</code> to take the default, or choose a mode from the message; an app that needs real patient data is "
         "<code>highly_confidential</code>, which Security reviews"],
        ["CI: <code>data_protection/detector: deid needs the de-identification service, which is off in dev</code>",
         "The environment does not run the optional detector (the lab's default)", "Use <code>language</code>, or switch "
         f"de-identification on first ({pg('12', '12 · switch on de-identification', 'deid')})"],
        ["413 <code>pii_check_too_large</code>", "More message text than one personal data check carries (5 documents of 5,000 characters)",
         "Trim the conversation history the app sends; the gateway never truncates"],
        ["503 <code>pii_check_unavailable</code>", "Azure AI Language did not answer the gateway (the Foundry private endpoint, APIM's role on "
         "the account, or the service)", "Check the Foundry account and its private endpoint; the gateway fails closed until Language answers"],
        ["CI: <code>network: an agent file has no network block: the landing zone's own file "
         "(onboarding/dev/landing-zones/&lt;landing_zone&gt;.yaml) attaches its VNet, once for all its agents</code>",
         "An agent file with the VNet in it", "Remove the <code>network</code> block; name the landing zone in "
         "<code>landing_zone</code> instead"],
        ["CI: <code>landing_zone: sta has no file onboarding/dev/landing-zones/sta.yaml: attach the landing zone first …</code>",
         "The landing-zone file is missing, or a pull request deletes it while an agent file still names it",
         "Add the landing-zone file in the same pull request, or remove the agent files first"],
        ["CI: <code>owner_group: … differs from landing zone sta's grp-agent-sta-devs: one workload, one owner …</code>",
         "Another team's agent in this workload's landing zone", f"Give that team its own workload ({adr(52)}, {pg('12')})"],
        ["CI: <code>data_protection/data_classification: highly_confidential data may not run in landing zone sta, whose "
         "data_boundary is non-phi …</code>", "A PHI agent in a non-PHI landing zone, or the reverse",
         "Put the agent in a landing zone of its side; PHI and non-PHI agents never share one"],
        ["A Foundry agent's model calls fail", "The file's <code>kind</code> is missing (so <code>app</code>): its state writes a Key "
         "Vault secret instead of the project's gateway connection, and its key opens <code>/openai</code> only; or the object ID is "
         "not the project identity's (403 <code>caller_not_onboarded</code>)",
         "Set <code>kind: foundry-project</code>, the project as the one caller and its principal ID"],
        ["CI: <code>callers: a foundry-project has exactly one caller, its project proj-agent-sta-&lt;agent code&gt;-dev …</code>",
         "A Foundry project's file with several callers, or a caller that is not the project",
         "List only the project, <code>proj-agent-&lt;landing_zone&gt;-&lt;agent code&gt;-&lt;env&gt;</code>, with its identity's object ID"],
    ])
    return ("<h2>The onboarding files</h2>"
            + "<p>Two kinds of file in <code>aiplz-gateway-config/onboarding/&lt;env&gt;/</code>: one landing-zone file per workload "
              "in <code>landing-zones/</code>, named after the workload code, and one file per agent, named after the agent. Their "
              "formats are <code>onboarding/landing-zone.schema.json</code> and <code>onboarding/schema.json</code>; start from the "
              "examples below, which the pipelines never deploy. The values come from the workload's <code>infra/</code>: "
              "<code>terraform output -json landing_zone_attachment</code> holds the landing-zone file and "
              "<code>terraform output -json onboarding</code> one agent file per agent.</p>"
            + cmd(LZ_EXAMPLE_YAML, title="aiplz-gateway-config/onboarding/examples/landing-zones/sta.yaml")
            + "<h3>The landing-zone file, field by field</h3>" + lzt
            + cmd(EXAMPLE_YAML, title="aiplz-gateway-config/onboarding/examples/staff-assistant.yaml")
            + "<h3>The agent file, field by field</h3>" + ft + _classification_table()
            + '<h3 id="foundry-project">A Foundry project: kind foundry-project</h3>'
            + f"<p>A Foundry agent's {term('Foundry project')} is onboarded like a container agent, with one difference: its "
              f"{term('prompt agent', 'prompt agents')} call from Microsoft's {term('managed agent inference plane')}, not from a VNet, "
              f"so nothing is peered and no DNS link is needed, and its caller is the project's system-assigned identity (its entry in "
              f"<code>terraform output -json onboarding</code>, {pg('07', '07 · the Foundry project', 'foundry')}). It names "
              f"<code>landing_zone</code>, the workload's landing zone whose Foundry resource holds the project, and exactly one "
              f"caller, the project <code>proj-agent-&lt;landing_zone&gt;-&lt;agent code&gt;-&lt;env&gt;</code>; the owner and "
              f"PHI-boundary rules apply as for any agent. Instead of a Key Vault secret, its onboarding state writes the project's "
              f"gateway connection <code>aiplz-gateway</code>: the project's managed identity brings the token for "
              f"<code>api://app-aigw-&lt;env&gt;</code>, and the agent's {term('gateway key')} travels as its <code>api-key</code> "
              f"header, write-only and rewritten whenever the key changes. The connection belongs to the onboarding, not to the "
              f"landing-zone template, because the key exists only there ({adr(53)}; that the header reaches the gateway: confirm "
              f"on your first build). Its "
              f"fragment matches on the {term('Foundry entrance')} only, so the project identity gets 403 "
              f"<code>caller_not_onboarded</code> on <code>/openai</code>, and an app's identity the same on <code>/foundry/openai</code>; "
              f"its key is linked to <code>/foundry/openai</code> only, so it gets 401 <code>subscription_key_invalid</code> on "
              f"<code>/openai</code>. "
              f"Models, limits and <code>data_protection</code> work as for any app; the PII step also masks the agents' tool results "
              f"and tool-call arguments ({adr(50)}).</p>"
            + cmd(FOUNDRY_YAML, title="aiplz-gateway-config/onboarding/examples/staff-assistant-foundry.yaml")
            + "<h2>The check CI runs</h2>"
            + "<p><code>scripts/check_onboarding.py</code> reads every file before Terraform sees it, in the <i>validate</i> stage of "
              "aiplz-gateway-config-ci (and in <code>make onboarding-check</code> on your laptop). Per landing-zone file "
              "<code>onboarding/&lt;env&gt;/landing-zones/&lt;landing_zone&gt;.yaml</code>:</p>"
            + "<ul><li>it matches <code>onboarding/landing-zone.schema.json</code>; the file name is the landing zone and the folder "
              "above <code>landing-zones/</code> the environment;</li>"
              "<li>no all-zero placeholder subscription in <code>network.vnet_id</code>, and one VNet in one landing-zone file per "
              "environment (two files would peer one VNet twice).</li></ul>"
            + "<p>Per agent file <code>onboarding/&lt;env&gt;/&lt;app&gt;.yaml</code>:</p>"
            + "<ul><li>it matches <code>onboarding/schema.json</code> (strict YAML 1.2: no duplicate keys, <code>yes</code> is not a boolean);</li>"
              "<li>no file has a <code>network</code> block; every agent names its <code>landing_zone</code>, which has its "
              "file in <code>landing-zones/</code> (so a landing-zone file cannot be removed while an agent names it), the same "
              "<code>owner_group</code> and the agent's side of the PHI boundary;</li>"
              "<li>the file name is the app and the folder is the environment (only <code>dev</code> and <code>prod</code>);</li>"
              "<li>the monthly quota is at least the per-minute limit;</li>"
              "<li>no all-zero placeholder object ID or subscription (the example uses them on purpose);</li>"
              "<li>every model is a deployment of that environment (<code>environments/&lt;env&gt;/apis.tfvars</code>);</li>"
              "<li>an object ID appears in one file per environment only (otherwise the gateway would give the identity to two apps);</li>"
              "<li><code>kind</code> is <code>app</code> (default, a container agent) or <code>foundry-project</code> (only where "
              "<code>foundry_agents_enabled</code> is true in <code>environments/&lt;env&gt;/onboarding.tfvars</code>, the same as "
              "<code>apis.tfvars</code>; exactly one caller, its project <code>proj-agent-&lt;landing_zone&gt;-&lt;agent code&gt;-&lt;env&gt;</code>, "
              "whose gateway connection gets the key), said in words;</li>"
              "<li><code>key_generation</code>, when present, is a positive integer;</li>"
              "<li><code>data_protection</code> names a <code>data_classification</code> and holds only <code>pii_mode</code>, "
              "<code>detector</code>, <code>extra_categories</code> (Age and Date; with deid also Hospital, Organization and "
              "Profession; each once) and <code>log_content</code> (a real boolean);</li>"
              "<li><code>environments/&lt;env&gt;/onboarding.tfvars</code> agrees with <code>apis.tfvars</code>: the same model "
              "deployments, <code>deid_enabled</code>, <code>foundry_agents_enabled</code> and <code>usage_pipeline_enabled</code>, "
              "and <code>environments/&lt;env&gt;/landing-zone.tfvars</code>' <code>allowed_app_address_space</code> is one of "
              "the <code>private_source_ranges</code>;</li>"
              "<li><code>detector: deid</code> only where the environment runs de-identification (<code>deid_enabled</code> in "
              "<code>environments/&lt;env&gt;/onboarding.tfvars</code>, the same as <code>apis.tfvars</code>), and Hospital, "
              "Organization and Profession only with it;</li>"
              "<li>a <code>pii_mode</code> is one the classification allows in that environment, said in words: "
              "<code>data_protection/pii_mode: off is not allowed for confidential data in dev: allowed anonymize, block, detect "
              "(default anonymize; ADR-048)</code>.</li></ul>"
            + "<p>Two warnings, which do not fail the check: a <code>highly_confidential</code> app that lists a Global deployment "
              "(<code>global_model_deployments</code> in <code>environments/&lt;env&gt;/onboarding.tfvars</code>, here gpt-5-mini; "
              "lab compromise “PHI apps on Global deployments”), and a <code>highly_confidential</code> app that masks with Language "
              "where de-identification is available. The onboarding stack warns the same way at plan time.</p>"
            + "<p>The same rules are enforced three times: by the JSON Schema, by this script (which adds the cross-file rules) and by "
              "Terraform preconditions in the stacks, so a plan never relies on CI alone.</p>"
            + cmd("python3 scripts/check_onboarding.py onboarding     # or: make onboarding-check",
                  title="aiplz-gateway-config — offline, no Azure (Python with requirements-dev.txt)")
            + "<h2>What the CD pipeline applies, in order</h2>"
            + f"<p>From <code>aiplz-gateway-config/pipelines/stages/deploy.yml</code>, the same stages in aiplz-gateway-config-cd and lab-up. "
              f"Every state is planned and saved by the read-only identity and applied only if it changed ({adr(33)}).</p>" + order
            + call(f"<b>Why this order.</b> A landing zone is attached before its agents are admitted and detached only after them; "
                   f"a new agent's fragment and product must exist before the API policy includes the one and <code>apis</code> links "
                   f"the other, and a removed agent's include and link must be gone before its fragment and product are destroyed "
                   f"({adr(37)}, {adr(38)}, {adr(52)}, {adr(53)}). lab-down runs it backwards: <code>apis</code> "
                   f"first, then every onboarding state, then every landing-zone state.")
            + "<h2>The agent's policy fragment</h2>"
            + f"<p>Each agent's onboarding state renders <code>policies/app-fragment.xml.tftpl</code> into the fragment <code>app-&lt;app&gt;</code>: "
              f"it matches the token's <code>oid</code> against the app's object IDs on its kind's entrance only, names the caller and "
              f"its kind, sets its content safety and data protection variables, refuses a gateway key that is not the app's own "
              f"(403 <code>subscription_mismatch</code>, the {term('key binding')}), refuses models outside the app's list and "
              f"applies the app's token limit (policy steps 2 and 3, "
              f"{pg('05')}); the shared PII step reads the data protection variables right after it.</p>"
            + cmd(FRAGMENT_XML, title="policies/app-fragment.xml.tftpl — excerpt (… marks lines left out)")
            + "<p>The <code>apis</code> state includes, in each API's policy, one fragment per agent file of that API's kind, right "
              "after token validation (on <code>/openai</code> the private-source check runs before both). Before any of it, APIM "
              "itself refuses a call without a valid key of a product linked to the API; the API policy records the accepted key's "
              "subscription for the binding and deletes the key before the backend call:</p>"
            + cmd(REGISTRY_XML, title="policies/callers-registry.xml.tftpl — excerpt")
            + cmd(API_POLICY_XML, title="policies/api-azure-openai.xml.tftpl — excerpt (… marks lines left out)")
            + call("APIM accepts <code>llm-token-limit</code> inside a <code>choose</code> in a fragment: over the per-minute limit the "
                   "caller gets 429 with <code>Retry-After</code>, through the shared error section (" + adr(40) + ").")
            + _gateway_key_section()
            + "<h2>Definition of done</h2>" + dod
            + "<h2>Offboarding</h2>" + off
            + "<h2>Common mistakes</h2>" + mistakes
            + call("Order matters: the landing zone's VNet, its Key Vault and the agents' identities must exist before their onboarding "
                   "applies, and an agent calls the gateway only once its file has merged (until then it has no key). They "
                   "exist once the workload's first apply in that environment has run (its CD, before the onboarding pull request), and "
                   "neither lab-down nor the workload's nightly -down removes them — so <code>lab-up &lt;env&gt;</code> runs platform → "
                   "gateway-config, the onboarding always finds them, and the workload's own <code>agent-staff-assistant-up</code> then "
                   f"brings its agents back to an attached gateway ({adr(25)}, {adr(47)}, {adr(52)}).", warn=True)
            + f"<p>Next: {pg('09')} — the pipelines behind every step.</p>")
