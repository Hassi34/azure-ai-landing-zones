"""09 identity and access, 10 delivery pipelines, 11 observability and security, 12 lab lifecycle and cost."""
from lib import D, page
from data import TOTALS, SFX


def d09():
    d = D(1780, 1180)
    d.container("tenant", 20, 25, 560, 1140, "zone", "Microsoft Entra ID — Zava (Free)", icon="entra",
                val="Security Defaults · 2 break-glass Global Admins (FIDO2)", props=[("Licence", "Entra ID Free"), ("Not available", "Conditional Access, PIM, access reviews, sign-in log export (documented for the hospital)")])
    groups = [
        ("Platform-Owners", "Owner · zava (root MG)"), ("Platform-Contributors", "Contributor · zava-platform"),
        ("Network-Ops", "alz Network-Management · platform; Reader · root"), ("Security-Ops", "alz Security-Operations · root"),
        ("AI-Platform-Ops", "Contributor · zava-ai-platform; LZ roles via vending"), ("App-ska-Owners", "Contributor ska dev; Reader ska prod"),
        ("App-ska-Devs", "Contributor ska dev"), ("FinOps-Readers", "Cost Management Reader · root"), ("Auditors", "Reader · root"),
        ("Agent-Portal-Users", "assigned to app-portal-<env> + Agent.Invoke (per user)"),
    ]
    d.text(35, 85, "PERSONA GROUPS (identity/)", "t-cap")
    for i, (g, r) in enumerate(groups):
        d.row(f"g-{g}", 35, 95 + i * 40, "group", g, val=r, w=530, props=[("Group", g), ("Standing roles", r), ("Members", "from identity/environments/prod/identity.tfvars")])
    d.text(35, 515, "APP REGISTRATIONS", "t-cap")
    apps = [("app-aigw-dev / -prod", "roles Model.Invoke · MCP.Invoke · Agent.Invoke · scope access_as_user"),
            ("app-portal-dev / -prod", "SPA · own scope · pre-authorised on the gateway · backend FIC"),
            ("SharePoint indexer (planned)", "Graph read for the assistant's indexer (platform ADR-0110)")]
    for i, (a, v) in enumerate(apps):
        d.row(f"a-{i}", 35, 525 + i * 40, "app", a, val=v, w=530)
    d.text(35, 665, "MICROSOFT GRAPH APPLICATION PERMISSIONS", "t-cap")
    graph = [("id-identity-apply-prod", "Application.ReadWrite.OwnedBy · Group.Create · User.ReadBasic.All"),
             ("id-identity-plan-prod", "Application.Read.All · Group.Read.All · User.ReadBasic.All"),
             ("id-vending-plan-canary/prod", "Group.Read.All (find persona groups by name)"),
             ("id-aigw-plan|apply-dev/prod", "Application.Read.All (find app-aigw-<env>) — via assignments")]
    for i, (a, v) in enumerate(graph):
        d.row(f"gr-{i}", 35, 675 + i * 40, "uami", a, val=v, w=530)
    d.container("assign", 35, 845, 530, 310, "note", "identity/assignments — run by an administrator", icon="approval",
                props=[("Why", "Application.ReadWrite.OwnedBy cannot create app role assignments; AppRoleAssignment.ReadWrite.All would allow escalation (platform ADR-0112)")])
    d.lines(47, 893, [
        "Entra Free cannot assign groups to apps, so every",
        "Agent-Portal-Users member is assigned individually:",
        "  app-portal-<env> default role (sign-in)",
        "  app-aigw-<env> Agent.Invoke (OBO tokens carry it)",
        "Workload identities → gateway app roles:",
        "  ska project MI, AI Search MI → Model.Invoke",
        "Graph permissions for vended identities:",
        "  id-aigw-* → Application.Read.All",
        "State: identity prod container, key assignments.tfstate",
        "Run locally by a Privileged Role / Global Administrator.",
    ], "t-val", gap=24)

    # OIDC federation
    d.container("oidc", 600, 25, 560, 560, "plain", "Workload identity federation — how a pipeline signs in", icon="lock",
                props=[("Template", "pipelines/templates/steps/terraform.yml"), ("Env", "ARM_USE_OIDC, ARM_USE_AZUREAD, ARM_OIDC_AZURE_SERVICE_CONNECTION_ID, ARM_ADO_PIPELINE_SERVICE_CONNECTION_ID, ARM_OIDC_REQUEST_TOKEN = System.AccessToken"), ("ADR", "platform 0013, 0115")])
    d.node("o-job", 620, 80, "pipeline", "Pipeline job (plan stage)", val="mdp-devops-eus2-001", w=240)
    d.node("o-sc", 900, 80, "uami", "sc-platform-prod-plan", val="ARM service connection · WIF", w=240)
    d.node("o-tok", 620, 220, "devops", "Azure DevOps OIDC token", val="iss https://vstoken.dev.azure.com/<org-id>", sub="sub sc://<org>/zava/sc-platform-prod-plan", w=520)
    d.node("o-fic", 620, 340, "uami", "id-platform-plan-prod-eus2-001", val="federated credential · aud api://AzureADTokenExchange", sub="client id → PLAN_CLIENT_ID in vg-platform-prod", w=520)
    d.node("o-at", 620, 460, "entra", "Entra access token", val="ARM · state storage · Graph", w=240)
    d.node("o-arm", 900, 460, "monitor", "Azure Resource Manager", val="RBAC decides what it may do", w=240)
    d.flow("o1", [d.pt("o-job", "r"), d.pt("o-sc", "l")], "id", speed=50)
    d.flow("o2", [d.pt("o-sc", "b"), (1020, 220)], "id", speed=50)
    d.flow("o3", [d.pt("o-tok", "b"), d.pt("o-fic", "t")], "id", speed=50)
    d.flow("o4", [d.pt("o-fic", "b", -140, 0), d.pt("o-at", "t")], "id", speed=50)
    d.flow("o5", [d.pt("o-at", "r"), d.pt("o-arm", "l")], "id", speed=50)

    # RBAC scope tree
    d.container("rbac", 1180, 25, 580, 1140, "plain", "Who may do what, where (RBAC scopes)", icon="policy")
    scopes = [
        ("s-trg", 1195, 75, 550, "mg", "Tenant Root Group", [
            "Platform MG Contributor → platform apply (canary, prod)", "Platform Reader → platform + vending plan", "custom roles defined here"]),
        ("s-plat", 1215, 205, 530, "sub", "sub-platform / sub-canary", [
            "Platform Subscription Owner → platform-<env>-apply", "state containers: plan Blob Data Reader, apply Contributor"]),
        ("s-lz", 1215, 315, 530, "mg", "zava-landingzones + zava-ai-platform", [
            "Zava Landing Zone Owner → vending-<env>-apply", "('*' minus policy, MG, role definition, hybrid network)"]),
        ("s-hub", 1215, 425, 530, "vnet", "vnet-hub · IPAM pools · AVNM · AMPLS", [
            "Hub Peering role, IPAM Pool User, Network Manager Read → vending apply", "RBAC Admin (only AMPLS role + Reader) → vending apply"]),
        ("s-sub", 1235, 545, 510, "sub", "landing-zone subscription (e.g. sub-aigw-dev)", [
            "plan: Landing Zone Plan Reader (list keys for refresh)", "apply: Contributor + RBAC Admin (no Owner/UAA/RBAC Admin)",
            "apply: Network Contributor on rg-<wl>-network-<env>-…", "groups from the definition: AI-Platform-Ops Contributor (dev)"]),
        ("s-x", 1235, 705, 510, "rg", "cross-landing-zone (definition access:)", [
            "hub_ampls: apply AMPLS Scoped Resource Contributor, plan Reader", "trace_workspace: apply Log Analytics Reader, plan Reader"]),
        ("s-in", 1255, 815, 490, "rg", "inside the landing zone (template roles)", [
            "APIM MI → Foundry (Cognitive Services User), Key Vault", "ska project MI → Blob (ABAC), Cosmos, Search data roles"]),
    ]
    for sid, x, y, w, kind, title, lines in scopes:
        h = 38 + len(lines) * 16
        d.container(sid, x, y, w, h, kind, title, props=[("Grants", " | ".join(lines))])
        d.lines(x + 12, y + 44, lines, "t-val", gap=16)
    d.container("bg", 1195, 940, 550, 210, "warn", "Break-glass and Entra Free limits", icon="user")
    d.lines(1207, 988, ["Two cloud-only Global Admins with FIDO2 keys, excluded", "from nothing (no Conditional Access on Free); runbook", "identity/RUNBOOK-break-glass.md (platform ADR-0111).",
                        "No PIM: standing roles on groups only, reviewed by PR.", "No sign-in log export on Free: audit logs only",
                        "(Entra AuditLogs → log-mgmt by a manual setting)."], "t-small", gap=17)

    # flows from identity to scopes
    d.flow("r1", [d.pt("o-arm", "r"), (1170, 489), (1170, 100), (1195, 100)], "id", speed=60)
    d.flow("r2", [d.pt("g-Platform-Owners", "r"), (590, 110), (590, 600), (1188, 600), (1188, 110), (1195, 110)], "id", speed=60, static=True)
    steps = [
        {"title": "People", "text": "Ten persona groups hold standing roles at management-group scope; no PIM on Entra Free.", "focus": [f"g-{g}" for g, _ in groups]},
        {"title": "Applications", "text": "The gateway app defines Model.Invoke, MCP.Invoke and Agent.Invoke; the portal SPA is pre-authorised on it.", "focus": ["a-0", "a-1", "a-2"]},
        {"title": "Pipelines sign in without secrets", "text": "Azure DevOps issues an OIDC token for the service connection; Entra trusts it through the managed identity's federated credential.", "focus": ["o-job", "o-sc", "o-tok", "o-fic", "o-at", "o-arm"], "flows": ["o1", "o2", "o3", "o4", "o5"]},
        {"title": "Scoped rights", "text": "Each identity's roles sit exactly where its layer works: tenant root for governance, subscriptions for landing zones, single resources for cross-LZ access.", "focus": ["s-trg", "s-plat", "s-lz", "s-hub", "s-sub", "s-x", "s-in"], "flows": ["r1"]},
        {"title": "Admin-run assignments", "text": "App role assignments and Graph permissions are run by an administrator from identity/assignments.", "focus": ["assign", "gr-0", "gr-1", "gr-2", "gr-3"]},
    ]
    notes = """<ul><li>Each layer environment has a plan identity (read + list keys) and an apply identity (write), both federated with their own service connection; pipelines are authorised for exactly their connections.</li>
<li>Identity names: <code>id-&lt;layer|workload&gt;-plan|apply-&lt;env&gt;-eus2-001</code>.</li></ul>"""
    return page("09-identity-and-access.html", "Identity and access", "People, applications and pipeline identities: the persona groups and their roles, app registrations, Graph permissions, how pipelines sign in with workload identity federation, and the RBAC scope of every identity.",
                d, steps, boxes=("mg", "sub", "rg", "zone"), flows=("id",), notes=notes,
                sources="zava-platform/identity, identity/assignments, bootstrap (main.roles.tf, main.graph.tf, main.identities.tf), platform/governance (persona roles), vending (main.rbac.tf, main.access.tf).",
                status="Entra ID Free")


def d10():
    d = D(1780, 1120)
    d.node("dev", 20, 60, "user", "Engineer", val="branch → PR", w=150)
    d.container("repos", 190, 30, 330, 470, "plain", "Azure Repos (project zava)", icon="repo", sub="GitFlow: feature → develop → main")
    repos = [("zava-platform", "bootstrap · identity · platform · +3"), ("zava-ai-platform", "gateway, agent-landing-zone, pipelines"),
             ("zava-ai-gateway-config", "dev/prod values, access contracts"), ("zava-agent-portal", "SPA + FastAPI + infra + pipelines"),
             ("zava-staff-knowledge-assistant", "LZ instance, agent, knowledge, evals")]
    for i, (r, v) in enumerate(repos):
        d.row(f"r-{i}", 205, 90 + i * 46, "repo", r, val=v, w=300)
    d.lines(205, 335, ["Branch policies (bootstrap, once main/develop exist):", "  build validation: CI + layer pipelines (path filters)", "  1 reviewer, submitter may approve (single-person lab)",
                       "  Azure Repos ignores YAML pr: triggers", "", "Shared templates: zava-platform/pipelines/", "  consumed by tag pipelines/vX.Y.Z (repository resource)"], "t-small", gap=16)

    d.container("pipes", 540, 30, 600, 470, "plain", "Pipelines", icon="pipeline")
    pl = [("zava-platform-ci", "fmt · validate · tflint · terraform test · checkov (baseline) · gitleaks"),
          ("identity", "identity-prod: plan → approval → apply (main)"),
          ("platform", "canary: governance (develop) · prod: governance → management → connectivity (main)"),
          ("vending", "canary (develop) · prod (main)"),
          ("drift", "nightly 05:00 UTC · plan every root · Boards issue on drift"),
          ("gateway (ai-platform)", "network → platform → gateway-config → onboarding → contracts · action apply|destroy"),
          ("ci (ai-platform)", "tests, check-config, rule scripts, checkov, gitleaks")]
    for i, (p, v) in enumerate(pl):
        d.row(f"p-{i}", 555, 75 + i * 46, "pipeline", p, val=v, w=570)
    d.lines(555, 410, ["One stage pair per Terraform root: plan_<layer>_<env>_<stack> / apply_…", "Plan stages of later roots run when an earlier apply was skipped (no changes).", "Tools pinned: Terraform 1.16.5 (SHA-256), tflint 0.66.0, checkov 3.4.5, gitleaks 8.30.1"], "t-small", gap=16)

    # stage flow
    d.container("stage", 20, 520, 1120, 300, "zone", "Every layer run (platform ADR-0116)", icon="pipeline")
    st = [("s-val", "pipeline", "Validate", "fmt · tflint · test"), ("s-plan", "uami", "Plan", "plan id · saved plan"),
          ("s-guard", "policy", "Delete guard", "protected types"), ("s-sum", "doc", "Summary", "artifact per stack"),
          ("s-appr", "approval", "Approval", "prod env · 3 days"), ("s-apply", "uami", "Apply", "apply id · saved plan")]
    sdet = {
        "s-val": [("Checks", "terraform fmt, validate, tflint, terraform test (mocked), checkov vs .checkov.baseline, gitleaks, script tests")],
        "s-plan": [("Identity", "PLAN_CLIENT_ID via sc-<layer>-<env>-plan (OIDC)"), ("Command", "terraform plan -lock=false -detailed-exitcode -out=tfplan -var-file=…"), ("Output", "HAS_CHANGES; tfplan.json")],
        "s-guard": [("Script", "pipelines/scripts/delete_guard.py"), ("Protected", "RGs, storage, Key Vault, MGs, workspaces, VNets, identities, Entra objects, APIM, Foundry, Cosmos DB, Event Hub, ASE"), ("Override", "allowProtectedDeletes run parameter")],
        "s-sum": [("Summary", "markdown on the run page"), ("Artifact", "plan-<layer>-<env>-<stack>")],
        "s-appr": [("Environment", "<layer>-prod / <wl>-prod"), ("Approver", "john.doe@contoso.com until Platform-Owners exists"), ("Timeout", "4,320 minutes")],
        "s-apply": [("Identity", "APPLY_CLIENT_ID via sc-<layer>-<env>-apply"), ("Command", "terraform apply <saved plan>"), ("When", "apply branch + plan has changes")],
    }
    for i, (sid, icon, label, val) in enumerate(st):
        d.node(sid, 40 + i * 180, 580, icon, label, val=val, w=165, h=74, props=sdet[sid])
    for i in range(len(st) - 1):
        d.flow(f"sf{i}", [d.pt(st[i][0], "r"), d.pt(st[i + 1][0], "l")], "mgmt", speed=60)
    d.lines(40, 690, ["develop applies dev / canary with no approval; main applies prod after approval.", "action: destroy plans with -destroy and applies that saved plan through the same gate.",
                      "Only the apply identity can write; the plan identity reads (and lists keys for refresh)."], "t-small", gap=18)

    # pool + state + targets
    d.container("mdp", 20, 840, 540, 265, "sub", "sub-platform · rg-devops-eus2-001", icon="sub")
    d.node("pool", 40, 890, "pool", "mdp-devops-eus2-001", val="Standard_D2ads_v5 · max 2 · no standby", sub="ubuntu-24.04 · Dev Center dc-/dcp-devops-eus2-001", w=500)
    d.node("dspoke", 40, 985, "vnet", "vnet-devops-eus2-001 (phase 2)", val="agents 10.100.4.0/24 · pe 10.100.5.0/26", w=500)
    d.container("state", 580, 840, 560, 265, "sub", "Terraform state (one account per layer)", icon="state")
    stt = [("bootstrap", "local first run → migrated"), ("identity", "prod: terraform.tfstate, assignments.tfstate"), ("platform", "canary + prod: governance / management / connectivity"),
           ("vending", "canary + prod: terraform.tfstate"), ("landing zones", "sttf<wl><env>eus2" + SFX + " · <stack>.tfstate (vending)")]
    for i, (k, v) in enumerate(stt):
        d.row(f"st-{i}", 595, 885 + i * 42, "state", f"sttf{k}…" if i < 4 else "per landing zone", val=v, w=530)
    d.container("targets", 1160, 30, 600, 1075, "plain", "What each pipeline changes", icon="monitor")
    tg = [("identity", "Entra groups + app registrations", "entra"), ("platform · governance", "management groups, policy, roles (tenant root)", "mg"),
          ("platform · management", "log-mgmt, AMA, DCRs, alerts, budget", "loganalytics"), ("platform · connectivity", "hub, firewall, DNS, AMPLS, AVNM", "vnet"),
          ("vending", "subscriptions, spokes, state, identities, ADO wiring", "sub"), ("gateway", "APIM, Foundry, usage pipeline, contracts", "apim"),
          ("ska-infra / ska-release", "agent LZ instance · knowledge, agent, evaluation", "agent"), ("portal", "SWA, Container Apps, Cosmos DB, registry", "swa")]
    for i, (a, b, ic) in enumerate(tg):
        d.node(f"t-{i}", 1180, 80 + i * 92, ic, a, val=b, w=560)

    # flows
    d.flow("push", [d.pt("dev", "r"), (190, 89)], "mgmt", speed=50)
    d.flow("trig", [d.pt("r-0", "r"), d.pt("p-2", "l")], "mgmt", speed=60, curve=True)
    d.flow("trig2", [d.pt("r-1", "r"), d.pt("p-5", "l")], "mgmt", speed=60, curve=True)
    d.flow("run", [d.pt("p-2", "b", -200, 0), (355, 510), (122, 510), d.pt("s-val", "t")], "mgmt", speed=70, static=True)
    d.flow("onpool", [d.pt("pool", "t"), (290, 830), (122, 830), d.pt("s-val", "b", 0, 0)], "mgmt", speed=50)
    d.flow("tostate", [d.pt("s-apply", "b"), (982, 760), (860, 760), d.pt("state", "t")], "mgmt", speed=60)
    d.flow("toazure", [d.pt("s-apply", "r"), (1150, 617), (1150, 280), d.pt("t-2", "l")], "mgmt", speed=70)
    d.flow("toazure2", [d.pt("s-apply", "r", 0, 10), (1155, 627), (1155, 600), d.pt("t-5", "l")], "mgmt", speed=70)
    steps = [
        {"title": "Change by pull request", "text": "Five repositories; PRs into develop and main need the CI and layer pipeline to pass (branch policies).", "focus": ["dev", "repos"], "flows": ["push"]},
        {"title": "Pipelines", "text": "Path filters start the right pipeline: platform, vending, identity, gateway; drift runs nightly.", "focus": ["pipes"], "flows": ["trig", "trig2"]},
        {"title": "Validate, plan, guard", "text": "Validation, then a saved plan with the read-only plan identity, a protected-delete guard and a run summary.", "focus": ["s-val", "s-plan", "s-guard", "s-sum"], "flows": ["sf0", "sf1", "sf2"]},
        {"title": "Approve and apply", "text": "Prod waits for approval on the environment; the apply identity applies exactly the saved plan.", "focus": ["s-appr", "s-apply"], "flows": ["sf3", "sf4", "toazure", "toazure2"]},
        {"title": "State and agents", "text": "Jobs run on the Managed DevOps Pool; state lives in one Entra-only storage account per layer.", "focus": ["mdp", "pool", "state"], "flows": ["onpool", "tostate"]},
    ]
    notes = """<ul><li>Bootstrap creates the project, repositories, service connections, variable groups, environments, pipeline definitions and authorisations for zava-platform; landing-zone pipelines are permitted on their first run.</li>
<li>Nothing has run in Azure DevOps yet; the organisation name is an owner prerequisite.</li></ul>"""
    return page("10-delivery-pipelines.html", "Delivery pipelines", "From a pull request to Azure: the five repositories, the pipelines, the plan → approve → apply flow every layer follows, the build agents and the Terraform state.",
                d, steps, boxes=("sub", "zone"), flows=("mgmt",), notes=notes,
                sources="zava-platform/pipelines, bootstrap/main.azuredevops.tf + main.pipelines.tf, zava-ai-platform/pipelines, platform ADR-0113–0121, 0130–0131.",
                status="not run yet")


def d11():
    d = D(1780, 1100)
    d.text(20, 45, "SOURCES", "t-cap")
    src = [("s-res", "monitor", "All Azure resources", "diagnostics by policy (allLogs)"), ("s-apim", "apim", "API Management", "GatewayLogs · GatewayLlmLogs"),
           ("s-appi", "appinsights", "App Insights (gateway, agents)", "traces, prompts (anonymised)"), ("s-act", "monitor", "Activity log", "every subscription"),
           ("s-entra", "entra", "Entra AuditLogs", "manual tenant diagnostic setting"), ("s-fw", "firewall", "Azure Firewall", "AZFW* resource-specific tables"),
           ("s-vm", "vm", "VMs (jumpbox)", "AMA + DCRs (change tracking, VM insights)")]
    for i, (sid, icon, label, val) in enumerate(src):
        d.node(sid, 20, 60 + i * 92, icon, label, val=val, w=250, props=[("Source", label), ("How", val)])

    d.container("pol", 300, 40, 440, 640, "plain", "Azure Policy decides where logs go", icon="policy")
    pols = [("Deploy-Diag-LogsCat (root)", "allLogs → log-mgmt for supported types"), ("apim-diag-without-llm-logs", "exemption: APIM under ai-platform"),
            ("Deploy-AIC-Diag-Apim (ai-platform)", "GatewayLogs, WebSocket, DevPortal → log-mgmt"), ("Gateway diagnostic setting", "GatewayLlmLogs only → trace workspace"),
            ("Deploy-AzActivity-Log (root)", "activity log → log-mgmt"), ("Audit-HITRUST-HIPAA (root)", "compliance view (audit)"),
            ("Deploy-MDFC-AI (ai-platform, corp-phi)", "Defender for AI services"), ("Deploy-MDFC-Config (root)", "Foundational CSPM, security contact"),
            ("Enforce-HC-Tags · Enforce-PHI-Tag", "tags on every subscription / RG / resource")]
    for i, (p, v) in enumerate(pols):
        d.row(f"pl-{i}", 315, 85 + i * 64, "policy" if "exemption" not in v else "exemption", p, val=v, w=410)

    d.container("mgmt", 760, 40, 520, 640, "sub", "sub-platform · rg-mgmt-eus2-001", icon="sub")
    d.node("law", 780, 90, "loganalytics", "log-mgmt-eus2-001", val="90 days · 1 GB/day cap (lab)", w=480,
           props=[("Retention", "90 days; 6 years (2191 d total) for audit tables"), ("Cap", "1 GB/day (platform ADR-0210)"), ("Access", "public ingestion + query until all resources join the AMPLS")])
    d.container("audit", 780, 175, 480, 200, "note", "Six-year audit tables (platform ADR-0072)", icon="lock")
    d.lines(792, 222, ["AzureActivity · AuditLogs · AKVAuditLogs · AzureDiagnostics", "ApiManagementGatewayLogs", "AZFWApplicationRule · AZFWNetworkRule", "AZFWNatRule · AZFWThreatIntel", "(+ the gateway's usage table when it exists)"], "t-val", gap=18)
    d.node("ag", 780, 390, "alert", "ag-mgmt-eus2-001 (aic-platform)", val="AMBA-minimal alerts + service health → mailboxes", w=480)
    d.node("bud", 780, 480, "budget", "Budgets + daily anomaly alerts", val="sub-platform $420 · each landing zone from its definition", w=480)
    d.node("def", 780, 570, "defender", "Defender for Cloud", val="Foundational CSPM (free) + Defender for AI on AI landing zones", w=480)

    d.container("aigw", 1300, 40, 460, 420, "sub", "sub-aigw-dev", icon="sub")
    d.node("trace", 1320, 90, "loganalytics", "log-aigw-trace-dev-eus2-001", val="30 days · anonymised LLM content", w=420,
           props=[("Holds", "GatewayLlmLogs, gateway App Insights, agent App Insights"), ("Readers", "AI-Platform-Ops; ska apply/plan via access key (Log Analytics Reader / Reader)"), ("ADR", "ai-platform 0010, 0027, 0102")])
    d.container("phi", 1320, 180, 420, 260, "warn", "PHI-safe logging (ai-platform ADR-0102)", icon="safety")
    d.lines(1332, 228, ["caller request/response bodies: never logged", "backend bodies (anonymised): ≤ 8 KB to App Insights", "LLM messages: after PII anonymisation only",
                        "LLM content never reaches the central workspace", "  (exemption + category-list policy, ADR-0124)", "live test pending: ADR-0028 in dev"], "t-small", gap=18)

    d.container("hubm", 1300, 480, 460, 200, "sub", "sub-platform · rg-hub-eus2-001", icon="sub")
    d.node("ampls", 1320, 530, "ampls", "ampls-hub-eus2-001", val="ingestion Open → PrivateOnly · query Open", sub="pep-ampls-hub-eus2-001 in snet-hub-pep", w=420,
           props=[("Members", "log-mgmt, trace workspaces, App Insights of gateway + agent LZs"), ("Plan", "switch ingestion to PrivateOnly once every resource joined (ADR-0071)")])

    d.container("people", 300, 700, 1460, 380, "plain", "Who sees what", icon="group")
    rows = [("Security-Ops", "alz Security-Operations at root: Defender, policy, central workspace"), ("Auditors", "Reader at root; read the 6-year tables"),
            ("AI-Platform-Ops", "trace workspace, gateway App Insights, usage showback"), ("FinOps-Readers", "Cost Management Reader at root; budgets and anomalies"),
            ("Platform-Owners", "action group mailboxes; drift issues in Azure Boards"), ("App-ska-Owners", "their landing zone's resources and App Insights (dev)")]
    for i, (g, v) in enumerate(rows):
        d.row(f"pp-{i}", 320 + (i % 2) * 720, 750 + (i // 2) * 56, "group", g, val=v, w=700)
    d.lines(320, 940, ["Alert path: metric/log alert → ag-mgmt-eus2-001 → shared mailboxes (owner prerequisite).", "Budget path: 50 / 80 / 100 % actual + daily anomaly → subscription owners + cost_alert_emails.",
                       "Drift path: nightly plan → Azure Boards Issue 'Drift: <layer>-<env>/<stack>'."], "t-small", gap=20)

    # flows
    d.flow("l-res", [d.pt("s-res", "r"), d.pt("pl-0", "l")], "log", speed=60)
    d.flow("l-res2", [d.pt("pl-0", "r"), (750, 105), (750, 117), d.pt("law", "l")], "log", speed=60)
    d.flow("l-apim", [d.pt("s-apim", "r"), (290, 181), (290, 245), d.pt("pl-2", "l")], "log", speed=60)
    d.flow("l-apim2", [d.pt("pl-2", "r"), (745, 245), (745, 125), d.pt("law", "l", 0, 8)], "log", speed=60)
    d.flow("l-llm", [d.pt("s-apim", "r", 0, 10), (285, 191), (285, 309), d.pt("pl-3", "l")], "log", speed=60)
    d.flow("l-llm2", [d.pt("pl-3", "r"), (740, 309), (740, 30), (1530, 30), d.pt("trace", "t")], "log", speed=70)
    d.flow("l-appi", [d.pt("s-appi", "r"), (295, 273), (295, 35), (1535, 35), d.pt("trace", "t", 5, 0)], "log", speed=70)
    d.flow("l-act", [d.pt("s-act", "r"), d.pt("pl-4", "l")], "log", speed=60)
    d.flow("l-act2", [d.pt("pl-4", "r"), (748, 373), (748, 135), d.pt("law", "l", 0, 16)], "log", speed=60)
    d.flow("l-entra", [d.pt("s-entra", "r"), (285, 457), (285, 670), (755, 670), (755, 140), d.pt("law", "l", 0, 22)], "log", speed=60)
    d.flow("l-fw", [d.pt("s-fw", "r"), (290, 549), (290, 675), (758, 675), (758, 145), d.pt("law", "l", 0, 26)], "log", speed=60)
    d.flow("l-ampls", [d.pt("ampls", "t"), d.pt("trace", "b")], "mgmt", speed=40, static=True)
    d.flow("l-alert", [d.pt("law", "b"), d.pt("ag", "t")], "log", speed=50)
    steps = [
        {"title": "Everything logs by policy", "text": "Deploy-Diag-LogsCat at the root deploys allLogs diagnostic settings to log-mgmt-eus2-001 for supported resource types.", "focus": ["s-res", "pl-0", "law"], "flows": ["l-res", "l-res2"]},
        {"title": "APIM is the exception", "text": "APIM under ai-platform is exempt from the allLogs rule; a category-list policy sends GatewayLogs (not GatewayLlmLogs) to the central workspace.", "focus": ["s-apim", "pl-1", "pl-2", "law"], "flows": ["l-apim", "l-apim2"]},
        {"title": "LLM content stays in the trace workspace", "text": "The gateway sends only GatewayLlmLogs (anonymised) to its 30-day AI trace workspace; App Insights of the gateway and agents too.", "focus": ["pl-3", "trace", "phi", "s-appi"], "flows": ["l-llm", "l-llm2", "l-appi"]},
        {"title": "Audit trail", "text": "Activity log, Entra AuditLogs and firewall logs land in tables kept for six years.", "focus": ["s-act", "s-entra", "s-fw", "audit", "law"], "flows": ["l-act", "l-act2", "l-entra", "l-fw"]},
        {"title": "Alerts, budgets, Defender", "text": "AMBA-minimal alerts and service health to an action group; budgets with anomaly alerts; Foundational CSPM and Defender for AI.", "focus": ["ag", "bud", "def"], "flows": ["l-alert"]},
        {"title": "Private monitoring", "text": "Workspaces and App Insights join the hub AMPLS; ingestion switches to PrivateOnly once everything joined.", "focus": ["ampls", "trace", "law"]},
    ]
    notes = """<ul><li>Retention: 90 days by default, six years for the audit tables, 30 days for AI traces.</li>
<li>No Sentinel in the lab (AMBA alerts only); Sentinel is in the production profile.</li></ul>"""
    return page("11-observability-security.html", "Observability and security", "Where every log goes and who can read it: diagnostics by policy, the APIM exception that keeps LLM content out of the central workspace, six-year audit tables, the AI trace workspace, AMPLS, alerts, budgets and Defender.",
                d, steps, boxes=("sub",), flows=("log", "mgmt"), notes=notes,
                sources="platform/management (variables.tf audit_tables), platform/governance (lib, main.exemptions.tf), gateway monitoring module, ai-platform ADR-0102, platform ADR-0044–0049, 0071–0072, 0124.",
                status="HIPAA (synthetic)")


def d12():
    d = D(1780, 1100)
    d.text(20, 40, "FIRST BUILD — EACH STEP NEEDS THE OWNER'S GO-AHEAD (runbook-lab-lifecycle.md)", "t-cap")
    order = [("b1", "devops", "bootstrap ph.1", "local · state, ids, ADO, pool"), ("b2", "entra", "identity", "groups + apps"), ("b3", "mg", "governance", "canary → prod"),
             ("b4", "loganalytics", "management", "log-mgmt, alerts"), ("b5", "vnet", "connectivity", "hub, FW, DNS, AMPLS"), ("b6", "entra", "audit export", "manual setting"),
             ("b7", "sub", "vending", "adopt 6 subscriptions"), ("b8", "lock", "bootstrap ph.2", "peering, private state"), ("b9", "approval", "assignments", "admin-run roles"),
             ("b10", "apim", "gateway dev", "6 stacks · 30–45 min"), ("b11", "agent", "ska dev", "agent LZ instance"), ("b12", "apim", "prod (optional)", "gateway + ska prod")]
    for i, (bid, icon, label, val) in enumerate(order):
        d.node(bid, 20 + i * 146, 55, icon, f"{i + 1}. {label}", val=val, w=138, h=74)
    d.flow("build", [d.pt("b1", "b", 0, 10)] + [(d.pt(b[0], "b")[0], 145) for b in order] + [(d.pt("b12", "b")[0], 139)], "mgmt", speed=120)

    d.container("keep", 20, 175, 860, 430, "vnet", "Stays deployed (foundations) ≈ $1.50–2 a day", icon="approval",
                props=[("Why", "cheap, slow to rebuild, and other layers look them up by name")])
    keep = [("Management groups, policy, roles, exemptions", "free"), ("Entra groups and app registrations", "free"), ("Vending: subscriptions, spokes, peering, budgets, identities, ADO", "VNets free · peering per GB"),
            ("State accounts and pipeline identities", "cents"), ("Managed DevOps Pool + Dev Center", "billed only while jobs run"), ("log-mgmt-eus2-001 (1 GB/day cap)", "ingestion only"),
            ("Hub VNet, subnets, route tables", "free"), ("Private DNS zones (~60)", "≈ $30/mo"), ("AMPLS + its private endpoint", "≈ $7/mo"), ("AVNM IPAM", "≈ $0.20 per IP per month")]
    for i, (k, v) in enumerate(keep):
        d.row(f"k{i}", 35 + (i % 2) * 422, 225 + (i // 2) * 72, "approval", k, val=v, w=410)
    d.container("down", 900, 175, 860, 430, "warn", "Torn down after the session (same day)", icon="clock",
                props=[("Order", "agent LZs (prod, dev) → gateway contracts → onboarding → gateway-config → platform → network → hub switches off")])
    down = [("1. Agent landing zones (ska prod, dev)", "pipeline action: destroy"), ("2. Gateway contracts → onboarding → config", "reverse stack order"),
            ("3. Gateway platform → network", "APIM, Foundry purged on destroy"), ("4. Hub: enable_firewall = false", "PR to main → platform pipeline"),
            ("5. Hub: enable_dns_resolver = false", "same PR"), ("Bastion and jumpbox", "already off by default")]
    for i, (k, v) in enumerate(down):
        d.row(f"dn{i}", 915, 225 + i * 60, "clock", k, val=v, w=830)
    d.lines(915, 600 - 22, ["Rebuild: switches back on → gateway → agent LZs. Same names: APIM/Foundry purged, Key Vaults and workspaces recovered."], "t-small")

    # cost bars
    d.container("cost", 20, 625, 1100, 455, "plain", "What it costs while running (list prices, USD)", icon="cost")
    mx = max(t[1] for t in TOTALS)
    for i, (label, mo, day, note) in enumerate(TOTALS):
        y = 680 + i * 62
        w = 560 * mo / mx
        d.text(35, y + 4, label, "t-label", weight="600")
        d.text(35, y + 20, note, "t-small")
        cls = "c-snet" if "Foundations" in label else "c-warn" if "prod" in label.lower() else "c-note"
        d.raw(f'<g data-id="bar{i}" data-title="{label}" data-kind="Cost" data-props=\'[["Per month if left on", "${mo}"], ["Per day", "${day}"], ["Includes", "{note}"]]\'>'
              f'<rect class="{cls}" x="420" y="{y - 10}" width="{w:.1f}" height="26" rx="3"/></g>', "back")
        d.text(430 + w, y + 8, f"≈ ${mo}/mo · ${day}/day", "t-val")
    d.text(35, 1060, "Everything on ≈ $75/day; dev only (hub + gateway dev + ska dev) ≈ $36/day. Model calls are pay per token on top.", "t-small")

    d.container("credit", 1140, 625, 620, 455, "sub", "sub-platform free-trial credit", icon="budget",
                props=[("Credit", "$200, 30 days"), ("Burn with hub on", "≈ $19/day → ≈ 10 days"), ("After", "subscription disabled until upgraded to pay-as-you-go")])
    d.raw('<rect class="c-plain" x="1160" y="690" width="580" height="30" rx="4"/>', "front")
    d.raw('<rect x="1160" y="690" width="58" height="30" rx="4" fill="#107c10" opacity=".75"/>', "front")
    d.text(1160, 740, "$200 credit · one lab day with the hub on uses ≈ $19 (≈ 10 %)", "t-val")
    d.lines(1160, 775, ["Only sub-platform spends the credit. sub-aigw-*, sub-ska-*,", "sub-portal and sub-canary bill the Customer Agreement directly", "from the first hour.", "",
                        "When the credit is spent or 30 days pass, Azure disables", "sub-platform until it is upgraded to pay-as-you-go:", "state, pipeline identities, the agent pool and the hub", "live there — upgrade before relying on a rebuild.", "",
                        "Owner's decision (OD-50, platform ADR-0122): build", "everything, learn it, tear down the cost layers the", "same day, rebuild on demand."], "t-small", gap=19)
    d.flow("burn", [(1160, 705), (1740, 705)], "egress", speed=50)
    steps = [
        {"title": "Build order", "text": "Bootstrap → identity → platform (governance, management, connectivity) → vending → phase 2 → assignments → gateway → agent landing zones.", "focus": [b[0] for b in order], "flows": ["build"]},
        {"title": "What stays", "text": "Foundations cost about $1.50–2 a day and are what everything else looks up by name.", "focus": ["keep"] + [f"k{i}" for i in range(len(keep))]},
        {"title": "What goes", "text": "The agent landing zones and the gateway are destroyed; the hub's firewall and resolver are switched off, not destroyed.", "focus": ["down"] + [f"dn{i}" for i in range(len(down))]},
        {"title": "Cost", "text": "Hub ≈ $19/day, gateway dev ≈ $10, prod ≈ $32, each agent landing zone ≈ $6.50.", "focus": ["cost"] + [f"bar{i}" for i in range(len(TOTALS))]},
        {"title": "Trial credit", "text": "About ten lab days of hub on the $200 credit; upgrade sub-platform before it runs out.", "focus": ["credit"], "flows": ["burn"]},
    ]
    notes = """<ul><li>Runbook: <code>zava-platform/docs/runbook-lab-lifecycle.md</code>; decision: platform ADR-0122.</li>
<li>APIM Developer takes 30–45 minutes to create; everything else minutes.</li></ul>"""
    return page("12-lab-lifecycle-cost.html", "Lab lifecycle and cost", "How the lab is built, what is torn down after a session and what stays, what each part costs per day, and how far the free-trial credit goes.",
                d, steps, boxes=("vnet", "sub"), flows=("mgmt", "egress"), notes=notes,
                sources="zava-platform/docs/runbook-lab-lifecycle.md, platform ADR-0122, Azure retail prices (East US 2), gateway README, ai-platform ADR-0156.",
                status="≈ $75/day all on")
