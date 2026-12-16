"""Pages 06 identity & access, 07 agent landing zone, 09 delivery pipelines (diagram pages)."""
import html
import re

from lib import D, page
from kit import pg, adr, term, test_link, cmd, table, labprod, talk, pill, figure
import data as X
from data import SFX

E = html.escape
# The offline pipeline check of aiplz-platform (files, template references, errors), from data.CODE_CHECKS.
PIPE_CHECK = re.search(r"\d+ pipeline files, \d+ template references, \d+ errors", X.CODE_CHECKS[0][3]).group(0)


def c(s):
    return f"<code>{E(s)}</code>"


def _scope(d, sid, x, y, w, kind, title, lines, props=None):
    """A scope box with grant lines (t-val, 16 px apart). Returns the y under it."""
    h = 34 + 16 * len(lines)
    d.container(sid, x, y, w, h, kind, title, props=props or [("Grants", " | ".join(lines))])
    d.lines(x + 12, y + 40, lines, "t-val", gap=16)
    return y + h


# not in data.py yet: Azure rights of the persona groups, from aiplz-platform/bootstrap/rbac-personas.tf (people read, pipelines write).
PERSONA_AZURE = {
    "grp-aiplz-platform-engineers": "Reader on sub-platform (bootstrap is the one exception: run once from your laptop with your own rights)",
    "grp-aiplz-gateway-operators": "Reader on rg-aiplz-gw-<env>-eus2 (the APIM)",
    "grp-agent-sta-devs": "Reader on rg-agent-sta-<env>-eus2 and rg-agent-sta-shared-eus2",
    "grp-aiplz-security": "Reader on sub-platform · Log Analytics Reader on rg-aiplz-mon-<env>-eus2 (log-aiplz-<env>-eus2)",
    "grp-aiplz-finops": "Cost Management Reader on sub-platform · reads the showback workbook",
}
# The gateway's private address: an IP of its private endpoint in hub snet-pe, new at every lab-up.
GW_SNET = {e: X.NET[e]["hub"]["subnets"][1][1] for e in ("dev", "prod")}
GW_IP = {e: f"an IP in {GW_SNET[e]}" for e in ("dev", "prod")}
# not in data.py yet: which prod environments each group approves (derived from data.ADO_ENVS approver text).
PERSONA_APPROVES = {
    "grp-aiplz-platform-engineers": "aiplz-platform-prod, agent-staff-assistant-prod",
    "grp-aiplz-gateway-operators": "aiplz-gateway-config-prod",
    "grp-agent-sta-devs": "agent-staff-assistant-prod (the workload team)",
    "grp-aiplz-security": "aiplz-platform-prod, aiplz-gateway-config-prod",
    "grp-aiplz-finops": "—",
}
# The twelve pipeline identities (data.PIPELINE_IDS ends with a row "(all twelve)" for the right they share).
PIDS = [p for p in X.PIPELINE_IDS if not p[0].startswith("(")]
PIDS_ALL = [p for p in X.PIPELINE_IDS if p[0].startswith("(")]
POL = {p[1]: p for p in X.POLICY}
# not in data.py yet: excerpts of the code, release v1.0.0 (each kept line verbatim; … marks lines left out).
PLAN_ROLE_HCL = """\
resource "azurerm_role_definition" "plan_reader" {
  name        = "aiplz Terraform Plan Reader"
  …
    actions = [
      "*/read",
      "Microsoft.ApiManagement/service/*/listSecrets/action",
      "Microsoft.ApiManagement/service/namedValues/listValue/action",
      "Microsoft.OperationalInsights/workspaces/sharedKeys/action",
      "Microsoft.App/containerApps/listSecrets/action",
      "Microsoft.App/jobs/listSecrets/action",
      "Microsoft.CognitiveServices/accounts/listKeys/action",
      "Microsoft.Web/sites/config/list/action",
      "Microsoft.Storage/storageAccounts/listKeys/action",
      "Microsoft.EventHub/namespaces/authorizationRules/listKeys/action",
    ]"""
DELEGATION_HCL = """\
  delegable_roles = {
    platform = [
      "api_management_service_contributor",
      "azure_event_hubs_data_receiver",
      "azure_event_hubs_data_sender",
      "cognitive_services_openai_user",
      "cognitive_services_user",
      "deid_realtime_data_user",
      "monitoring_metrics_publisher",
      "network_contributor",
      "private_dns_zone_contributor",
      "storage_blob_data_owner",
    ]
    agent = [
      "acr_pull",
      "cosmos_db_operator",
      "network_contributor",
      "search_index_data_contributor",
      "search_service_contributor",
      "storage_blob_data_contributor",
    ]
    agent_monitoring = ["monitoring_metrics_publisher"]
    gwcfg_workload   = ["key_vault_secrets_user"]
  }
  …
       (
        !(ActionMatches{'Microsoft.Authorization/roleAssignments/write'})
       )
       OR
       (
        @Request[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${join(", ", [for r in roles : local.role_definition_ids[r]])}}
       )"""
AUDIENCE_XML = """\
    <validate-azure-ad-token tenant-id="{{aiplz-tenant-id}}" header-name="Authorization" failed-validation-httpcode="401" failed-validation-error-message="A valid Entra token for this gateway is required." output-token-variable-name="aiplz-jwt">
        <audiences>
            <audience>{{aiplz-gateway-app-client-id}}</audience>
            <audience>{{aiplz-gateway-audience}}</audience>
        </audiences>
    </validate-azure-ad-token>"""
TOKEN_PY = """\
def create_credential(client_id: str) -> ManagedIdentityCredential:
    \"\"\"The app's user-assigned identity (selected by client ID: the job carries two identities). Closed on shutdown.\"\"\"
    return ManagedIdentityCredential(client_id=client_id)


def build_token_provider(credential: TokenCredential, audience: str) -> TokenProvider:
    \"\"\"An async callable returning a bearer token for the gateway audience (cached and refreshed by azure-identity).\"\"\"
    sync_provider = get_bearer_token_provider(credential, scope_for(audience))"""
SCOPE_PY = """\
def scope_for(audience: str) -> str:
    \"\"\"Return the `.default` scope for an audience (api://app-aigw-dev -> api://app-aigw-dev/.default).\"\"\"
    return f"{audience.rstrip('/').removesuffix('/.default')}/.default\""""
# not in data.py yet: who may write and who may read a gateway key (ADR-053), excerpts of aiplz-platform/bootstrap/
# rbac-gateway-keys.tf and aiplz-gateway-config/modules/app-onboarding/gateway-key.tf (each kept line verbatim).
GWKEY_ROLES_HCL = """\
resource "azurerm_role_definition" "gateway_key_writer" {
  name        = "aiplz Gateway Key Writer"
  …
    actions = [
      "Microsoft.KeyVault/vaults/read",
      "Microsoft.KeyVault/vaults/secrets/read",
      "Microsoft.KeyVault/vaults/secrets/write",
      "Microsoft.CognitiveServices/accounts/read",
      "Microsoft.CognitiveServices/accounts/projects/read",
      "Microsoft.CognitiveServices/accounts/projects/connections/read",
      "Microsoft.CognitiveServices/accounts/projects/connections/write",
      "Microsoft.CognitiveServices/accounts/projects/connections/delete",
    ]
  …
resource "azurerm_role_definition" "deleted_key_vault_reader" {
  name        = "aiplz Deleted Key Vault Reader"
  …
    actions     = ["Microsoft.KeyVault/locations/deletedVaults/read"]"""
KEY_READER_HCL = """\
# Each caller reads its own app's key and nothing else (the secret's scope). Assigned after the secret exists.
resource "azurerm_role_assignment" "key_reader" {
  for_each = var.app.kind == "app" ? { for c in var.app.callers : c.object_id => c } : {}

  scope                            = local.key_secret_id
  role_definition_name             = "Key Vault Secrets User"
  principal_id                     = each.key
  …"""


def _fig_two_credentials():
    """Badge and door code (ADR-053): the token says who calls, the gateway key which door is theirs; both, same caller."""
    d = D(1240, 250)
    d.text(20, 24, "Two credentials, one caller · the staff badge and the door code", "t-cap")
    d.node("k-tok", 20, 44, "entra", "Entra token = the staff badge", val="who you are: its object ID is onboarded",
           sub="from the agent's managed identity", w=330, h=74,
           props=[("Header", "Authorization: Bearer <token>"), ("Audience", "api://app-aigw-<env>"), ("Checked", "policy steps 1 and 2")])
    d.node("k-key", 20, 150, "keyvault", "Gateway key = the door code", val="which door is yours: one product, one entrance",
           sub="read from Key Vault with the same identity", w=330, h=74,
           props=[("Header", "api-key (also accepted as query parameter api-key)"), ("Kind", "APIM subscription key of aiplz-<app>"),
                  ("Checked", "by APIM itself, before any policy; then bound to the token's caller")])
    d.node("k-gw", 440, 97, "apim", "The gateway (the guard)", val="opens only when both are valid", sub="and belong to the same onboarded caller",
           w=300, h=74, props=[("Order", "key → token → caller registry → key binding → limits, PII step, content safety")])
    d.flow("k-f0", [(350, 81), (440, 128)], "id", speed=40, curve=True, props=[("Carries", "the token")])
    d.flow("k-f1", [(350, 187), (440, 142)], "data", speed=40, curve=True, props=[("Carries", "the gateway key")])
    d.lines(780, 70, ["token + key of the same caller → 200",
                      "key, no token → 401 unauthorized (T3)",
                      "token, no key → 401 subscription_key_missing (T14)",
                      "probe's token + the agent's key → 403 caller_not_onboarded (T4)",
                      "one app's token + another app's key → 403",
                      "   subscription_mismatch (checked offline only)"], "t-label", gap=22)
    return figure(d, "Every call needs the caller's token and its own gateway key; a key alone, a token alone or a borrowed key is "
                     "refused (ADR-053).")


# =============================================================================================== 06
def p06():
    d = D(1780, 1460)
    sfx = SFX
    KV = f"kvagentsta<env>{sfx}"   # the landing zone's Key Vault (data.RES[env]["key_vault"], ADR-053)
    HB = 1420                      # height of the two tall columns (tenant, subscription)
    # Service connections / pipeline identities: the platform project's four rows, then agent-sta's two (ADR-047).
    ROW_Y = [180, 220, 260, 300, 380, 420]
    DY = 48   # offset of everything below the identity rows (left and middle columns): room for the second project box
    prj = {p_["name"]: p_ for p_ in X.ADO["projects"]}
    pp, pa = prj[X.ADO["project"]], prj[X.ADO["agent_project"]]
    # ------------------------------------------------------------------ Azure DevOps (left, band 1)
    d.container("ado", 20, 25, 420, 535, "plain", f"Azure DevOps · {X.ADO['org']}", icon="devops",
                val=f"projects {X.ADO['project']} and {X.ADO['agent_project']} · hosted agents",
                props=[("Organisation", X.ADO["org"]),
                       ("Projects", "; ".join(f"{p_['name']}: {p_['team']}, {p_['connections']} connections" for p_ in X.ADO["projects"])
                        + " (ADR-047)"),
                       ("Agents", X.ADO["agents"]),
                       ("Service connections", "12: one per repo, environment (dev, prod) and role (plan, apply), each in its repo's project"),
                       ("Secrets stored", "none: every connection uses workload identity federation"),
                       ("Job identity across projects", f"{X.ADO['build_identity']}: a Reader of {X.ADO['project']}")])
    d.node("o-job", 40, 75, "pipeline", "Pipeline job — e.g. a plan stage", val="runs on a Microsoft-hosted agent", w=380,
           props=[("What", "any stage of a CI or CD pipeline"), ("Agent", X.ADO["agents"]), ("Limits", "1 parallel job · 60 min per job"),
                  ("Signs in with", "AzureCLI@2 and the connection's name (templates/steps/azure-cli.yml)")])
    d.container("prj-p6", 30, 150, 400, 190, "zone", f"Project {pp['name']} · {pp['connections']} connections",
                props=[("Project", f"{pp['name']} ({pp['team']})"), ("Connections", "aiplz-platform and aiplz-gateway-config: plan + apply × dev, prod"),
                       ("Secrets", "none: workload identity federation")])
    d.container("prj-a6", 30, 348, 400, 112, "zone", f"Project {pa['name']} · {pa['connections']} connections",
                props=[("Project", f"{pa['name']} ({pa['team']}), {pa['how']}"), ("Connections", "agent-staff-assistant: plan + apply × dev, prod"),
                       ("Federated credential subject", f"sc://{X.ADO['org']}/{pa['name']}/<connection>: names the project")])
    for i, (ident, sc, rights) in enumerate(PIDS):
        plan = "-plan" in sc
        d.row(f"sc-{i}", 40, ROW_Y[i], "lock", sc,
              val="plan stages and CI · read-only" if plan else "apply stages · prod only after approval", w=380,
              props=[("Type", "Azure Resource Manager · workload identity federation (managed identity)"),
                     ("Signs in as", ident), ("Role", "plan (read-only)" if plan else "apply (write)"), ("Secret", "none")]
              + [("Project", X.PROJECT_OF[sc.split("sc-", 1)[1].rsplit("-", 2)[0]])]
              + ([] if plan else [("Prod connection", "branch control: works only for runs of main, with every repository of the run on a protected branch (ADR-028, ADR-054)")]))
    d.node("o-tok", 40, 426 + DY, "devops", "Azure DevOps OIDC token", val="short-lived, signed by Azure DevOps",
           sub="its subject names this service connection", w=380, h=74,
           props=[("Issued to", "the running job, for one service connection"), ("Audience", "api://AzureADTokenExchange"),
                  ("Issuer, subject", "shown on the service connection page; the bootstrap copies them into the federated credential"),
                  ("Stored", "nowhere: requested at run time")])

    # ------------------------------------------------------------------ Entra tenant (middle)
    d.container("tenant", 460, 25, 560, HB, "tenant", "Microsoft Entra ID — the lab's tenant", icon="entra",
                val="Entra ID Free · Security Defaults · contoso.com",
                props=[("Tenant ID", X.TENANT["id"]), ("Licence", X.TENANT["licence"]), ("Domain", X.TENANT["domain"]),
                       ("Not on Free", "Conditional Access, PIM, access packages, access reviews")])
    d.text(475, 170, "PIPELINE IDENTITIES · ONE PER REPO, ENV, ROLE", "t-cap")
    for i, (ident, sc, rights) in enumerate(PIDS):
        plan = "-plan" in sc
        d.row(f"pid-{i}", 475, ROW_Y[i], "uami", ident, val=f"federated with {sc} · {'read-only' if plan else 'write'}", w=530,
              props=[("Kind", f"user-assigned managed identity in {X.SHARED['rg_cicd']}"),
                     ("Federated credential", f"issuer Azure DevOps · subject = {sc} · audience api://AzureADTokenExchange"),
                     ("Rights", rights)] + [("And", f"{a[2]}") for a in PIDS_ALL] + [("Secret", "none")])
    d.text(475, 362, f"agent-sta's two: subject sc://{X.ADO['org']}/{pa['name']}/<connection>", "t-small")
    d.node("o-x", 475, 426 + DY, "entra", "Entra token exchange", val="checks issuer, subject, audience against the federated credential",
           sub="then returns an access token for that managed identity (ARM, Blob storage)", w=530, h=74,
           props=[("Endpoint", "Microsoft Entra token endpoint of the lab's tenant"), ("Input", "the Azure DevOps OIDC token as a client assertion"),
                  ("Output", "access token for the managed identity"), ("Secret", "none on either side")])
    d.text(475, 580 + DY, "APP REGISTRATIONS · AUDIENCES ONLY", "t-cap")
    for i, (app, aud, note) in enumerate(X.ENTRA_APPS):
        env = app.split("-")[-1]
        d.row(f"a-{env}", 475, 590 + DY + 40 * i, "app", app, val=f"api://{app} · v2 tokens: aud = client ID · no secrets", w=530,
              props=[("Purpose", aud), ("Notes", note), ("Owner", f"id-aiplz-platform-apply-{env} (Graph Application.ReadWrite.OwnedBy)"),
                     ("Token version", "requested_access_token_version = 2 (modules/gateway-entra-app)"),
                     ("Gateway accepts", "its client ID (v2) or api://" + app + " (v1), ADR-027")])
    d.lines(475, 684 + DY, ["Nothing signs in as these apps: they only name the API a token is for.",
                       "Owner: id-aiplz-platform-apply-<env> (Graph Application.ReadWrite.OwnedBy)."], "t-small", gap=14)
    d.text(475, 728 + DY, "RUNTIME IDENTITIES · MANAGED, KEYLESS TOWARDS AZURE", "t-cap")
    d.row("rt-app", 475, 738 + DY, "uami", "id-agent-sta-asst-<env>-eus2 (one per container agent)",
          val="AcrPull · Metrics Publisher · allow-list · Secrets User on its own key",
          w=530, props=[("Used by", "ca-agent-sta-asst-<env> and its test job caj-agent-sta-asst-test-<env>"), ("Rights", X.RUNTIME_IDS[1][1]),
                        ("Does", X.RUNTIME_IDS[1][2]), ("Token scopes", "api://app-aigw-<env>/.default (the gateway); https://vault.azure.net (its gateway key)"),
                        ("Gateway key", f"aiplz-gateway-key-<agent> in {KV}: Key Vault Secrets User on that secret only (ADR-053)")])
    d.row("rt-apim", 475, 778 + DY, "apim", "APIM system-assigned identity (apim-aiplz-<env>-…)",
          val="Cognitive Services OpenAI User + Cognitive Services User on Foundry", w=530,
          props=[("Identity", X.RUNTIME_IDS[0][0]), ("Rights", X.RUNTIME_IDS[0][1]), ("Does", X.RUNTIME_IDS[0][2]),
                 ("Policy", "backend credentials (managed identity), step 5 of the gateway policy")])
    d.row("rt-probe", 475, 818 + DY, "uami", "id-agent-sta-probe-<env>-eus2 (user-assigned)",
          val="no roles, reads no key · never onboarded → 403 (T4)",
          w=530, props=[("Used by", "the test job only, as its second identity"), ("Rights", X.RUNTIME_IDS[2][1]),
                        ("Does", X.RUNTIME_IDS[2][2]), ("T4", "calls with its own token and the agent's gateway key: still 403 caller_not_onboarded"),
                        ("Created by", "the agent landing zone template")])
    d.text(475, 885 + DY, "PERSONA GROUPS · PEOPLE", "t-cap")
    short = {"grp-aiplz-platform-engineers": "AI platform engineer · owns aiplz-platform · approves prod",
             "grp-aiplz-gateway-operators": "Gateway operator · owns aiplz-gateway-config",
             "grp-agent-sta-devs": "Workload team · owns agent-staff-assistant · PRs to onboarding/",
             "grp-aiplz-security": "Security · required reviewer · approves prod · reads logs",
             "grp-aiplz-finops": "FinOps · Cost Management Reader + showback workbook"}
    for i, (persona, grp, who, does, rights) in enumerate(X.PERSONAS):
        d.row(f"g-{i}", 475, 895 + DY + 40 * i, "group", grp, val=short[grp], w=530,
              props=[("Persona", persona), ("Played by", who), ("Does", does), ("Repo rights", rights),
                     ("Azure (bootstrap)", PERSONA_AZURE[grp])])
    d.container("free", 475, 1110 + DY, 530, 160, "warn", "Entra ID Free: what is missing here", icon="lock",
                props=[("Licence", X.TENANT["licence"]), ("Production", "Entra ID P1/P2 (+ ID Governance): Conditional Access, PIM, access packages, access reviews")])
    d.lines(487, 1150 + DY, ["No Conditional Access: Security Defaults give MFA for everyone, no rules.",
                        "No PIM: roles are standing, so people get read roles and every change",
                        "goes through a pipeline, with an approval for prod.",
                        "No access packages or access reviews: membership is set by hand.",
                        "Production: Entra ID P1/P2 — Conditional Access, PIM, access packages."], "t-small", gap=16)

    # ------------------------------------------------------------------ app landing zone + approvals (left, bands 2-3)
    LY = 44   # the landing zone box holds one more row (its Key Vault): everything below it sits LY lower
    d.container("lz", 20, 560 + DY, 420, 290 + LY, "rg", "rg-agent-sta-<env>-eus2", icon="rg", val="agent landing zone · page 07",
                props=[("Owner", "the staff assistant workload's team (agent-staff-assistant)"), ("Created by", "aiplz-platform/bootstrap"),
                       ("Hosts", "every agent of the workload, each with its own identity (ADR-052)"),
                       ("Key Vault", f"{KV}: each container agent's gateway key, private endpoint in snet-pe (ADR-053)"), ("Details", "page 07")])
    d.node("app", 40, 610 + DY, "containerapps", "ca-agent-sta-asst-<env> (staff assistant)", val="runs as id-agent-sta-asst-<env>-eus2",
           sub="internal Container Apps environment", w=380, h=74,
           props=[("Identity", "id-agent-sta-asst-<env>-eus2 (user-assigned, the agent's own)"),
                  ("Token", "scope api://app-aigw-<env>/.default, from the managed identity endpoint"),
                  ("Gateway key", "read at run time from GATEWAY_KEY_SECRET_URI with the same identity, kept in memory, sent as header api-key"),
                  ("Calls", X.APP["calls"])])
    d.text(40, 712 + DY, "AGENT CODE · staff_assistant/gateway.py (excerpt)", "t-cap")
    d.lines(40, 730 + DY, ["return ManagedIdentityCredential(client_id=client_id)",
                      "get_bearer_token_provider(credential, scope_for(audience))"], "t-val", gap=15)
    d.text(40, 762 + DY, "scope: GATEWAY_AUDIENCE + /.default (ADR-042)", "t-small")
    d.row("job", 40, 790 + DY, "test", "caj-agent-sta-asst-test-<env> (test job)", val="T3 key only, T14 token only → 401 · T4 → 403", w=380,
          props=[("T3", "the agent's key without a token → 401 unauthorized"),
                 ("T14", "the agent's token without its key → 401 subscription_key_missing"),
                 ("T4", "the probe identity's token with the agent's key → 403 caller_not_onboarded"),
                 ("Gateway key", "read once from Key Vault with the agent's identity; never in the job's report"),
                 ("Runs", "inside the landing zone VNet, started by the smoke stage of agent-staff-assistant-cd and agent-staff-assistant-up"),
                 ("Identities", "the agent's id-agent-sta-asst-<env>-eus2 and the landing zone's id-agent-sta-probe-<env>-eus2")])
    d.row("kv6", 40, 832 + DY, "keyvault", f"{KV} (the landing zone's Key Vault)", val="aiplz-gateway-key-<agent> · read by that agent only",
          w=380, props=[("Vault", "Standard, RBAC authorisation, public network access off, firewall Deny, purge protection on"),
                        ("Holds", "one secret per container agent: its gateway key, aiplz-gateway-key-<agent>"),
                        ("Writes", "aiplz-gateway-config's onboarding state, as id-aiplz-gwcfg-apply-<env>, over the ARM management plane"),
                        ("Reads", "the agent's own identity (Key Vault Secrets User on its own secret), through the vault's private endpoint"),
                        ("Decision", "ADR-053")])
    d.container("envs", 20, 900 + DY + LY, 420, 200, "plain", "Prod applies wait for an approval", icon="approval", val="Azure DevOps environments",
                props=[("Dev", "aiplz-platform-dev, aiplz-gateway-config-dev, agent-staff-assistant-dev: no approval"),
                       ("Asked", "only when a prod plan has changes (ADR-033)"),
                       ("Teardown", "lab-down and agent-staff-assistant-down use plain jobs: no environment, no approval (ADR-028)"),
                       ("Projects", f"the agent's environments live in {X.ADO['agent_project']}, the others in {X.ADO['project']} (ADR-047)")])
    prods = [e for e in X.ADO_ENVS if e[0].endswith("-prod")]
    for i, (env, who) in enumerate(prods):
        d.row(f"e-{i}", 40, 950 + DY + LY + 40 * i, "approval", env, val=who, w=380,
              props=[("Environment", env), ("Project", X.PROJECT_OF[env]), ("Approvers", who),
                     ("Gate for", "the apply stage that uses the prod apply connection")])
    d.text(40, 1085 + DY + LY, "dev environments: no approval · plan stages never write", "t-small")

    # ------------------------------------------------------------------ Azure side (right)
    d.container("sub", 1040, 25, 720, HB, "sub", "sub-platform · Free Trial · East US 2", icon="sub",
                val="RBAC scopes: who may change what (<env> = dev | prod)",
                props=[("Subscription ID", X.SUB["id"]), ("Offer", X.SUB["offer"]),
                       ("Source", "aiplz-platform/bootstrap/rbac.tf, rbac-plan-role.tf, rbac-gateway-keys.tf, rbac-gateway-recovery.tf, rbac-personas.tf; the stacks, "
                                  "the template and the onboarding states")])
    d.node("arm", 1060, 75, "monitor", "Azure Resource Manager (management.azure.com)",
           val="accepts the token, then RBAC at the target scope decides", w=680,
           props=[("Reached by", "Microsoft-hosted agents over the public management API (ADR-010)"), ("Decides", "role assignments at the target scope")])
    d.text(1060, 162, "ROLE ASSIGNMENTS BY SCOPE", "t-cap")
    y = _scope(d, "s-sub", 1060, 172, 680, "sub", "sub-platform — the whole subscription",
               ["Reader → id-aiplz-platform-plan, id-aiplz-gwcfg-plan, id-aiplz-gwcfg-apply (each <env>)",
                "Resource Policy Contributor, Cost Management Contributor → id-aiplz-platform-apply-prod",
                "aiplz Deleted Key Vault Reader (custom) → id-agent-sta-apply-<env>: a rebuild recovers the vault",
                "aiplz Deleted API Management Reader (custom) → id-aiplz-platform-apply-<env>: lab-up recovers the gateway"],
               props=[("Reader", "id-aiplz-platform-plan-<env>, id-aiplz-gwcfg-plan-<env>, id-aiplz-gwcfg-apply-<env>"),
                      ("Governance", "id-aiplz-platform-apply-prod: Resource Policy Contributor + Cost Management Contributor (the governance stack)"),
                      ("Deleted vaults", "aiplz Deleted Key Vault Reader → id-agent-sta-apply-<env>: azurerm finds the landing zone's soft-deleted "
                                         "Key Vault and recovers it on a rebuild (only the subscription can scope deleted vaults, ADR-053)"),
                      ("Deleted gateways", "aiplz Deleted API Management Reader → id-aiplz-platform-apply-<env>: azurerm finds the gateway "
                                           "lab-down deleted (soft-deleted for 48 hours) and recovers it at lab-up (ADR-035)"),
                      ("Custom roles defined here", "aiplz Terraform Plan Reader, aiplz Gateway Key Writer, aiplz Deleted Key Vault Reader, "
                                                    "aiplz Deleted API Management Reader "
                                                    "(assignable at the subscription)"),
                      ("People", "Reader → grp-aiplz-platform-engineers, grp-aiplz-security; Cost Management Reader → grp-aiplz-finops")])
    y = _scope(d, "s-plat", 1060, y + 10, 680, "rg", "Platform RGs: rg-aiplz-net / -mon / -ai / -gw-<env>-eus2",
               ["Contributor + RBAC Administrator (ABAC: 10 roles) → id-aiplz-platform-apply-<env>",
                "aiplz Terraform Plan Reader (custom) → id-aiplz-platform-plan-<env>",
                "rg-aiplz-net only: Reader → all 12 identities, to read the lab-state tag"],
               props=[("Apply", "Contributor + Role Based Access Control Administrator, conditioned to 10 roles (ADR-030)"),
                      ("Plan", "aiplz Terraform Plan Reader: */read + the list-secret actions Terraform's refresh calls"),
                      ("lab-state", "Reader on rg-aiplz-net-<env>-eus2 for every pipeline identity (ADR-029)"),
                      ("Also", "aiplz Terraform Plan Reader on rg-aiplz-gw-<env>-eus2 → id-aiplz-gwcfg-plan-<env>")])
    y = _scope(d, "s-hub", 1060, y + 10, 680, "vnet", "vnet-aiplz-hub-<env>-eus2 and the hub's private DNS zones",
               ["Network Contributor on the VNet → id-aiplz-gwcfg-apply-<env> (network stack)",
                "Private DNS Zone Contributor on the gateway zone and privatelink.vaultcore.azure.net → the same"],
               props=[("Network Contributor", "the hub VNet: the landing-zone attachments' peerings"),
                      ("Private DNS Zone Contributor", "privatelink.azure-api.net and privatelink.vaultcore.azure.net: each attachment links "
                                                       "both zones to its landing zone's VNet and writes the Key Vault's record (ADR-053)"),
                      ("Granted by", "the platform's network stack")])
    y = _scope(d, "s-app", 1060, y + 10, 680, "rg", "rg-agent-sta-<env>-eus2 — the agent landing zone",
               ["Contributor + RBAC Admin (ABAC: AcrPull, Network Contributor, store roles) → id-agent-sta-apply-<env>",
                "Reader + aiplz Terraform Plan Reader → id-agent-sta-plan-<env>",
                "Network Contributor on its VNet → id-aiplz-gwcfg-apply-<env> (granted by the template)",
                "aiplz Gateway Key Writer + RBAC Admin (ABAC: Key Vault Secrets User) → id-aiplz-gwcfg-apply-<env>"],
               props=[("Apply", "Contributor + RBAC Administrator conditioned to AcrPull and Network Contributor (plus the Foundry standard setup's store roles, never a Cognitive Services role, ADR-050, ADR-026)"),
                      ("Plan", "Reader + aiplz Terraform Plan Reader"), ("Template grants", "Network Contributor on the VNet → id-aiplz-gwcfg-apply-<env>"),
                      ("Gateway keys", "aiplz Gateway Key Writer (custom: Key Vault secrets read/write, Foundry project connections) and RBAC "
                                       "Administrator conditioned to Key Vault Secrets User → id-aiplz-gwcfg-apply-<env>, from the bootstrap, "
                                       "never from the template (ADR-053)"),
                      ("Created by", "aiplz-platform/bootstrap, so the workload's pipeline identities can be scoped to it")])
    y = _scope(d, "s-kv", 1060, y + 10, 680, "zone", f"{KV} — its Key Vault: one gateway key per container agent",
               ["write: id-aiplz-gwcfg-apply-<env>, over the management plane (aiplz Gateway Key Writer)",
                "read: Key Vault Secrets User on aiplz-gateway-key-<agent> → that agent's identity only"],
               props=[("Vault", "Standard, RBAC authorisation, public network access off, firewall Deny with no bypass, purge protection on, "
                                "soft delete 7 days"),
                      ("Writes", "aiplz-gateway-config's onboarding state: an ARM PUT of the secret, the key in a write-only body; the key "
                                 "never enters a state, a plan or a log"),
                      ("Reads", "each container agent's own identity, its own secret only (granted by its onboarding state, under the "
                                "Key Vault Secrets User condition); the probe identity reads nothing"),
                      ("Workload team", "Contributor on the resource group: management plane only, which never returns a secret's value"),
                      ("Decision", "ADR-053")])
    y = _scope(d, "s-mon", 1060, y + 10, 680, "rg", "rg-aiplz-mon-<env>-eus2 — Log Analytics and App Insights",
               ["Reader + RBAC Administrator (ABAC: Monitoring Metrics Publisher) → id-agent-sta-apply-<env>",
                "Monitoring Metrics Publisher on App Insights → APIM identity, every agent identity"],
               props=[("Why", "App Insights keeps local authentication off: telemetry needs an Entra role (ADR-030)"),
                      ("Agent apply", "may grant only Monitoring Metrics Publisher here (condition agent_monitoring)"),
                      ("Also", "Reader → id-agent-sta-plan-<env>; Log Analytics Reader → grp-aiplz-security"),
                      ("Optional", "with usage_pipeline_enabled (off in the lab): id-aiplz-usage-<env>-eus2 gets Monitoring Metrics "
                                   "Publisher on App Insights and the usage DCR, Azure Event Hubs Data Receiver on aiplz-usage and "
                                   "Storage Blob Data Owner on its storage (monitoring stack, ADR-051)")])
    y = _scope(d, "s-acr", 1060, y + 10, 680, "rg", f"{X.SHARED['acr']} · {X.SHARED['rg_app_shared']} — ACR Basic",
               ["AcrPush + RBAC Administrator (ABAC) → id-agent-sta-apply-<env> · AcrPull → every agent identity"],
               props=[("Apply", "AcrPush + RBAC Administrator conditioned to AcrPull and Network Contributor (plus the Foundry standard setup's store roles, never a Cognitive Services role: ADR-050)"),
                      ("Agents", "AcrPull → id-agent-sta-asst-<env>-eus2, one per container agent (granted by the template)"),
                      ("Resource group", "Reader → id-agent-sta-plan-<env>, id-agent-sta-apply-<env>; grp-agent-sta-devs")])
    y = _scope(d, "s-state", 1060, y + 10, 680, "rg", f"{X.SHARED['state_sa']} · {X.SHARED['rg_state']} — Terraform state",
               ["Blob Data Reader (plan) / Contributor (apply) → each repo's identities, on its own container",
                "tfstate-bootstrap: Blob Data Contributor → you, the bootstrap operator, only"],
               props=[("Containers", ", ".join(X.SHARED["state_containers"])), ("Plan identities", "Storage Blob Data Reader on their repo's container"),
                      ("Apply identities", "Storage Blob Data Contributor on their repo's container"),
                      ("Bootstrap state", "only the person who runs the bootstrap (ADR-030)"), ("Shared keys", "off: Entra only")])
    ya = y + 10
    d.container("s-apim", 1060, ya, 680, 216, "zone", f"apim-aiplz-<env>-eus2-{sfx} — the gateway (05)", icon="apim",
                props=[("Grants", "API Management Service Contributor → id-aiplz-gwcfg-apply-<env> (gateway stack): also the agents' "
                                  "products, subscriptions and their keys (listSecrets, regeneration)"), ("Policy", "page 05")])
    d.text(1072, ya + 40, "API Management Service Contributor → id-aiplz-gwcfg-apply-<env> (products and keys too)", "t-val")
    d.row("p-key", 1080, ya + 52, "lock", "Key · APIM's own key check, before any policy",
          val="none → 401 subscription_key_missing · wrong → 401 subscription_key_invalid", w=640,
          props=[("Step", "Key"), ("Does", POL["APIM's own key check"][2]), ("Proof", "T14 (token, no key → 401 subscription_key_missing)"),
                 ("Decision", "ADR-053")])
    d.row("p-val", 1080, ya + 92, "lock", "1 · validate-azure-ad-token", val="the lab's tenant · aud = client ID or api://app-aigw-<env> · else 401",
          w=640, props=[("Policy", "validate-azure-ad-token"), ("Does", POL["validate-azure-ad-token"][2]),
                        ("Proof", "T3 (the agent's key, no token → 401 unauthorized)"), ("Decision", "ADR-027")])
    d.row("p-allow", 1080, ya + 132, "group", "2 · caller allow-list (oid) + key binding",
          val="fragment app-<app>: oid else 403 · another app's key → 403 subscription_mismatch", w=640,
          props=[("Policy", "caller allow-list"), ("Does", POL["caller allow-list"][2]),
                 ("Proof", "T4 (the probe's token with the agent's key → 403 caller_not_onboarded)"),
                 ("Decision", "ADR-008, ADR-037, ADR-038, ADR-053")])
    d.row("p-mi", 1080, ya + 172, "uami", "5 · backend credentials (managed identity)", val="the caller's key removed · APIM's own token for Cognitive Services",
          w=640, props=[("Policy", "backend credentials (managed identity)"), ("Does", POL["backend credentials (managed identity)"][2])])
    _scope(d, "s-aif", 1060, ya + 231, 680, "zone", f"aif-aiplz-<env>-eus2-{sfx} — Foundry account",
           ["Cognitive Services OpenAI User + Cognitive Services User → APIM system identity (gateway stack)"])
    yn = ya + 296
    d.container("nosec", 1060, yn, 680, 150, "note", "Secrets: none towards Azure, one gateway key per agent", icon="lock",
                props=[("Towards Azure", "no identity holds a password, client secret or key: federation and managed identities"),
                       ("Towards the gateway", "each agent's own gateway key, bound to its token (ADR-053)"),
                       ("Key Vault", f"one per agent landing zone, {KV}: private, RBAC only, holding only the gateway keys")])
    d.lines(1072, yn + 44, ["Service connection secret  → workload identity federation",
                            "Agent's token for gateway  → managed identity, no secret in its settings",
                            "Gateway key, per agent     → Key Vault, read by the agent's identity",
                            "Foundry API key in APIM    → APIM system identity",
                            "ACR admin password         → admin user off, AcrPull per agent",
                            "State storage account key  → shared keys off, Entra-only"], "t-val", gap=18)
    yp = yn + 165
    d.container("people", 1060, yp, 680, 25 + HB - 10 - yp, "plain", "People: read roles only (bootstrap/rbac-personas.tf)", icon="group",
                props=[(g, r) for g, r in PERSONA_AZURE.items()])
    d.lines(1072, yp + 40, ["grp-aiplz-platform-engineers, grp-aiplz-security → Reader on sub-platform",
                            "grp-aiplz-security → Log Analytics Reader on rg-aiplz-mon-<env>-eus2",
                            "grp-aiplz-gateway-operators → Reader on rg-aiplz-gw-<env>-eus2",
                            "grp-agent-sta-devs → Reader on rg-agent-sta-<env>-eus2 and -shared-eus2",
                            "grp-aiplz-finops → Cost Management Reader on sub-platform",
                            "Changes go through pipelines; bootstrap runs once with your own rights."], "t-val", gap=17)

    # ------------------------------------------------------------------ flows
    tok_y = 426 + DY + 37   # middle of o-tok / o-x
    d.flow("f-job-sc", [(400, 137), (400, ROW_Y[0])], "mgmt", speed=40)
    d.flow("f-sc-tok", [(40, ROW_Y[0] + 17), (25, ROW_Y[0] + 17), (25, tok_y), (40, tok_y)], "id", speed=60)
    d.flow("f-tok-x", [(420, tok_y), (475, tok_y)], "id", speed=40)
    d.flow("f-fic", [(1005, tok_y - 13), (1012, tok_y - 13), (1012, ROW_Y[0] + 17), (1005, ROW_Y[0] + 17)], "id", speed=60, both=True,
           props=[("Check", "issuer + subject + audience = the federated credential on id-aiplz-platform-plan-<env>")])
    d.flow("f-arm", [(1005, tok_y + 13), (1030, tok_y + 13), (1030, 106), (1060, 106)], "id", speed=70,
           props=[("Carries", "access token for the managed identity"), ("To", "Azure Resource Manager; Blob storage for state")])
    d.flow("f-rbac", [(1600, 137), (1600, 172)], "mgmt", speed=40)
    for i in range(6):
        y0 = ROW_Y[i] + 17
        d.flow(f"f-pair{i}", [(420, y0), (475, y0)], "id", speed=40, static=i > 0,
               props=[("Pair", f"{PIDS[i][1]} → {PIDS[i][0]}")])
    d.flow("f-app-tok", [(420, 647 + DY), (450, 647 + DY), (450, 755 + DY), (475, 755 + DY)], "id", speed=50, both=True,
           props=[("Request", "token for the scope api://app-aigw-<env>/.default from the managed identity endpoint"),
                  ("Answer", "Entra v2 access token: aud = app-aigw-<env>'s client ID, oid = the identity")])
    d.flow("f-probe", [(420, 807 + DY), (447, 807 + DY), (447, 835 + DY), (475, 835 + DY)], "id", speed=50, both=True,
           props=[("Request", "the test job asks for a token as the probe identity (T4)"), ("Answer", "a valid token whose oid is in no fragment")])
    d.flow("f-aud", [(1005, 755 + DY), (1012, 755 + DY), (1012, 607 + DY), (1005, 607 + DY)], "id", speed=40,
           props=[("Meaning", "the token's audience is the app registration app-aigw-<env> (its client ID in v2 tokens)")])
    d.flow("f-call", [(380, 610 + DY), (380, 584), (1050, 584), (1050, ya + 69), (1080, ya + 69)], "data", speed=80,
           label="HTTPS + bearer token + gateway key (private path: page 04)", lx=735, ly=579,
           props=[("From", "ca-agent-sta-asst-<env>"), ("To", "the gateway's private address"),
                  ("Headers", "Authorization: Bearer <token> · api-key: <its gateway key>")])
    d.flow("f-kv", [(40, 672 + DY), (30, 672 + DY), (30, 849 + DY), (40, 849 + DY)], "data", speed=50, both=True,
           props=[("Request", "GET GATEWAY_KEY_SECRET_URI (versionless) with the agent's token for https://vault.azure.net"),
                  ("Path", "the vault's private endpoint in the landing zone's snet-pe (page 07)"),
                  ("Answer", "the current key, kept in memory; read again after a 401 subscription_key_invalid")])
    d.flow("f-mi", [(1080, ya + 189), (1030, ya + 189), (1030, 795 + DY), (1005, 795 + DY)], "id", speed=50, both=True,
           props=[("Token", "APIM system identity → audience Cognitive Services")])
    d.flow("f-aif", [(1400, ya + 216), (1400, ya + 231)], "data", speed=40)

    # ------------------------------------------------------------------ callouts
    d.callout("c1", 475, 70, 330, 1, ["The job uses one service connection,", "e.g. sc-aiplz-platform-dev-plan"], kind="data")
    d.callout("c2", 475, 112, 330, 2, ["Azure DevOps signs a short-lived OIDC token", "for that connection; nothing is stored"], kind="data")
    d.callout("c3", 475, 70, 420, 3, ["Entra compares issuer, subject and audience with the",
                                       "federated credential on the managed identity, then",
                                       "returns an access token for that identity"], kind="data")
    d.callout("c4", 475, 70, 420, 4, ["ARM accepts the token; RBAC at the scope decides.",
                                       "Plan identities can read, apply identities can write"], kind="data")
    d.callout("c5", 475, 668 + DY, 530, 1, ["The agent asks its managed identity endpoint for a token",
                                        "for api://app-aigw-<env>/.default (no secret in its settings)"], kind="data")
    d.callout("c-key", 475, 872 + DY, 530, 2, ["Its gateway key: the door code next to the badge (ADR-053)",
                                               f"read at run time from {KV} with the agent's own identity;",
                                               "written only by gateway-config (management plane), read only by this agent"], kind="data")
    d.callout("c6", 1060, yn, 680, 3, ["The key first, checked by APIM itself: none → 401 subscription_key_missing (T14).",
                                        "Then the token: our tenant, audience app-aigw-<env>; the key without a token → 401 (T3).",
                                        "Then one app's fragment must match the oid: the probe, even with the agent's key → 403 (T4);",
                                        "and the key must be that app's own, else 403 subscription_mismatch (ADR-053)."], kind="data")
    d.callout("c7", 1060, yn, 680, 4, ["APIM drops the caller's gateway key, gets its own token (system identity,",
                                        "audience Cognitive Services) and calls Foundry with it: no key towards the models"], kind="data")

    pid_ids = [f"pid-{i}" for i in range(6)]
    sc_ids = [f"sc-{i}" for i in range(6)]
    steps = [
        {"title": "One tenant, Entra ID Free",
         "text": "Every sign-in happens in the lab's tenant (Entra ID Free, Security Defaults). People sit in five persona groups; "
                 "pipelines and workloads use managed identities; the two app registrations only name the gateway's audience.",
         "focus": ["tenant", "g-0", "g-1", "g-2", "g-3", "g-4", "a-dev", "a-prod", "rt-app", "rt-apim", "rt-probe"]},
        {"title": "A job asks for a token",
         "text": "① A pipeline job uses one service connection, e.g. sc-aiplz-platform-dev-plan. "
                 "② Azure DevOps signs a short-lived OIDC token whose subject names that connection. No secret is stored anywhere.",
         "focus": ["o-job", "sc-0", "o-tok", "c1", "c2"], "flows": ["f-job-sc", "f-sc-tok"]},
        {"title": "Entra exchanges it",
         "text": "③ The token goes to Entra as a client assertion. Entra compares issuer, subject and audience (api://AzureADTokenExchange) "
                 "with the federated credential on id-aiplz-platform-plan-<env> and returns an access token for that managed identity.",
         "focus": ["o-tok", "o-x", "pid-0", "sc-0", "c3"], "flows": ["f-tok-x", "f-fic", "f-pair0"]},
        {"title": "ARM checks RBAC",
         "text": "④ Terraform calls Azure Resource Manager (and Blob storage for its state) with that token. "
                 "What it may do is decided only by role assignments at the target scope.",
         "focus": ["o-x", "arm", "s-sub", "s-state", "c4"], "flows": ["f-arm", "f-rbac"]},
        {"title": "Plan versus apply",
         "text": "Each repo has a plan and an apply identity per environment, each trusting exactly one connection. Plan identities read: "
                 "Reader plus a custom role, aiplz Terraform Plan Reader (*/read and the list-secret actions Terraform's refresh calls). "
                 "Apply identities write in their own resource groups. A prod apply waits for its environment's approvers (ADR-030). "
                 "The agent's two connections and its environments live in its own project, agent-sta (ADR-047); their federated "
                 "credentials name that project in their subject.",
         "focus": sc_ids + pid_ids + ["prj-p6", "prj-a6", "envs", "e-0", "e-1", "e-2", "s-plat"], "flows": [f"f-pair{i}" for i in range(6)]},
        {"title": "The agent gets its own token",
         "text": "① At run time ca-agent-sta-asst-<env> asks its managed identity endpoint for a token for the scope api://app-aigw-<env>/.default. "
                 "Entra issues a v2 token for id-agent-sta-asst-<env>-eus2 whose audience is app-aigw-<env>'s client ID; nothing in the "
                 "agent's settings is a secret. Every agent of the workload has its own identity, so the gateway tells them apart (ADR-052).",
         "focus": ["lz", "app", "rt-app", "a-dev", "a-prod", "c5"], "flows": ["f-app-tok", "f-aud"]},
        {"title": "The agent's gateway key: who writes, who reads",
         "text": "② Every call also carries the agent's own gateway key, an APIM subscription key in the header api-key (ADR-053). "
                 "The token is the staff badge (who you are); the key is the door code (which door is yours). "
                 f"Only gateway-config writes the key: its apply identity holds aiplz Gateway Key Writer on the workload's resource group and "
                 f"writes the secret over the ARM management plane, which never returns a value. Only the agent reads it: Key Vault Secrets "
                 f"User on its own secret, the one role gateway-config may grant there. The agent reads it at run time from {KV} with the same "
                 "identity, through the vault's private endpoint, and keeps it in memory. The probe identity reads nothing.",
         "focus": ["lz", "app", "kv6", "rt-app", "pid-3", "s-app", "s-kv", "c-key"], "flows": ["f-kv"],
         "link": "#gateway-key", "linkText": "Two credentials on every call"},
        {"title": "The gateway checks key, token and caller",
         "text": "③ The app calls the gateway privately with its token and key. APIM checks the key first, before any policy: none → 401 "
                 "subscription_key_missing (T14), a wrong or rotated one → 401 subscription_key_invalid. Then the token: our tenant, audience = "
                 "the client ID or api://app-aigw-<env> (ADR-027); the key without a token → 401 (T3). Then one onboarded app's fragment must "
                 "match the token's oid: the probe identity, never onboarded, gets 403 even with the agent's key (T4). Last, the key binding: "
                 "the key must be that app's own, else 403 subscription_mismatch. A key alone is never enough.",
         "focus": ["app", "job", "rt-probe", "s-apim", "p-key", "p-val", "p-allow", "c6"], "flows": ["f-call", "f-probe"]},
        {"title": "APIM's own identity to Foundry",
         "text": "④ Before the model call APIM removes the caller's gateway key (header and query). The backend then carries APIM's managed "
                 "identity credentials: its system-assigned identity holds Cognitive Services OpenAI User and Cognitive Services User on the "
                 "Foundry account. No key goes towards the models.",
         "focus": ["p-mi", "rt-apim", "s-aif", "c7"], "flows": ["f-mi", "f-aif"]},
        {"title": "Who may change what",
         "text": "Each identity holds roles only where its repo works. Apply identities may grant only the roles their code needs: RBAC "
                 "Administrator with an ABAC condition — platform 10 roles; agent AcrPull and Network Contributor (plus the Foundry standard setup's store roles); on rg-aiplz-mon only "
                 "Monitoring Metrics Publisher; gateway-config, on each workload's resource group, only Key Vault Secrets User (ADR-026, "
                 "ADR-030, ADR-053). People get read roles; every change goes through a pipeline.",
         "focus": ["s-sub", "s-plat", "s-hub", "s-app", "s-kv", "s-mon", "s-acr", "s-state", "s-apim", "s-aif", "nosec", "people"],
         "flows": ["f-rbac"]},
        {"title": "Entra ID Free limits",
         "text": "Free has no Conditional Access, no PIM and no access packages. The lab compensates with read-only people and "
                 "pipeline-only changes; the hospital will use Entra ID P1/P2 for all three.",
         "focus": ["free", "tenant", "people"]},
    ]
    notes = f"""<p>No identity in this lab holds a password, client secret or key towards Azure. Pipelines use {term("workload identity federation")}
through their {term("service connection", "service connections")}; the agents and APIM use {term("managed identity", "managed identities")}; the gateway
checks the token's {term("audience")} and {term("Object ID (oid)", "object ID")} ({adr(8)}, {adr(22)}, {adr(27)}). Towards the gateway each
caller also carries one secret of its own: its {term("gateway key")}, an APIM {term("subscription key")} of its own {term("APIM product")},
bound to its token ({term("key binding")}, {adr(53)}).</p>
<ul><li>Names use <code>&lt;env&gt;</code> = dev or prod: every identity, connection and grant exists once per environment.</li>
<li>Delegation is constrained: apply identities hold RBAC Administrator only with an {term("ABAC condition")} ({adr(26)}, {adr(30)});
gateway-config's, on a workload's resource group, may grant only Key Vault Secrets User ({adr(53)}).</li>
<li>The gateway key: written only by gateway-config, over the management plane; read only by its agent's identity, from the landing
zone's {term("Key Vault")}; never in a state, a plan or a log (<a href="#gateway-key">below</a>).</li>
<li>Two Azure DevOps projects ({adr(47)}): the agent's connections and environments live in <code>{X.ADO['agent_project']}</code>. Its jobs run
as the {term("project build identity")} <i>{E(X.ADO['build_identity'])}</i>, a Reader of <code>{X.ADO['project']}</code> so they can read the
shared templates and module sources; the job scope stays limited to the project. That identity reaches Azure DevOps only, never Azure.</li>
<li>The bootstrap wires each federated credential's issuer and subject from its service connection, so nothing is copied by hand.</li></ul>
{talk("Say it as: <i>no identity holds a secret towards Azure; each agent also carries its own gateway key, bound to its token, kept in a private Key Vault and replaced every 60 days</i>.",
      "In the hospital, app callers get Entra app roles on the gateway app, assigned through access packages, instead of a hand-kept allow-list.",
      "Admins elevate with PIM and Conditional Access (P1/P2); standing write access for people is the thing auditors look for first.",
      f"Proof in this lab: {test_link('T3')} (key without token → 401), {test_link('T14')} (token without key → 401) and "
      f"{test_link('T4')} (not onboarded, even with the agent's key → 403).")}
<p>Related: {pg("05")} · {pg("09")} · {pg("11")}. <b>Next:</b> {pg("07")}.</p>"""

    # ------------------------------------------------------------------ below
    rows = []
    for ident, sc, rights in PIDS:
        plan = "-plan" in sc
        rows.append([c(ident), c(sc), pill("done" if plan else "now", "read-only" if plan else "write"), E(rights)])
    t_pid = table(["Managed identity", "Service connection (federated)", "Role", "Rights"], rows)
    deleg = table(["Apply identity", "Scope", "May assign only (ABAC condition)", "Used for"], [
        [c("id-aiplz-platform-apply-<env>"), "the four platform resource groups",
         "API Management Service Contributor, Azure Event Hubs Data Receiver, Azure Event Hubs Data Sender, Cognitive Services OpenAI "
         "User, Cognitive Services User, DeID Realtime Data User, Monitoring Metrics Publisher, Network Contributor, Private DNS Zone "
         "Contributor, Storage Blob Data Owner (10)",
         "network stack → gateway-config's apply identity on the hub VNet, the gateway zone and privatelink.vaultcore.azure.net; "
         "gateway stack → the same identity on APIM, and APIM's identity on Foundry and App Insights; only where switched on: APIM's "
         "identity on the de-identification "
         f"service ({adr(48)}) and as sender on the usage event hub, the usage function's identity on the event hub, its storage, "
         f"the DCR and App Insights ({adr(51)})"],
        [c("id-agent-sta-apply-<env>"), f"{c('rg-agent-sta-<env>-eus2')} and the registry",
         "AcrPull, Network Contributor, Cosmos DB Operator, Search Index Data Contributor, Search Service Contributor, Storage Blob "
         "Data Contributor",
         f"the template: AcrPull for each container agent's identity, Network Contributor for gateway-config on the landing zone VNet "
         f"({adr(26)}); for a Foundry agent in the standard setup, its project identity's four roles on the landing zone's own stores, never a Cognitive "
         f"Services role ({adr(50)})"],
        [c("id-agent-sta-apply-<env>"), c("rg-aiplz-mon-<env>-eus2"), "Monitoring Metrics Publisher",
         "the template (modules/agent-landing-zone/telemetry.tf): each container agent's identity sends telemetry to App Insights, which keeps "
         "local authentication off (ADR-049)"],
        [c("id-aiplz-gwcfg-apply-<env>"), f"each workload's resource group, here {c('rg-agent-sta-<env>-eus2')} (bootstrap)",
         "Key Vault Secrets User", f"each agent's onboarding state: the agent's identity reads its own gateway key secret, nothing else ({adr(53)})"],
    ])
    t_rt = table(["Identity", "Rights", "Does"], [[E(a), E(b), E(c_)] for a, b, c_ in X.RUNTIME_IDS])
    t_apps = table(["App registration", "Purpose", "Notes"], [[c(a), E(b), E(c_)] for a, b, c_ in X.ENTRA_APPS])
    t_ppl = table(["Group", "Persona", "Repos (Azure DevOps)", "Approves (prod environments)", "Azure (bootstrap)"],
                  [[c(grp), E(persona), E(rights), E(PERSONA_APPROVES[grp]), E(PERSONA_AZURE[grp])]
                   for persona, grp, who, does, rights in X.PERSONAS])
    secrets = [
        ("Pipeline → Azure", "client secret on the service connection", f"{term('workload identity federation')}: a federated credential trusts one connection ({adr(22)})"),
        ("Agent → gateway", "a key alone, kept in the agent's settings",
         f"managed identity token + {term('Object ID (oid)', 'oid')} allow-list ({adr(8)}), plus the agent's own {term('gateway key')}, bound "
         f"to that token and read at run time from its landing zone's Key Vault, never kept in its settings ({adr(53)})"),
        ("Gateway → models", "Foundry API key in an APIM named value", "APIM system identity with Cognitive Services roles: backend credentials (managed identity)"),
        ("Image pull", "ACR admin user password", f"admin user off; AcrPull for each agent identity, here id-agent-sta-asst-&lt;env&gt;-eus2 ({adr(12)})"),
        ("Terraform state", "storage account key", f"shared keys off; Entra-only, Blob Data roles per repo ({adr(11)})"),
        ("App registrations", "client secret or certificate", "none: app-aigw-&lt;env&gt; is only an audience, nothing signs in as it"),
        ("Telemetry", "—", "the App Insights connection string is an identifier, not a credential; ingestion uses Entra (local auth off)"),
        ("Key Vault", "the usual home for all of the above", f"one per agent landing zone, private and RBAC-only, holding only the agents' gateway "
         f"keys; written by gateway-config over the management plane, each key read by its agent only ({adr(53)}); production also keeps "
         "certificates and third-party keys in one"),
    ]
    t_sec = table(["Where", "The secret it would need", "What the lab uses instead"], [[E(a), E(b), c_] for a, b, c_ in secrets])
    t_key = table(["Identity", "Does with the gateway key", "Right", "Granted by"], [
        [c("id-aiplz-gwcfg-apply-<env>"), "creates the agent's product and subscription in APIM, regenerates the key, reads it during "
         "the apply (an ephemeral listSecrets, never stored)", "API Management Service Contributor on the gateway", "the platform's gateway stack"],
        [c("id-aiplz-gwcfg-apply-<env>"), "writes the secret aiplz-gateway-key-&lt;agent&gt; over the ARM management plane (or a Foundry "
         "project's connection)", "aiplz Gateway Key Writer (custom) on the workload's resource group", "the bootstrap"],
        [c("id-aiplz-gwcfg-apply-<env>"), "lets the agent read its own secret", "RBAC Administrator, conditioned to Key Vault Secrets User",
         "the bootstrap (constrained delegation)"],
        [c("id-agent-sta-asst-<env>-eus2"), "reads its own key at run time, through the vault's private endpoint",
         "Key Vault Secrets User on aiplz-gateway-key-staff-assistant only", "its onboarding state"],
        [c("id-agent-sta-probe-<env>-eus2"), "nothing", "none", "—"],
        [c("id-agent-sta-apply-<env>"), "creates the vault; never sees a value", "Contributor on the resource group (management plane only); "
         "aiplz Deleted Key Vault Reader on the subscription, so a rebuild recovers a soft-deleted vault", "the bootstrap"],
        ["people (persona groups)", "nothing: read roles show the vault, never a value", "Reader roles only", "the bootstrap"],
    ])
    comp = {r[0]: r for r in X.COMPROMISES}
    lp = labprod([
        comp["Caller authorisation"],
        comp["Secrets"],
        ("Entra licence", X.TENANT["licence"], "Entra ID P1/P2 (+ ID Governance): Conditional Access, PIM, access packages, access reviews"),
        ("People's access", "standing read roles; changes only by pipeline", "just-in-time elevation through PIM, with approval and an audit trail"),
        ("Pipeline identities", "one subscription; identities scoped to resource groups and state containers",
         "one plan/apply pair per landing-zone subscription; same federation, no secrets"),
    ])
    below = f"""<h2>Pipeline identities</h2>
<p>User-assigned managed identities in <code>{X.SHARED['rg_cicd']}</code>, each with one federated credential for one {term("service connection")}.
<code>&lt;env&gt;</code> = dev, prod (12 in all). All twelve also hold {E(PIDS_ALL[0][2]) if PIDS_ALL else ""}. Decisions: {adr(22)}, {adr(30)}.
Source: <code>aiplz-platform/bootstrap/rbac.tf</code>.</p>
{t_pid}
<p>Each connection lives in its repository's Azure DevOps project ({adr(47)}): the eight of aiplz-platform and aiplz-gateway-config in
<code>{X.ADO['project']}</code>, the agent's four in <code>{X.ADO['agent_project']}</code>. The federated credential's subject names the project
(<code>sc://{X.ADO['org']}/{X.ADO['agent_project']}/sc-agent-staff-assistant-&lt;env&gt;-&lt;plan|apply&gt;</code>), so moving a connection to
another project changes only that subject; the managed identity and its roles stay. Inside Azure DevOps, the agent project's jobs run as
the {term("project build identity")} <i>{E(X.ADO['build_identity'])}</i>: a Reader of <code>{X.ADO['project']}</code> (it reads the shared
templates, scripts and module sources and sees lab-up), with the job authorization scope still limited to its own project.</p>
<h3>The custom plan role</h3>
<p>Reader cannot refresh every resource a state holds: the azurerm provider reads some secrets during refresh. So the plan identities get
<code>*/read</code> plus exactly those list actions, on the resource groups whose state they plan (AI Citadel's pattern). A plan identity can't create
or lock a state file that doesn't exist yet, so a new state is planned from an empty local state and the apply identity creates it.</p>
{cmd(PLAN_ROLE_HCL, "aiplz-platform/bootstrap/rbac-plan-role.tf — excerpt (… marks lines left out)")}
<h3>Constrained delegation</h3>
<p>Some stacks create role assignments, and Contributor cannot. The apply identities get Role Based Access Control Administrator with an
{term("ABAC condition")}: writing or deleting a role assignment is allowed only when its role is in the list ({adr(26)}, {adr(30)}).</p>
{deleg}
{cmd(DELEGATION_HCL, "aiplz-platform/bootstrap/rbac.tf — excerpt (… marks lines left out; delete has the same clause)")}
<h2 id="gateway-key">Two credentials on every call</h2>
<p><b>The core fact.</b> Every call to the gateway, on both entrances, carries two credentials of the same onboarded caller: its Entra token
and its own {term("gateway key")} ({adr(53)}). The key is an APIM {term("subscription key")} of the caller's own {term("APIM product")}, sent in
the header <code>api-key</code>. Microsoft's guidance is that a subscription key alone is weak authentication, so the key never replaces the
token: the gateway checks that both belong to the same caller ({term("key binding")}).</p>
<p><b>Think of it as</b> a staff badge and a door code. The badge (the token) says who you are; the code (the key) says which door is yours.
The guard opens only when both are valid and belong to the same person. The identities stay keyless towards Azure: the key is only for the
gateway, and APIM removes it before it calls the models.</p>
{_fig_two_credentials()}
<h3>Who writes the key and who reads it</h3>
<p>One writer, one reader per key. gateway-config's onboarding state creates the key in APIM and writes it into the landing zone's
{term("Key Vault")} over the ARM management plane, with the value in a write-only body. Microsoft documents that the vault's firewall covers
only the data plane, and the management plane never returns a secret's value, so the key never enters a Terraform state, a plan or a pipeline
log. That this write works from a Microsoft-hosted agent on a vault with public access off is not proven on a deployment yet: confirm it on
your first build. The agent's own identity is the only reader.</p>
{t_key}
{cmd(GWKEY_ROLES_HCL, "aiplz-platform/bootstrap/rbac-gateway-keys.tf — excerpt (… marks lines left out)")}
{cmd(KEY_READER_HCL, "aiplz-gateway-config/modules/app-onboarding/gateway-key.tf — excerpt (… marks lines left out)")}
<p>The key changes every 60 days, or at once when its onboarding file raises <code>key_generation</code>; the secret's expiry is the rotation
time plus 90 days. A running agent meets a rotated key once: 401 <code>subscription_key_invalid</code>, it reads the secret again and retries.
Offboarding removes the product and the subscription; the secret cannot be deleted over the management plane, so it stays until it expires,
and it opens nothing. Rotating one now: {pg("12", "12 · Rotate a gateway key", "rotate-key")}.</p>
<h2>Runtime identities</h2>
<p>Keyless towards Azure: none of these identities holds a password or client secret. Each container agent reads one secret, its own gateway
key, and only for the gateway.</p>{t_rt}
<h2>App registrations and the token audience</h2>
<p>Only {term("audience", "audiences")}. Callers ask for the scope <code>api://app-aigw-&lt;env&gt;/.default</code>; the app registration asks for
v2 tokens, whose <code>aud</code> is its client ID. Policy step 1 on {pg("05")} accepts the client ID or the App ID URI (v1 tokens), both read
from named values the gateway stack writes ({adr(27)}).</p>{t_apps}
{cmd(AUDIENCE_XML, "aiplz-gateway-config/policies/fragments/aiplz-validate-token.xml — excerpt")}
{cmd(TOKEN_PY, "agent-staff-assistant/agents/staff-assistant/staff_assistant/gateway.py — excerpt")}
{cmd(SCOPE_PY, "agent-staff-assistant/agents/staff-assistant/staff_assistant/config.py — excerpt")}
<p>The app passes this token provider, a callable, to one Azure OpenAI client, whose HTTP client also adds the gateway key, and hands that
client to Agent Framework's chat client (<code>async_client=</code>); a credential object would ask for the Cognitive Services scope, which the
gateway refuses ({adr(42)}, {adr(53)}).</p>
<h2>Persona groups and their rights</h2>
<p>Repo rights and approvers come from {pg("02")}; the Azure column is what the bootstrap assigns (<code>bootstrap/rbac-personas.tf</code>): standing
read roles only.</p>{t_ppl}
<h2>Where secrets would be — and the one the lab keeps</h2>{t_sec}
<h2>Lab and production</h2>{lp}
<p><b>Next:</b> {pg("07")} — the agent landing zone those identities deploy and run.</p>"""
    return page("06-identity-and-access.html", "Identity & access",
                "Who signs in as whom: workload identity federation for pipelines, managed identities for the agents and the gateway, "
                "the gateway's audience, each agent's gateway key, persona groups, and the RBAC scope of every identity — with no "
                "secret towards Azure.",
                d, steps, boxes=("sub", "rg", "vnet", "zone"), flows=("id", "mgmt", "data"), notes=notes,
                learn=["How a pipeline signs in to Azure with no secret (workload identity federation, step by step)",
                       "Why each repo has a read-only plan identity and a write apply identity per environment, and the custom plan role",
                       "How apply identities can grant only a short list of roles (RBAC Administrator with an ABAC condition)",
                       "How an agent gets a token and reads its own gateway key, and how APIM checks both (key, audience, oid "
                       "allow-list, key binding)",
                       "Who may write a gateway key and who may read it: one writer, one reader per key",
                       "How APIM reaches the models with its own identity, and what Entra ID Free cannot do"],
                below=below,
                sources=f"Values: data.py (PIPELINE_IDS, RUNTIME_IDS, ENTRA_APPS, PERSONAS, ADO, ADO_ENVS, POLICY, COMPROMISES) · code: "
                        f"aiplz-platform/bootstrap (rbac.tf, rbac-plan-role.tf, rbac-gateway-keys.tf, rbac-personas.tf, federation.tf, "
                        f"devops-cross-project.tf), aiplz-platform/stacks/network, aiplz-gateway-config/modules/app-onboarding/gateway-key.tf, "
                        f"agent-staff-assistant staff_assistant/gateway.py · decisions {adr(8)}, {adr(11)}, "
                        f"{adr(22)}, {adr(26)}, {adr(27)}, {adr(30)}, {adr(47)}, {adr(53)}.")


# =============================================================================================== 07
def p07():
    HY = 44   # the template box holds one more row (the landing zone's Key Vault): the bottom band sits HY lower
    d = D(1780, 1140 + HY)
    sfx = SFX
    dev, net = X.RES["dev"], X.NET["dev"]
    KV, KV_PE = dev["key_vault"], dev["key_vault_pe"]
    DNS_KV = next(z for z in X.DNS["dev"] if z[0] == "privatelink.vaultcore.azure.net")
    # ------------------------------------------------------------------ left: Azure DevOps, shared RG, onboarding note
    d.container("ado", 20, 25, 300, 270, "plain", "Azure DevOps", icon="devops", val=f"project {X.ADO['agent_project']} (the workload's own)",
                props=[("Organisation", X.ADO["org"]), ("Project", f"{X.ADO['agent_project']}: vended by the bootstrap (workload vending, ADR-047, ADR-052)"),
                       ("Pipelines", ", ".join(X.REPOS[2]["pipelines"])), ("Agents", X.ADO["agents"])])
    d.node("repo", 40, 75, "repo", "agent-staff-assistant", val="infra/ · agents/ · tests/", w=260,
           props=[("Holds", " | ".join(X.REPOS[2]["holds"])), ("Owner", X.REPOS[2]["group"]), ("State", X.REPOS[2]["state"])])
    d.node("pipe", 40, 152, "pipeline", "agent-staff-assistant-cd", val="build · infra · deploy · test", sub="prod after approval", w=260, h=74,
           props=[("Trigger", "merge to main"), ("Does", X.PIPELINES[7][3]), ("Signs in as", "id-agent-sta-apply-<env> (page 06)"),
                  ("File", "agent-staff-assistant/pipelines/agent-staff-assistant-cd.yml"),
                  ("Also in agent-sta", "agent-staff-assistant-up (after lab-up, same stages from the env-<env> digest) and "
                                        "agent-staff-assistant-down (nightly 01:30 UTC: runtime off)")])
    d.lines(40, 250, ["runs as id-agent-sta-apply-<env>:", "Contributor + RBAC Admin (ABAC) · AcrPush"], "t-small", gap=14)
    d.container("shared", 20, 315, 300, 190, "rg", X.SHARED["rg_app_shared"], icon="rg", val="shared by dev and prod",
                props=[("Holds", "the container registry: one image repository per container agent")])
    d.node("acr", 40, 365, "acr", X.SHARED["acr"], val="ACR Basic · public, Entra-only", sub="admin user off · images by digest", w=260, h=74,
           props=[("SKU", X.SHARED["acr_sku"]), ("Push", "id-agent-sta-apply-<env> (AcrPush)"),
                  ("Pull", "each container agent's identity, here id-agent-sta-asst-<env>-eus2 (AcrPull)"),
                  ("Lab compromise", "public endpoint (ADR-012, ADR-013); production: Premium + private endpoint")])
    d.lines(40, 462, ["Lab compromise (ADR-012, ADR-013):", "production uses Premium + private endpoint"], "t-small", gap=14)
    d.container("onb", 20, 525, 300, 210, "note", "Added later by onboarding (08)", icon="doc",
                props=[("Repo", "aiplz-gateway-config: onboarding/<env>/landing-zones/sta.yaml (once) and "
                                "onboarding/<env>/staff-assistant.yaml (per agent)"),
                       ("Gateway key", f"each agent's onboarding state creates its APIM product and key and writes the key into {KV} "
                                       "over the management plane (ADR-053)"), ("Page", "08")])
    d.lines(32, 570, ["aiplz-gateway-config, not this template.", "landing-zones/sta.yaml, once:", "· peering landing zone ↔ dev hub",
                      "· DNS links: gateway zone, vault zone", "· the Key Vault's record in the vault zone",
                      "staff-assistant.yaml, per agent:", "· its identity in the allow-list, limits",
                      "· its product and gateway key (Key Vault)", "Values: the workload's Terraform outputs."],
            "t-small", gap=15)

    # ------------------------------------------------------------------ the landing zone (dev)
    d.container("rg", 340, 25, 830, 790 + HY, "rg", net["app"]["rg"], icon="rg",
                val="agent landing zone of the workload sta · dev (prod: rg-agent-sta-prod-eus2, same shape)",
                props=[("Workload", "the staff assistant: one owner (grp-agent-sta-devs), one data scope (non-phi), one landing zone "
                                    "for all its agents (ADR-052)"),
                       ("Created", "empty, before the first apply, by aiplz-platform/bootstrap (so the workload's pipeline identities can be scoped to it)"),
                       ("Apply identity", "id-agent-sta-apply-dev: Contributor + RBAC Administrator conditioned to AcrPull and Network Contributor (plus the Foundry standard setup's store roles, never a Cognitive Services role: ADR-050)"),
                       ("Prod", "rg-agent-sta-prod-eus2 · 10.60.20.0/22")])
    d.container("tmpl", 355, 75, 800, 725 + HY, "zone", f"Created by the template: aiplz-platform/modules/agent-landing-zone (?ref={X.RELEASE})", icon="doc",
                props=[("Source", f"aiplz-platform/modules/agent-landing-zone, released by the git tag {X.RELEASE} (read across projects, ADR-047)"),
                       ("Called from", "agent-staff-assistant/infra/main.tf (module \"landing_zone\") with workload_code sta, the "
                                       "agents map of infra/agents.tf and dev or prod values"),
                       ("Interface", "variables.tf and outputs.tf: tables below the diagram")])
    d.container("vnet", 370, 125, 770, 441, "vnet", net["app"]["vnet"], icon="vnet", val=f"{net['app']['cidr']} · 1,019 usable · every agent of the workload",
                props=[("Address space", net["app"]["cidr"]),
                       ("Peered to", f"{net['hub']['vnet']} (by the landing-zone attachment: once, for all the workload's agents)"),
                       ("DNS", "Azure-provided; the gateway zone and privatelink.vaultcore.azure.net are linked by the landing-zone attachment")])
    sn = net["app"]["subnets"]
    d.snet("snet-aca", 385, 170, 740, 322, sn[0][0], sn[0][1], note="delegated to Microsoft.App/environments · nsg-agent-sta-aca-dev-eus2",
           props=[("Holds", sn[0][2])])
    d.container("cae", 400, 222, 710, 258, "plain", dev["aca_env"], icon="containerapps",
                val="internal · Consumption · no public IP · exists while runtime_enabled = true",
                props=[("Ingress", "internal only: a private IP in snet-aca"), ("Plan", "Consumption workload profile, scale to zero"),
                       ("Logs", f"{dev['app_law']}: the landing zone's own workspace (ADR-031)"),
                       ("Infrastructure RG", dev["cae_infra_rg"]),
                       ("Hosts", "every container agent of the workload: a Container App and a test job each (infra/container-agents.tf)"),
                       ("Lifecycle", "runtime_enabled = false (agent-staff-assistant-down, nightly 01:30 UTC) removes it with every agent's app "
                                     "and job; VNet, identities, workspace and Key Vault stay")])
    d.node("app", 415, 268, "app", f"{dev['app']} — agent staff-assistant (code asst)",
           val="Python · Microsoft Agent Framework · internal ingress · runs as id-agent-sta-asst-dev-eus2",
           sub="scales to zero when idle · its own image, by digest · added by the workload repository", w=680, h=74,
           props=[("Does", X.APP["does"]), ("Runtime", X.APP["runtime"]), ("Calls", X.APP["calls"]), ("Config", "environment variables (table below)"),
                  ("API", "POST /v1/ask · GET /healthz · GET /readyz on port 8080, internal ingress"), ("Code", "agents/staff-assistant/"),
                  ("Gateway key", "read at run time from GATEWAY_KEY_SECRET_URI with its own identity, through the vault's private "
                                  "endpoint; kept in memory, sent as header api-key; read again after a 401 subscription_key_invalid (ADR-053)"),
                  ("Defined in", "infra/container-agents.tf, from the entry staff-assistant of infra/agents.tf (kind container, code asst)")])
    d.node("job", 415, 352, "test", f"{dev['test_job']} — its test job",
           val="Container Apps job · manual trigger · the agent's image, python -m smoke (ADR-044)",
           sub="agent identity: T1, T3, T14, T5, T6, T8 (straight to Foundry must fail), T11 · probe identity: T4", w=680, h=74,
           props=[("Runs", "inside snet-aca, with two identities: the agent's id-agent-sta-asst-dev-eus2 and the landing zone's "
                           "id-agent-sta-probe-dev-eus2"),
                  ("Started by", "the smoke stage of agent-staff-assistant-cd and agent-staff-assistant-up, through ARM (ADR-023)"),
                  ("Tests", "T1, T3, T4, T5, T6, T8, T11, T14 (page 13)"),
                  ("Gateway key", "read once from Key Vault with the agent's identity (GATEWAY_KEY_SECRET_URI); never in its report"),
                  ("Defined in", "infra/container-agents.tf (one per container agent)")])
    d.row("more", 415, 436, "app", "Another container agent of the workload",
          val="a folder agents/<name>/ + an entry in infra/agents.tf: its own app, test job, identity and file", w=680, off=True,
          props=[("Adds", "a folder agents/<name>/, an entry in infra/agents.tf (kind container, a 2–8 character code) and its name in "
                          "the pipelines' agent list; tests/test_workload.py keeps the three in step"),
                 ("Gets", "its own Container App, test job, identity, image repository and onboarding file"),
                 ("Shares", "the VNet, the Container Apps environment, the workspace, the probe identity and the landing-zone attachment"),
                 ("Names", "ca-agent-sta-<code>-<env>, caj-agent-sta-<code>-test-<env>, id-agent-sta-<code>-<env>-eus2: the workload "
                           "and agent codes together at most 11 characters (Container Apps names are 32 at most)"),
                 ("Not here", "an agent of another owner, or on the other side of the PHI boundary: another workload (ADR-052)")])
    # snet-pe holds the Key Vault's private endpoint, and nsg-agent-sta-aca allows 443 to it (rule 101,
    # aiplz-platform/modules/agent-landing-zone/network.tf, ADR-053; data.NET and data.NSG).
    d.snet("snet-pe", 385, 502, 740, 52, sn[1][0], sn[1][1], note="the workload's own private endpoints",
           props=[("Holds", f"{KV_PE}: the Key Vault's private endpoint (ADR-053)"),
                  ("NSG", "nsg-agent-sta-pe-dev-eus2: inbound 443 from snet-aca only, everything else denied")])
    d.row("pe-kv", 740, 510, "pep", KV_PE, val=f"→ {KV} · 443 from snet-aca only", w=350,
          props=[("Private endpoint", KV_PE), ("Target", f"{KV} (subresource vault)"),
                 ("DNS", f"no zone group: {DNS_KV[0]} lives in the hub; the landing-zone attachment writes {DNS_KV[2]}"),
                 ("Reached by", "the agents and their test jobs, to read their gateway keys")])
    d.row("id", 370, 580, "uami", dev["app_identity"], val="per agent · AcrPull · onboarded", w=250,
          props=[("Used by", "the staff assistant's app and test job"), ("One per", "container agent: each is its own gateway caller"),
                 ("Rights", X.RUNTIME_IDS[1][1]), ("Token", "scope api://app-aigw-dev/.default"),
                 ("Gateway key", "Key Vault Secrets User on aiplz-gateway-key-staff-assistant only (granted by its onboarding state)")])
    d.row("probe", 370, 620, "uami", dev["probe_identity"], val="per landing zone · T4 → 403", w=250,
          props=[("Used by", "every test job, as its second identity"), ("Rights", X.RUNTIME_IDS[2][1]), ("Does", X.RUNTIME_IDS[2][2])])
    d.node("nsg", 635, 580, "nsg", "nsg-agent-sta-aca-dev-eus2", val="out 443 → hub + own snet-pe", sub="+ Entra, ACR, Monitor tags; deny Internet", w=250, h=74,
           props=[(f"{r[1]} {r[2]}", f"{r[3]} · {r[4]} · {r[5]} — {r[6]}") for r in X.NSG if r[0].startswith("nsg-agent-sta-aca")]
           + [("Out 101", "snet-aca → the landing zone's own snet-pe · 443 · Allow — its Key Vault, where each agent reads its gateway key (ADR-053)"),
              ("Hub snet-pe", f"{GW_SNET['dev']}: the template input gateway_subnet_cidr")])
    d.node("tele", 900, 580, "appinsights", "Telemetry contract", val="telemetry_env → every container", sub=f"CAE logs → {dev['app_law']}",
           w=240, h=74,
           props=[("Owner", "the template (modules/agent-landing-zone/telemetry.tf, ADR-049): every container agent is traced by "
                            "default; Foundry agents' projects are not connected to App Insights (the gateway's masked traces "
                            "record them, ADR-050)"),
                  ("Role", f"Monitoring Metrics Publisher → each container agent's identity on {dev['appi']} (Entra ingestion; local auth is off)"),
                  ("telemetry_env", "APPLICATIONINSIGHTS_CONNECTION_STRING (the platform App Insights) · ENABLE_INSTRUMENTATION=true · "
                                    "ENABLE_SENSITIVE_DATA=false · OTEL_RESOURCE_ATTRIBUTES (environment, landing zone)"),
                  ("Left to the container", "OTEL_SERVICE_NAME: the agent's name, staff-assistant (app), staff-assistant-smoke (job)"),
                  ("Message text", "none in the agents' spans: inside an agent the text is the unmasked original; the gateway logs it masked"),
                  ("Container Apps logs", f"{dev['app_law']}: the landing zone's own workspace (ADR-031)"),
                  ("Path", "public ingestion via the AzureMonitor service tag (lab compromise)")])
    d.row("kv", 370, 666, "keyvault", f"{KV} — the landing zone's Key Vault",
          val="Standard · RBAC only · public access off · one secret per container agent: aiplz-gateway-key-<agent>", w=770,
          props=[("Name", f"{KV} (prod: {X.RES['prod']['key_vault']}): kvagent<code><env><sfx>"),
                 ("Network", f"public network access off; firewall Deny with no bypass; private endpoint {KV_PE} in snet-pe"),
                 ("Protection", "RBAC authorisation; purge protection on, soft delete 7 days: a rebuild within 7 days recovers it"),
                 ("Writes", "aiplz-gateway-config's onboarding state, over the ARM management plane (the firewall covers the data plane "
                            "only); its rights come from the bootstrap, not from this template"),
                 ("Reads", "each container agent's identity, its own secret only (Key Vault Secrets User)"),
                 ("Lifecycle", "always on: it stays through agent-staff-assistant-down and lab-down, like the VNet and the identities"),
                 ("Output", "agents[<name>].container.gateway_key_secret_uri (versionless) and key_vault"), ("Decision", "ADR-053")])
    d.row("fdry", 370, 666 + HY, "foundry", f"Foundry agent (optional): {dev['foundry_project']} in aif-agent-sta-dev-eus2-<sfx>",
          val="kind foundry in infra/agents.tf · one Foundry resource per landing zone, one project per agent · none by default",
          w=770, off=True,
          props=[("Agent", "the commented entry staff-assistant-foundry of infra/agents.tf (code fdry, dev only)"),
                 ("Creates", "the landing zone's one Foundry resource (kind AIServices, no model deployment) with its first Foundry "
                             "agent, and a project per Foundry agent"),
                 ("Connection", "aiplz-gateway: created by the project's onboarding state, not by the template, because it carries "
                                "the project's gateway key (custom header api-key, ADR-053)"),
                 ("Gateway caller", "the project's system-assigned identity, onboarded with a file of kind foundry-project; it "
                                    "reaches the gateway's Foundry entrance, /foundry/openai, with its token and its gateway key (ADR-050, ADR-053)"),
                 ("Details", "below the diagram; switched on and proved on page 12 (T12)")])
    d.row("roles", 370, 710 + HY, "uami", "Role assignments the template makes",
          val="per agent: AcrPull + Monitoring Metrics Publisher · once: Network Contributor on the VNet (for the attachment)", w=770,
          props=[("AcrPull", "→ each container agent's identity on the registry, so it can pull its image"),
                 ("Network Contributor", "→ id-aiplz-gwcfg-apply-dev on the VNet, so the landing-zone attachment can create the peering "
                                         "and the DNS link from the landing zone's side"),
                 ("Monitoring Metrics Publisher", "→ each container agent's identity on appi-aiplz-dev-eus2: telemetry with an Entra token (ADR-049)"),
                 ("Allowed by", "id-agent-sta-apply-dev holds RBAC Administrator with ABAC conditions: only AcrPull and Network Contributor on its "
                                "resource group and the registry (plus the Foundry standard setup's store roles), only Monitoring Metrics Publisher on rg-aiplz-mon-dev-eus2 (ADR-026, ADR-030)"),
                 ("Not here", "no Key Vault role: gateway-config's write rights come from the bootstrap, each agent's read right from its "
                              "onboarding state (ADR-053)")])
    d.row("out", 370, 752 + HY, "doc", "Outputs → the landing-zone file and each agent's file (08)",
          val="vnet_id · agents (ids, names, gateway_key_secret_uri) · key_vault · probe identity · telemetry_env · foundry", w=770,
          props=[("vnet_id", "network.vnet_id of the landing-zone file (the root output landing_zone_attachment)"),
                 ("agents", "per agent: principal_id (callers[].object_id of its file), identity_name, and a container agent's "
                            "client_id (its AZURE_CLIENT_ID), container_app_name, test_job_name and gateway_key_secret_uri "
                            "(its GATEWAY_KEY_SECRET_URI, versionless)"),
                 ("key_vault", "the landing zone's Key Vault: id, name, uri and private_endpoint_name (ADR-053)"),
                 ("probe_identity_client_id", "PROBE_CLIENT_ID for every test job"),
                 ("telemetry_env", "the telemetry contract every container sets (sensitive: plans hide it)"),
                 ("Root outputs", "landing_zone_attachment and onboarding (one entry per agent): both kinds of file, ready to copy"),
                 ("All outputs", "tables below the diagram")])

    # ------------------------------------------------------------------ right: Entra, AI hub, App Insights
    d.node("entra", 1250, 25, "entra", "Microsoft Entra ID", val="token for api://app-aigw-dev · AzureActiveDirectory service tag", w=510,
           props=[("Token", "managed identity token, audience api://app-aigw-dev"),
                  ("Also", "a token for https://vault.azure.net, to read the agent's gateway key"),
                  ("Path", "NSG allows the AzureActiveDirectory service tag")])
    d.container("hub", 1250, 105, 510, 567, "plain", "AI hub · dev — owned by aiplz-platform", icon="vnet", val="pages 04 and 05",
                props=[("Resource groups", f"{net['hub']['rg']}, {dev['rg_gw']}"), ("Prod", "built the same way: vnet-aiplz-hub-prod-eus2, 10.60.16.0/22")])
    # APIM Standard v2 is not inside the VNet: in through its private endpoint (snet-pe), out through VNet integration (snet-apim-out).
    d.node("apim", 1265, 150, "apim", dev["apim"], val="Standard v2 · API /openai · not inside the VNet",
           sub="token, allow-list, limits, PII, safety (05) · public only for /foundry/openai", w=480, h=74,
           props=[("SKU", dev["apim_sku"]), ("Mode", dev["apim_mode"]), ("Host", dev["apim_host"]),
                  ("API", "/openai: chat/completions, embeddings (container agents); /foundry/openai: the same, for Foundry "
                          "agents' projects (ADR-050)"),
                  ("Inbound", f"{dev['pe'][0]} in hub snet-pe"), ("Outbound", "VNet integration in hub snet-apim-out"), ("Cost", dev["apim_cost"])])
    d.container("hubvnet", 1265, 236, 480, 220, "vnet", net["hub"]["vnet"], icon="vnet", val=net["hub"]["cidr"],
                props=[("Address space", net["hub"]["cidr"]), ("Peered with", "every attached dev landing zone VNet (landing-zone attachment)")])
    hs = net["hub"]["subnets"]
    d.snet("h-pe", 1280, 284, 250, 160, hs[1][0], hs[1][1], note="private endpoints · nsg-pe", props=[("Holds", hs[1][2])])
    d.node("pe-apim", 1290, 336, "pep", dev["pe"][0], val=f"in {GW_SNET['dev']} · inbound", w=230,
           props=[("Private endpoint", dev["pe"][0]), ("Target", f"{dev['apim']} (the gateway)"),
                  ("Address", f"{GW_IP['dev']}: the gateway address the agents reach, new at every lab-up (so nsg-agent-sta-aca allows the "
                              "whole subnet: gateway_subnet_cidr)"),
                  ("DNS", f"{X.DNS['dev'][0][0]}: {X.DNS['dev'][0][2]}")])
    d.row("pe", 1290, 406, "pep", "pe-aif-aiplz-dev → Foundry", w=230,
          props=[("Private endpoint", dev["pe"][1]), ("Target", dev["foundry"]), ("Reached by", "APIM only, from snet-apim-out")])
    d.snet("h-out", 1540, 284, 190, 160, hs[0][0], hs[0][1], note="integration · nsg-apim-out", props=[("Holds", hs[0][2])])
    d.lines(1552, 352, ["APIM's outbound calls", "to the models leave", "from here (delegated", "Microsoft.Web/serverFarms)"], "t-small", gap=13)
    d.node("foundry", 1265, 468, "foundry", dev["foundry"], val="gpt-5-mini · text-embedding-3-small", sub="public network access disabled", w=480, h=74,
           props=[(m, f"{t} · {k}K TPM · {u}") for m, t, k, u in dev["models"]] + [("Reached by", "APIM only, through pe-aif-aiplz-dev")])
    d.node("dns", 1265, 554, "dnszone", f"Private DNS zone {X.DNS['dev'][0][0]}", val=f"{dev['apim']} → {dev['pe'][0]}", w=480,
           props=[("Zone", X.DNS["dev"][0][0]), ("Linked to", X.DNS["dev"][0][1]), ("Record", X.DNS["dev"][0][2]), ("Why", X.DNS["dev"][0][3])])
    d.row("dns-kv", 1265, 626, "dnszone", f"Private DNS zone {DNS_KV[0]}", val=f"{KV} → {KV_PE} · by the attachment", w=480,
          props=[("Zone", DNS_KV[0]), ("Linked to", DNS_KV[1]), ("Record", DNS_KV[2]), ("Why", DNS_KV[3]),
                 ("Lives in", "the hub (the platform's network stack), like the gateway's zone, so the workload team needs no right on the hub's DNS")])
    d.node("appi", 1250, 692, "appinsights", f"{dev['appi']} (platform)", val="App Insights · public ingestion via AzureMonitor tag (lab)", w=510,
           props=[("Resource group", dev["rg_mon"]), ("Workspace", dev["law"]), ("Local authentication", "off: ingestion needs Monitoring Metrics Publisher"),
                  ("Lab compromise", X.COMPROMISES[3][1]), ("Production", X.COMPROMISES[3][2])])

    # ------------------------------------------------------------------ how the app works (bottom band)
    d.container("how", 20, 835 + HY, 1740, 285, "plain", "How the staff assistant works (agents/staff-assistant/staff_assistant/)", icon="app",
                val="settings from environment variables (table below) · Microsoft Agent Framework · POST /v1/ask",
                props=[("Does", X.APP["does"]), ("Runtime", X.APP["runtime"]),
                       ("Modules", "config, knowledge, guard, retrieval, gateway, agent, service, api, telemetry, main")])
    d.text(40, 892 + HY, "AT START-UP (EACH NEW REPLICA)", "t-cap")
    st = [("s1", "containerapps", "Replica starts", "from zero, or a new revision"),
          ("s2", "doc", "Load 12 policy snippets", "data/policies.yaml (synthetic)"),
          ("s3", "apim", "Embed them via the gateway", "text-embedding-3-small · token + key"),
          ("s4", "model", "Keep vectors in memory", "no database, no search service")]
    for i, (sid, ic, lab, val) in enumerate(st):
        d.node(sid, 40 + i * 290, 902 + HY, ic, lab, val=val, w=260,
               props=[("Step", f"start-up {i + 1} of 4"), ("Detail", val)]
               + ([("Probes", "/healthz only; /readyz answers 503 until the embeddings are loaded (ADR-045)")] if sid == "s4" else []))
    for i in range(3):
        d.flow(f"s-f{i}", [d.pt(st[i][0], "r"), d.pt(st[i + 1][0], "l")], "data", speed=50)
    d.text(40, 992 + HY, "FOR EACH QUESTION", "t-cap")
    qs = [("q1", "user", "Staff question", "POST /v1/ask (internal)"),
          ("q2", "safety", "Clinical or patient?", "yes → polite refusal"),
          ("q3", "apim", "Embed the question", "via the gateway"),
          ("q4", "search", "Rank the 12 snippets", "cosine similarity · top 3"),
          ("q5", "openai", "gpt-5-mini via gateway", "question + top snippets"),
          ("q6", "doc", "Answer + sources", "names the snippets used")]
    qprops = {"q1": [("Who asks", "in the lab: the test job inside the VNet (there is no public front end)"),
                     ("API", "POST /v1/ask on the agent's internal ingress (port 8080)")],
              "q2": [("Rule", "clinical and patient questions are refused, not answered"), ("Where", "guard.py, before any model call (ADR-043)")],
              "q3": [("Model", "text-embedding-3-small"), ("Path", "gateway → Foundry private endpoint")],
              "q4": [("How", "cosine similarity against the 12 vectors in memory, no vector store (ADR-046)"), ("TOP_K", "3")],
              "q5": [("Model", "gpt-5-mini (Global Standard)"), ("Prompt", "question + the top snippets + instructions to answer only from them")],
              "q6": [("Answer", "JSON: answer, citations (the snippet IDs used), refused, refusal_reason")]}
    for i, (sid, ic, lab, val) in enumerate(qs):
        d.node(sid, 40 + i * 245, 1002 + HY, ic, lab, val=val, w=225, props=qprops[sid])
    for i in range(5):
        d.flow(f"q-f{i}", [d.pt(qs[i][0], "r"), d.pt(qs[i + 1][0], "l")], "data", speed=50)
    d.lines(1515, 1020 + HY, ["Out of scope: clinical advice,", "patients, anything the 12", "snippets don't cover — it says so."], "t-small", gap=14)
    d.text(40, 1095 + HY, "Every model call goes through the gateway with the agent's own token and gateway key: no model key, no direct "
                          "Foundry call, no internet.", "t-small")

    # ------------------------------------------------------------------ flows
    d.flow("f-src", [(170, 137), (170, 152)], "mgmt", speed=30)
    d.flow("f-tf", [(300, 189), (355, 189)], "mgmt", speed=40, props=[("Does", "terraform apply of infra/ (template module + values)")])
    d.flow("f-push", [(290, 226), (290, 365)], "mgmt", speed=50, props=[("Does", "push the image once; deploy by digest")])
    d.flow("f-pull", [(300, 402), (325, 402), (325, 290), (415, 290)], "data", speed=60,
           props=[("Who", "Container Apps, as the agent's identity id-agent-sta-asst-dev-eus2 (AcrPull)"), ("Path", "AzureContainerRegistry service tag")])
    d.flow("f-tok", [(1095, 276), (1118, 276), (1118, 56), (1250, 56)], "id", speed=60, both=True,
           props=[("Token", "audience api://app-aigw-dev"), ("Path", "AzureActiveDirectory service tag")])
    d.flow("f-app", [(1095, 296), (1244, 296), (1244, 352), (1290, 352)], "data", speed=80,
           props=[("From", dev["app"]), ("To", f"{dev['pe'][0]}: the gateway's private endpoint in hub snet-pe, over the peering"),
                  ("Carries", "embeddings and chat requests + bearer token")])
    d.flow("f-t1", [(1095, 372), (1290, 372)], "data", speed=70, props=[("Test", "T1: expect 200 with a completion"), ("To", dev["pe"][0])])
    d.flow("f-t8", [(1095, 410), (1226, 410), (1226, 505), (1265, 505)], "blocked", static=True,
           label="T8: fails", lx=1199, ly=470,
           props=[("Test", "T8"), ("Why it fails", "no private DNS record in the landing zone VNet; public network access disabled → 403")])
    d.flow("f-peer", [(1140, 250), (1265, 250)], "peer", both=True, speed=40,
           props=[("Peering", f"{net['app']['vnet']} ↔ {net['hub']['vnet']}"),
                  ("Created by", "the landing-zone attachment (aiplz-gateway-config), once for every agent of the workload: ADR-015, ADR-052")])
    d.flow("f-in", [(1500, 336), (1500, 224)], "data", speed=50,
           props=[("Hop", "inbound: private endpoint → APIM"), ("From", dev["pe"][0]), ("To", f"{dev['apim']} (not inside the VNet)")])
    d.flow("f-a2f", [(1737, 224), (1737, 419), (1520, 419)], "data", speed=50,
           props=[("From", "APIM, with its own identity"), ("Through", "VNet integration in snet-apim-out"), ("To", dev["pe"][1])])
    d.flow("f-pf", [(1405, 432), (1405, 468)], "data", speed=40, props=[("From", dev["pe"][1]), ("To", dev["foundry"])])
    d.flow("f-tele", [(1140, 617), (1215, 617), (1215, 723), (1250, 723)], "log", speed=50)
    d.flow("f-kv", [(1095, 334), (1103, 334), (1103, 527), (1090, 527)], "data", speed=50, both=True,
           props=[("Request", "GET GATEWAY_KEY_SECRET_URI (versionless) with the agent's token for https://vault.azure.net"),
                  ("Path", f"inside the VNet: snet-aca → {KV_PE} in snet-pe (NSG rule 101)"),
                  ("Answer", "the current gateway key, kept in memory")])
    d.flow("f-kvpe", [(892, 544), (892, 666)], "data", speed=40,
           props=[("Hop", f"{KV_PE} → {KV} (private link)")])

    # ------------------------------------------------------------------ callouts
    d.callout("cA", 25, 668, 290, 1, ["The workload's pipeline applies infra/:", f"the template at {X.RELEASE}", "+ the agents map, dev or prod values"], kind="data")
    d.callout("cB", 25, 668, 290, 2, ["Pulled with the agent's identity", "(AcrPull) through the", "AzureContainerRegistry service tag"], kind="data")
    d.callout("cK", 25, 760, 290, 3, ["Its gateway key: the door code", "read at run time with the agent's identity,",
                                       f"through {KV_PE}"], kind="data")
    d.callout("cC", 1200, 902 + HY, 540, 4, ["① token from Entra and the gateway key from Key Vault",
                                             "② 12 snippets embedded through the gateway (token + key), over the peering"], kind="data")
    d.callout("cD", 25, 668, 290, 5, ["T1: token + key via the gateway → 200", "T3, T14: key or token alone → 401",
                                      "T4: probe identity → 403", "T8: straight to Foundry → fails"], kind="data")

    steps = [
        {"title": "One landing zone per agent workload",
         "text": "An agent workload is one owner, one data and compliance scope and one lifecycle: here the staff assistant workload, "
                 "code sta, owned by grp-agent-sta-devs, on the non-phi side of the PHI boundary (ADR-052). It gets one landing zone per "
                 "environment (one resource group and VNet, one Container Apps environment, one workspace, one probe identity) that hosts "
                 "all its agents. Three things never share one: different owners, PHI and non-PHI data, internet-facing and internal agents.",
         "focus": ["rg", "tmpl", "vnet", "cae", "ado", "repo"], "flows": []},
        {"title": "The template, instantiated by the workload's pipeline",
         "text": f"agent-staff-assistant-cd (in the workload's own project, agent-sta) applies infra/: the platform's template module at the tag {X.RELEASE}, "
                 "with workload_code sta, the agents map of infra/agents.tf and dev values. Once per landing zone it creates the VNet and "
                 "subnets, two NSGs, the probe identity, the landing zone's own Log Analytics workspace, its Key Vault with a private "
                 "endpoint, Network Contributor for the gateway's attachment, the telemetry contract and, while runtime_enabled is true, "
                 "the internal Container Apps environment. "
                 "Per agent it creates the gateway caller: a container agent's identity with AcrPull and Monitoring Metrics Publisher, or "
                 "a Foundry agent's project.",
         "focus": ["ado", "repo", "pipe", "tmpl", "vnet", "snet-aca", "cae", "id", "probe", "nsg", "tele", "kv", "pe-kv", "roles", "out", "cA"],
         "flows": ["f-src", "f-tf"]},
        {"title": "Shared once, kept per agent",
         "text": "The workload's container agents share the VNet, the environment, the workspace and the probe identity; each has its "
                 "own Container App, test job, image and identity, so the gateway still sees, limits and records every agent apart. "
                 "infra/container-agents.tf creates an app and a job per container agent of the map, named from the workload code and "
                 "the agent's 2–8 character code: ca-agent-sta-asst-dev, caj-agent-sta-asst-test-dev and id-agent-sta-asst-dev-eus2 (the two "
                 "codes together at most 11 characters). Another agent is a folder agents/<name>/ and an entry in the map, not another landing zone.",
         "focus": ["cae", "app", "job", "id", "more", "probe"], "flows": []},
        {"title": "The image is pulled",
         "text": "The pipeline builds each container agent's image once and pushes it to the shared registry (AcrPush). Container Apps "
                 "pulls it by digest with the agent's identity (AcrPull). The registry is Basic with a public, Entra-only endpoint: a lab "
                 "compromise (ADR-012).",
         "focus": ["pipe", "shared", "acr", "app", "cB"], "flows": ["f-push", "f-pull"]},
        {"title": "The agent's gateway key",
         "text": f"Every gateway call needs two credentials: the agent's token (the staff badge) and its own gateway key (the door code), "
                 f"an APIM subscription key (ADR-053). The template gives the landing zone one private Key Vault, {KV} (RBAC only, public "
                 f"access off), and its private endpoint {KV_PE} in snet-pe; the landing-zone attachment writes the vault's record in the "
                 "hub's zone privatelink.vaultcore.azure.net. gateway-config's onboarding state writes each agent's key there. The agent "
                 "reads it at run time with its own identity (GATEWAY_KEY_SECRET_URI, from the template output gateway_key_secret_uri, "
                 "versionless), keeps it in memory, and reads it again after a rotation. Not a Container Apps Key Vault reference: the agent "
                 "is deployed before its onboarding file merges, and a reference to a secret that does not exist yet fails the revision; a "
                 "reference would also pick up a new key only within 30 minutes.",
         "focus": ["app", "job", "id", "snet-pe", "pe-kv", "kv", "dns-kv", "onb", "out", "cK"], "flows": ["f-kv", "f-kvpe"],
         "link": "#gateway-key", "linkText": "The gateway key in the landing zone"},
        {"title": "Start-up: embed the 12 snippets",
         "text": "The staff assistant gets a token for api://app-aigw-dev/.default from its managed identity and reads its gateway key, "
                 "then embeds its 12 synthetic policy snippets "
                 "through the gateway (text-embedding-3-small) and keeps the vectors in memory; /readyz answers 503 until then. Traffic crosses "
                 "the peering to the gateway's private endpoint (pe-apim-aiplz-dev in hub snet-pe); APIM, which is not inside the VNet, reaches "
                 "Foundry through snet-apim-out (VNet integration) and pe-aif-aiplz-dev.",
         "focus": ["app", "entra", "pe-kv", "hubvnet", "pe-apim", "apim", "h-out", "pe", "foundry", "s1", "s2", "s3", "s4", "cC"],
         "flows": ["f-tok", "f-kv", "f-app", "f-peer", "f-in", "f-a2f", "f-pf", "s-f0", "s-f1", "s-f2"]},
        {"title": "A staff question",
         "text": "POST /v1/ask. Clinical and patient questions are refused in code, before any model call (ADR-043). Otherwise the question is "
                 "embedded, the 12 snippets are ranked by similarity (ADR-046), and gpt-5-mini answers from the top 3, through the gateway, "
                 "citing the snippets it used.",
         "focus": ["q1", "q2", "q3", "q4", "q5", "q6", "app", "pe-apim", "apim", "foundry"],
         "flows": ["q-f0", "q-f1", "q-f2", "q-f3", "q-f4", "f-app", "f-in", "f-a2f", "f-pf"]},
        {"title": "Every container traced by default",
         "text": "The template owns the telemetry contract (ADR-049): it grants each container agent's identity Monitoring Metrics Publisher "
                 "on the platform App Insights and outputs telemetry_env, which infra/container-agents.tf hands to every app and test job as "
                 "it is (no telemetry variable is written by hand): the connection string, ENABLE_INSTRUMENTATION=true, "
                 "ENABLE_SENSITIVE_DATA=false and the resource attributes; only OTEL_SERVICE_NAME, the agent's name, is the container's own. "
                 "The agents' spans hold no message text; the gateway logs it, masked, in the same transaction (page 10).",
         "focus": ["tele", "roles", "app", "job", "appi", "tmpl"], "flows": ["f-tele"]},
        {"title": "The test job proves the private path",
         "text": "The smoke stage (agent-staff-assistant-cd and agent-staff-assistant-up) starts each container agent's test job through ARM, "
                 "here caj-agent-sta-asst-test-dev. Inside the VNet it reads the agent's key once from Key Vault, then calls the gateway with "
                 "token and key (T1: 200 with a completion), with the key but no token (T3: 401) and with the token but no key (T14: 401 "
                 "subscription_key_missing). It tries Foundry directly (T8: no DNS record, public access disabled, so it must fail) and calls "
                 "as the probe identity with the agent's key (T4: 403). The key never appears in its report.",
         "focus": ["job", "probe", "pe-apim", "apim", "foundry", "pe", "cD"], "flows": ["f-t1", "f-in", "f-t8", "f-a2f", "f-pf"]},
        {"title": "A Foundry agent of the same workload",
         "text": f"A Foundry Agent Service v2 prompt agent is an entry of kind foundry in the same map: the commented staff-assistant-foundry, "
                 f"code fdry, dev only. The template then adds the landing zone's one Foundry resource, aif-agent-sta-dev-eus2-<sfx>, and the "
                 f"agent's own project, {dev['foundry_project']}, whose identity is its gateway caller through the gateway's Foundry entrance. "
                 "The project's connection aiplz-gateway, which carries its gateway key, is created by its onboarding state, not by the "
                 "template. None exists by default (ADR-050, ADR-053; below the diagram, and page 12).",
         "focus": ["fdry", "tmpl", "apim", "out"], "flows": []},
        {"title": "Scale to zero",
         "text": "On the Consumption plan an agent has no replica when idle, so it costs about nothing; the next request starts one "
                 "(and the staff assistant re-embeds its 12 snippets: one small call). Its probes use /healthz only, so a revision starts even "
                 "before onboarding (ADR-045). Its spans go to the platform's App Insights by the telemetry contract; Container Apps logs to "
                 "log-agent-sta-dev-eus2 (ADR-031).",
         "focus": ["cae", "app", "tele", "appi"], "flows": ["f-tele"]},
        {"title": "What changes for prod",
         "text": "Same template tag, same agents map, prod values: rg-agent-sta-prod-eus2, 10.60.20.0/22, peered to the prod hub; dev and prod "
                 "are built the same way, so the gateway is reached through its private endpoint in both. After approval, prod runs the same "
                 "image digests that dev tested. agent-staff-assistant-down sets runtime_enabled = false (nightly at 01:30 UTC for both, half an "
                 "hour before lab-down takes the gateway away): the Container Apps environment and every agent's app and job go; the VNet, "
                 "identities, workspace and Key Vault stay, so the object IDs in the allow-list and the keys stay valid, and "
                 "agent-staff-assistant-up brings the agents "
                 "back after the next lab-up.",
         "focus": ["rg", "tmpl", "vnet", "acr", "pipe"], "flows": ["f-pull"]},
    ]
    notes = f"""<p>An {term("agent landing zone")} belongs to one {term("agent workload")}: here one resource group and one VNet per environment,
built from the platform's template, hosting every {term("agent")} of the workload and attached to the gateway once, by its
{term("landing-zone attachment")} ({pg("08")}, {adr(52)}). Container agents run in a {term("Container Apps internal environment")}; their
only data path out is the gateway, over {term("VNet peering")} ({adr(15)}); inside their own VNet they read their gateway keys from the
landing zone's private Key Vault ({adr(53)}).</p>
<ul><li>Three owners, one landing zone: the template (platform) builds the network, the workspace, the Key Vault, the environment and each
agent's identity; the workload repository adds each container agent's app and test job; onboarding (gateway operators) adds the peering,
the DNS links and the vault's record once, and each agent's policy fragment and gateway key.</li>
<li>Each container agent reads its own {term("gateway key")} from the landing zone's {term("Key Vault")} at run time, with its own identity,
through the vault's private endpoint ({adr(53)}): the token says who it is, the key which entrance is its own.</li>
<li>Why our own container for the staff assistant ({adr(7)}), and how a workload adds Foundry prompt agents next to it: an entry of kind
foundry, with its own project in the landing zone's one Foundry resource ({adr(50)}, below).</li>
<li>The workload team works in its own Azure DevOps project, <code>{X.ADO['agent_project']}</code> ({term("workload vending")}, {adr(47)}):
its four pipelines are <code>-ci</code>, <code>-cd</code>, <code>-up</code> (after each <code>lab-up</code>) and <code>-down</code>
(nightly, 01:30 UTC), and each runs for every agent of the map.</li>
<li>The role assignments need more than Contributor: the workload's apply identity holds RBAC Administrator with an {term("ABAC condition")}
that allows only AcrPull and Network Contributor on its resource group and the registry (plus, for a Foundry agent in the standard
setup, the four store roles on the landing zone's own stores, never a Cognitive Services role: {adr(50)}), and only Monitoring Metrics
Publisher on the monitoring resource group ({adr(26)}, {adr(30)}).</li>
<li>Every container agent is traced by default: the template's {term("telemetry contract")} gives each container the same telemetry
settings, without message text in the agents' spans ({adr(49)}); Foundry agents are recorded by the gateway's masked traces ({adr(50)}).</li></ul>
{talk("Say it as: <i>the platform gives each agent workload a landing zone as code — network, environment, identities — and the team brings only its agents</i>.",
      "In the hospital each workload gets its own subscription from a vending process; the template is the same idea, one level down.",
      "One landing zone per workload, not per agent: agents that share an owner and a data scope share the network, while each keeps its own gateway identity, limits and records (" + adr(52) + ").",
      "The test job is the evidence: privacy is proven from inside the VNet, not asserted in a document (" + adr(23) + ").",
      f"Proof in this lab: {test_link('T1')} (private path works, with token and key), {test_link('T14')} (no key, no entry), "
      f"{test_link('T4')} (a stranger is refused, even with the agent's key) and {test_link('T8')} (agents can't skip the gateway).")}
<p>Related: {pg("04")} · {pg("06")} · {pg("13")}. <b>Next:</b> {pg("08")}.</p>"""

    # ------------------------------------------------------------------ below
    pn = X.NET["prod"]
    rd, rp = X.RES["dev"], X.RES["prod"]
    vals = table(["Item", "dev", "prod"], [
        ["Resource group", c(net["app"]["rg"]), c(pn["app"]["rg"])],
        ["VNet", c(net["app"]["vnet"]) + " · " + c(net["app"]["cidr"]), c(pn["app"]["vnet"]) + " · " + c(pn["app"]["cidr"])],
        ["snet-aca", c(net["app"]["subnets"][0][1]) + f" · {E(net['app']['subnets'][0][2])}", c(pn["app"]["subnets"][0][1]) + f" · {E(pn['app']['subnets'][0][2])}"],
        ["snet-pe", c(net["app"]["subnets"][1][1]) + " · the Key Vault's private endpoint", c(pn["app"]["subnets"][1][1]) + " · the Key Vault's private endpoint"],
        ["Key Vault (gateway keys)", c(rd["key_vault"]) + " · private endpoint " + c(rd["key_vault_pe"]),
         c(rp["key_vault"]) + " · private endpoint " + c(rp["key_vault_pe"])],
        ["The staff assistant's gateway key", "secret " + c("aiplz-gateway-key-staff-assistant") + " in " + c(rd["key_vault"]),
         "secret " + c("aiplz-gateway-key-staff-assistant") + " in " + c(rp["key_vault"])],
        ["Container Apps environment", c(rd["aca_env"]) + " · infrastructure RG " + c(rd["cae_infra_rg"]),
         c(rp["aca_env"]) + " · infrastructure RG " + c(rp["cae_infra_rg"])],
        ["Container agent staff-assistant (code asst)", c(rd["app"]), c(rp["app"])],
        ["Its test job", c(rd["test_job"]), c(rp["test_job"])],
        ["Its identity", c(rd["app_identity"]), c(rp["app_identity"])],
        ["Foundry agent (optional, none by default)", c(rd["foundry_project"]) + " in " + c("aif-agent-sta-dev-eus2-<sfx>"), "dev only in the example"],
        ["Probe identity (T4)", c(rd["probe_identity"]), c(rp["probe_identity"])],
        ["Token scope", c(f"api://{rd['entra_app']}/.default"), c(f"api://{rp['entra_app']}/.default")],
        ["Peered to", c(net["hub"]["vnet"]), c(pn["hub"]["vnet"])],
        ["Attached by", c("onboarding/dev/landing-zones/sta.yaml"), c("onboarding/prod/landing-zones/sta.yaml")],
        ["Gateway", c(rd["apim_host"]) + f" (private endpoint {c(rd['pe'][0])} in hub snet-pe {GW_SNET['dev']}; zone privatelink.azure-api.net)",
         c(rp["apim_host"]) + f" (private endpoint {c(rp['pe'][0])} in hub snet-pe {GW_SNET['prod']}; zone privatelink.azure-api.net)"],
        ["Telemetry", c(rd["appi"]) + " (platform)", c(rp["appi"]) + " (platform)"],
        ["Container Apps logs", c(rd["app_law"]) + f" ({adr(31)})", c(rp["app_law"]) + f" ({adr(31)})"],
        ["Registry (shared)", c(X.SHARED["acr"]) + " in " + c(X.SHARED["rg_app_shared"]), "same registry, same image digest"],
        ["Terraform state", c("tfstate-agent-sta") + " / " + c("dev/infra.tfstate"), c("tfstate-agent-sta") + " / " + c("prod/infra.tfstate")],
        ["Uptime", E(rd["uptime"]), E(rp["uptime"])],
    ])
    # not in data.py yet: the interface of aiplz-platform/modules/agent-landing-zone (variables.tf, outputs.tf, release v1.0.0).
    tin = table(["Input", "Example (dev)", "What it is"], [
        [c("workload_code"), c("sta"), f"short code of the agent workload (2–6 characters); every landing-zone name carries it ({adr(52)})"],
        [c("agents"), c('{ staff-assistant = { kind = "container", code = "asst" } }'),
         "the workload's agents, keyed by each agent's onboarding file name: kind container (an identity; the repository adds its app "
         "and job) or foundry (a project in the landing zone's Foundry resource, with its models); a code of 2–8 characters, unique, not "
         "probe"],
        [c("environment"), c("dev") + " / " + c("prod"), "environment"],
        [c("location"), c("eastus2") + " (default)", "region; must be one the naming knows an abbreviation for"],
        [c("subscription_id"), "the lab subscription", "a plan fails if the provider is configured for another one"],
        [c("resource_group_name"), c(net["app"]["rg"]), "existing resource group, created by aiplz-platform/bootstrap so the workload's apply identity can be scoped to it"],
        [c("address_space"), c(net["app"]["cidr"]), f"one /22 from the address plan ({adr(19)})"],
        [c("subnet_container_apps_cidr"), c(net["app"]["subnets"][0][1]), "snet-aca, delegated to Microsoft.App/environments: a /26 (at least /27)"],
        [c("subnet_private_endpoints_cidr"), c(net["app"]["subnets"][1][1]), f"snet-pe, for the landing zone's own private endpoints (its Key Vault's, {adr(53)}): a /27"],
        [c("gateway_subnet_cidr"), c(GW_SNET["dev"]) + " (hub snet-pe)", "the only data destination nsg-agent-sta-aca allows: a subnet, "
         "not an IP, because the private endpoint's IP changes at every lab-up and the subnet does not"],
        [c("registry_id"), "ID of " + c(X.SHARED["acr"]), "the shared registry; each container agent's identity gets AcrPull on it"],
        [c("gateway_config_principal_id"), "object ID of id-aiplz-gwcfg-apply-dev", "gets Network Contributor on the VNet, so the landing-zone "
         f"attachment can create the landing zone → hub peering and the DNS links; its rights on the Key Vault come from the bootstrap, never from the template ({adr(53)})"],
        [c("runtime_enabled"), c("true") + " / " + c("false"), "Container Apps environment on or off; agent-staff-assistant-down sets false, the VNet, identities, workspace and Key Vault stay (required, no default)"],
        [c("log_analytics_retention_days"), c("30") + " (default)", "retention of the landing zone's own workspace"],
        [c("application_insights"), "ID and connection string of " + c(rd["appi"]) + " (a data lookup by name)",
         "required: the platform App Insights; each container agent's identity gets Monitoring Metrics Publisher on it, and its connection string "
         "goes into " + c("telemetry_env") + f" ({adr(49)})"],
        [c("tags"), "workload, env, owner, repo, data_classification, …", "tags for every resource; workload, env and managed_by are added when missing"],
        [c("foundry"), c("null") + " (no Foundry agent)", "needed as soon as one agent has kind foundry: the gateway's Foundry entrance "
         "as target, the gateway audience, the api-version, the addresses allowed to the Foundry resource (below, " + adr(50) + ")"],
        [c("foundry_setup"), c("basic") + " (default) / " + c("standard"), "where Agent Service keeps agent state: Microsoft-managed, or "
         "Cosmos DB, Storage and AI Search in the landing zone"],
        [c("name_suffix"), c("null") + " (default)", "the global-name suffix of the Foundry names, derived as the naming module does"],
    ])
    tout = table(["Output", "Used by"], [
        [c("vnet_id"), "the landing-zone file: " + c("network.vnet_id") + f" ({pg('08')})"],
        [c("vnet_name"), "name of the landing zone VNet"],
        [c("subnet_ids"), "container_apps (snet-aca) and private_endpoints (snet-pe)"],
        [c("agents"), "per agent: kind, code, " + c("principal_id") + " (" + c("callers[].object_id") + " of its onboarding file), "
         + c("identity_name") + "; a container agent's " + c("identity_id") + ", " + c("client_id") + " (its " + c("AZURE_CLIENT_ID")
         + "), " + c("container_app_name") + ", " + c("test_job_name") + " and " + c("gateway_key_secret_uri") + " (the versionless URI "
         "of its gateway key: its " + c("GATEWAY_KEY_SECRET_URI") + f", {adr(53)}); a Foundry agent's project name, ID and endpoint, its "
         "connection name (the connection is created by its onboarding state) and " + c("model_references")],
        [c("key_vault"), "the landing zone's Key Vault: " + c("id") + ", " + c("name") + ", " + c("uri") + " and "
         + c("private_endpoint_name") + "; the keys in it are written by aiplz-gateway-config, never by the template"],
        [c("probe_identity_id"), "the test job's second identity (never onboarded; T4)"],
        [c("probe_identity_principal_id"), "object ID of the probe identity: must appear in no onboarding file"],
        [c("probe_identity_client_id"), "the test job's " + c("PROBE_CLIENT_ID")],
        [c("container_app_environment_id"), "infra/container-agents.tf: every agent's app and job; null while runtime_enabled is false"],
        [c("container_app_environment_default_domain"), "default domain of the environment; null while runtime_enabled is false"],
        [c("log_analytics_workspace_id"), f"the landing zone's workspace (Container Apps logs, {adr(31)})"],
        [c("telemetry_env"), "every container's environment (a " + c('dynamic "env"') + " block): the telemetry contract, sensitive "
         f"because of the connection string ({adr(49)})"],
        [c("resource_group_name"), "the input, passed through for the agents' apps and jobs"],
        [c("foundry"), "null without a Foundry agent; else the Foundry resource's " + c("account_name") + ", the setup and, for "
         + c("standard") + ", the stores its projects share"],
    ])
    # not in data.py yet: agent-staff-assistant/infra/outputs.tf (release v1.0.0).
    troot = table(["Output (infra/outputs.tf)", "Used for"], [
        [c("landing_zone_attachment"), "the landing-zone file " + c("onboarding/<env>/landing-zones/sta.yaml") + ": landing_zone, env, "
         f"owner_group, data_boundary and network.vnet_id ({pg('08')})"],
        [c("onboarding"), "one entry per agent of the environment, its file " + c("onboarding/<env>/<agent>.yaml") + ": app, kind ("
         + c("app") + " or " + c("foundry-project") + "), landing_zone, callers, models and data_classification; the gateway operator "
         "adds limits and content_safety"],
        [c("agents"), "the pipelines: per agent its kind and code, a container agent's app and job names, FQDN, image, "
         + c("runtime_active") + " and " + c("gateway_key_secret_uri") + " (where it reads its key, never the key), a Foundry agent's "
         "project (for T12)"],
        [c("probe_identity_principal_id"), "must appear in no onboarding file (T4)"],
        [c("vnet_id") + " · " + c("vnet_name") + " · " + c("resource_group_name"), "the landing zone's VNet and resource group"],
        [c("runtime_active"), "true while at least one agent's app and job exist"],
        [c("foundry"), "the landing zone's Foundry resource; null without a Foundry agent in the environment"],
    ])
    # not in data.py yet: the staff assistant's settings, from agent-staff-assistant/infra/container-agents.tf and
    # agents/staff-assistant/staff_assistant/config.py.
    foundry_host = f"{rd['foundry']}.cognitiveservices.azure.com"
    tcfg = table(["Variable", "Value (dev)", "Set for", "Note"], [
        [c("GATEWAY_URL"), c(f"https://{rd['apim_host']}"), "app, job", "the gateway host; the SDK adds /openai (a trailing /openai is accepted)"],
        [c("GATEWAY_AUDIENCE"), c("api://app-aigw-dev"), "app, job", "the token scope is &lt;audience&gt;/.default, never Cognitive Services"],
        [c("AZURE_CLIENT_ID"), "client ID of " + c(rd["app_identity"]), "app, job", "selects the agent's own user-assigned identity"],
        [c("GATEWAY_KEY_SECRET_URI"), c(f"https://{rd['key_vault']}.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant"), "app, job",
         "where the agent reads its gateway key at run time (versionless: always the current key); the URI, never the key"],
        [c("CHAT_DEPLOYMENT"), c("gpt-5-mini"), "app, job", "deployment in the environment's Foundry account"],
        [c("EMBEDDING_DEPLOYMENT"), c("text-embedding-3-small"), "app, job", "deployment in the environment's Foundry account"],
        [c("OPENAI_API_VERSION"), c("2024-10-21"), "app, job", "the GA spec the gateway's API is imported from"],
        [c("TOP_K"), c("3"), "app", "snippets sent with each question (1–12): the agent's own setting in infra/agents.tf"],
        [c("OTEL_SERVICE_NAME"), c("staff-assistant") + " · " + c("staff-assistant-smoke"), "app · job", "the agent's name, the container's own"],
        [c("APPLICATIONINSIGHTS_CONNECTION_STRING"), "from " + c(rd["appi"]), "app, job",
         "telemetry_env (the template): an identifier, not a credential; ingestion uses the agent's identity (local auth off)"],
        [c("ENABLE_INSTRUMENTATION"), c("true"), "app, job", "telemetry_env: Agent Framework spans (agent run, chat call, tools)"],
        [c("ENABLE_SENSITIVE_DATA"), c("false"), "app, job", "telemetry_env: no message content in the agent's spans; the agent forces it off anyway"],
        [c("OTEL_RESOURCE_ATTRIBUTES"), c("deployment.environment=dev,service.namespace=agent-sta"), "app, job", "telemetry_env: the environment and the landing zone on every span"],
        [c("PROBE_CLIENT_ID"), "client ID of " + c(rd["probe_identity"]), "job", "the second identity, for T4"],
        [c("FOUNDRY_HOST"), c(foundry_host), "job", "T8 tries it directly (the account's custom subdomain is its name)"],
        [c("GATEWAY_SUBNET_CIDR"), c(GW_SNET["dev"]), "job", "the smoke DNS check: the gateway host must resolve inside it"],
        [c("SMOKE_ENVIRONMENT"), c("dev"), "job", "environment under test"],
        [c("T5_MAX_REQUESTS"), c("30"), "job", "upper bound of requests T5 sends while waiting for the 429"],
        [c("APP_URL"), "https://&lt;the app's internal FQDN&gt;", "job", "the app check"],
    ])
    tree = f"""agent-staff-assistant/              the staff assistant workload (code sta)
├── agents/                          one folder per container agent
│   └── staff-assistant/             the staff assistant (code asst)
│       ├── Dockerfile               multi-stage, Python 3.12 slim, non-root; built from this folder
│       ├── pyproject.toml           ruff + pytest settings
│       ├── requirements.in / .txt   direct pins / full hash lock (+ requirements-dev.in / .txt)
│       ├── data/
│       │   └── policies.yaml        the 12 synthetic policy snippets
│       ├── staff_assistant/
│       │   ├── config.py            settings from environment variables (table above)
│       │   ├── knowledge.py         the snippets
│       │   ├── guard.py             refuses clinical and patient questions (ADR-043)
│       │   ├── retrieval.py         cosine similarity, no vector store (ADR-046)
│       │   ├── gateway.py           token for api://app-aigw-<env>, gateway key from Key Vault, one client (ADR-042)
│       │   ├── agent.py             the Microsoft Agent Framework agent
│       │   ├── service.py           guard → retrieve → answer
│       │   ├── api.py               POST /v1/ask · GET /healthz · GET /readyz
│       │   └── telemetry.py · main.py · __main__.py · __init__.py
│       ├── smoke/                   package smoke: the test job runs python -m smoke
│       └── tests/                   pytest with fakes, no network
├── infra/
│   ├── main.tf                  module "landing_zone": …aiplz-platform//modules/agent-landing-zone?ref={X.RELEASE}
│   ├── agents.tf                the workload's agents map (kind, code, data_classification, models) and data_boundary
│   ├── container-agents.tf      per container agent: its app and test job, with telemetry_env and GATEWAY_KEY_SECRET_URI
│   ├── outputs.tf               landing_zone_attachment, onboarding (per agent), agents, …
│   ├── data.tf · locals.tf · providers.tf · terraform.tf · variables.tf
│   ├── environments/            dev.tfvars (10.60.4.0/22) · prod.tfvars (10.60.20.0/22)
│   └── tests/                   infra.tftest.hcl · template.tftest.hcl
├── tests/
│   └── test_workload.py         infra/agents.tf, the pipelines' agent lists and agents/ in step
├── pipelines/
│   ├── agent-staff-assistant-ci.yml
│   ├── agent-staff-assistant-cd.yml
│   ├── agent-staff-assistant-up.yml     after lab-up's lab_prove_<env> (ADR-047)
│   ├── agent-staff-assistant-down.yml   nightly 01:30 UTC: runtime off
│   └── stages/                  build.yml · deploy.yml · smoke-test.yml, for every agent (also used by -up and -down)
├── docs/adr/                    ADR-042 … ADR-046
└── Makefile · pyproject.toml · README.md"""
    comp = {r[0]: r for r in X.COMPROMISES}
    lp = labprod([
        comp["Container images"],
        ("Agent runtime", "our own Python container agents on Container Apps, calling the private gateway with token and gateway key; "
         "optionally Foundry prompt agents through the gateway's Foundry entrance (the project's identity and its gateway key), basic setup",
         f"the same; Foundry prompt agents in the standard setup with private networking, a WAF in front of the Foundry entrance ({adr(7)}, {adr(50)})"),
        comp["Secrets"],
        comp["Telemetry"],
        comp["Egress control"],
        comp["Subscriptions"],
        ("Front end", "none: questions come from the test job inside the VNet", "a portal or Teams app reaching the internal app through the hospital network"),
    ])
    below = f"""<h2>Landing zone values</h2>{vals}
<h2>Template module interface</h2>
<p><code>aiplz-platform/modules/agent-landing-zone</code>, released by the git tag <code>{X.RELEASE}</code>; the workload repository pins it in <code>infra/main.tf</code>
and fetches it across projects (its build identity is a Reader of <code>{X.ADO['project']}</code>, {adr(47)}).
From the module's <code>variables.tf</code> and <code>outputs.tf</code>.</p>
<h3>Inputs</h3>{tin}<h3>Outputs</h3>{tout}
<h3>The workload's own outputs</h3>
<p>What <code>agent-staff-assistant/infra/outputs.tf</code> makes of the module's outputs: the two kinds of onboarding file, filled in
({pg("08")}), and what the pipelines read from the state.</p>{troot}
<div class="callout"><b>The role assignments the template makes.</b> AcrPull for each container agent's identity on the registry, Network
Contributor for <code>id-aiplz-gwcfg-apply-&lt;env&gt;</code> on the VNet, and Monitoring Metrics Publisher for each container agent's
identity on the platform App Insights; with a Foundry agent in the standard setup also its project identity's Cosmos DB Operator, Storage Blob Data Contributor,
Search Index Data Contributor and Search Service Contributor on the landing zone's own stores (plus Cosmos DB's own data-plane Built-in
Data Contributor). Contributor cannot create role assignments, so the bootstrap gives <code>id-agent-sta-apply-&lt;env&gt;</code> Role
Based Access Control Administrator on its resource group and on the registry, with an {term("ABAC condition")} that allows only AcrPull,
Network Contributor and those four store roles, never a Cognitive Services role; on <code>rg-aiplz-mon-&lt;env&gt;-eus2</code> it may
grant only Monitoring Metrics Publisher ({adr(26)}, {adr(30)}, {adr(50)}, {pg("06")}). The workload repository grants no role itself.
The template grants nothing on the Key Vault: gateway-config's right to write the keys comes from the bootstrap, and each agent's right to
read its own key from its onboarding state ({adr(53)}).</div>
<h2 id="gateway-key">The gateway key in the landing zone</h2>
<p><b>The core fact.</b> Every call to the gateway carries the agent's token and its own {term("gateway key")}, an APIM
{term("subscription key")} of its own {term("APIM product")} ({adr(53)}). The token is the staff badge (who you are); the key is the door
code (which door is yours). The gateway opens only when both are valid and belong to the same caller ({term("key binding")}, {pg("06")}).</p>
{table(["Part", "Name (dev)", "What it does"], [
    [term("Key Vault"), c(KV), "one per landing zone: Standard, RBAC authorisation, public network access off, firewall Deny with no "
     "bypass, purge protection on, soft delete 7 days; always on, like the VNet and the identities"],
    ["Private endpoint", c(KV_PE) + " in snet-pe", "the agents reach the vault only here; nsg-agent-sta-aca allows 443 to snet-pe and "
     "nsg-agent-sta-pe lets only snet-aca in"],
    ["DNS record", c(DNS_KV[0]), "the zone lives in the hub; the landing-zone attachment links it to the landing zone's VNet and "
     f"writes {E(DNS_KV[2])} from the endpoint's address ({pg('08')})"],
    ["Secret", c("aiplz-gateway-key-staff-assistant"), "written by the agent's onboarding state over the ARM management plane; read only "
     "by " + c(rd["app_identity"]) + " (Key Vault Secrets User on that secret)"],
    ["Template output", c("agents[<name>].container.gateway_key_secret_uri"), "versionless, so the agent always reads the current key; "
     "infra/container-agents.tf sets it as " + c("GATEWAY_KEY_SECRET_URI") + " on the app and its test job"],
])}
<p>The agent reads the secret at run time with its own identity (a token for <code>https://vault.azure.net</code>), through the private
endpoint, keeps the key in memory and sends it as the header <code>api-key</code>: one Azure OpenAI client adds it to every call, for the
embeddings and for Agent Framework ({adr(42)}). When the key is rotated, the next call gets 401 <code>subscription_key_invalid</code>; the
agent reads the secret once more and retries, with no restart and no new revision. Until its onboarding file merges, the secret does not
exist and the agent's calls fail with its own code <code>gateway_key_unavailable_404</code>.</p>
<p><b>Why not a Container Apps Key Vault reference?</b> An agent is deployed before its onboarding file merges, and a reference to a secret
that does not exist yet fails the revision. Microsoft's pages do not cover references to a vault with public access off, and a reference
picks up a new key only within 30 minutes; the run-time read follows a rotation at the next refused call.</p>
<h2 id="telemetry">The telemetry contract: every container traced by default</h2>
<p>The template owns it ({adr(49)}, {term("telemetry contract")}): every container agent of a landing zone sends its OpenTelemetry to the platform
App Insights <code>appi-aiplz-&lt;env&gt;-eus2</code>, which is workspace-based, so its data sits in the central workspace next to the
gateway's. The output <code>telemetry_env</code> is the environment every container sets; <code>infra/container-agents.tf</code> passes
it to every agent's app and smoke job unchanged:</p>
{cmd(TELEMETRY_HCL, "agent-staff-assistant/infra/container-agents.tf — excerpt (every app and job)")}
{table(["Variable", "Value", "Why"], [
    [c("APPLICATIONINSIGHTS_CONNECTION_STRING"), "the platform App Insights", "an identifier: ingestion uses the agent identity's Entra token"],
    [c("ENABLE_INSTRUMENTATION"), c("true"), "Agent Framework spans (agent runs, chat calls, tools)"],
    [c("ENABLE_SENSITIVE_DATA"), c("false"), "no message content in the agents' spans: inside an agent the text is the unmasked original"],
    [c("OTEL_RESOURCE_ATTRIBUTES"), c("deployment.environment=<env>,service.namespace=agent-<code>"), "the environment and the landing zone on every span"],
])}
<p><code>OTEL_SERVICE_NAME</code> stays with each container: the agent's name, and <code>&lt;agent&gt;-smoke</code> for its job. An
agent's calls to the gateway carry W3C trace context, so App Insights shows one transaction per question: the agent's request, its agent
and tool spans, the gateway call and the gateway's masked prompt and
completion traces ({pg("10", "10 · Observability", "traces")}, {pg("11")}). The module's tests assert the contract: the role, every
<code>telemetry_env</code> value and no service name.</p>
<h2 id="foundry">Foundry agents: prompt agents through the gateway (optional)</h2>
<p>A workload can have {term("prompt agent", "Foundry prompt agents")} as well as, or instead of, container agents ({adr(50)}, {adr(52)}). The
platform is <b>new Microsoft Foundry only</b>: a {term("Foundry resource")} (<code>Microsoft.CognitiveServices/accounts</code>, kind
AIServices, project management on) with a {term("Foundry project")} per Foundry agent as its children, and Foundry Agent Service v2; no
Azure Machine Learning hub or workspace, which Azure Policy denies ({adr(36)}). With an agent of kind <code>foundry</code> in the map, the
template adds the first two; the third comes with the project's onboarding file:</p>
{table(["Resource", "Name (dev)", "What it does"], [
    ["Foundry resource", c("aif-agent-sta-dev-eus2-<sfx>"), "one per landing zone, created with its first Foundry agent; no model "
     "deployment (Azure Policy denies them outside the platform); local auth off; its own endpoint public but closed by network rules "
     "except " + c("allowed_ip_ranges") + " (the portal, T12)"],
    ["Foundry project", c(rd["foundry_project"]), "one per Foundry agent (here staff-assistant-foundry, code fdry): system-assigned "
     "identity, the caller of its onboarding file of kind " + c("foundry-project") + f" ({pg('08')})"],
    [term("project connection", "Project connection") + " (by the onboarding state)", c("aiplz-gateway"), "in each project, created by "
     "the project's onboarding state in aiplz-gateway-config, not by the template, because it carries the project's gateway key (custom "
     f"header api-key, write-only, {adr(53)}): category ApiManagement, target "
     + c("https://<apim>.azure-api.net/foundry/openai") + ", the project's managed identity with audience " + c("api://app-aigw-dev")
     + ", deployment in the path, static models: agents name a model " + c("aiplz-gateway/gpt-5-mini")
     + ". That the custom header reaches the gateway is not proven on a deployment yet: confirm it on your first build (T12)"],
])}
<p>The agents' model calls come from Microsoft's {term("managed agent inference plane")} to the gateway's {term("Foundry entrance")}, then
pass the same registry, limits, masking (tool calls too) and masked traces as a container agent's. The projects are not connected to App
Insights: Foundry's own tracing would record prompts, answers and tool arguments in clear text; the gateway's masked traces are the record (a
workload that needs Foundry traces uses a dedicated App Insights whose content table only Privileged Monitoring Data Reader can read).</p>
{table(["foundry_setup", "Agent state", "Extra resources"], [
    [c("basic") + " (default)", "Microsoft-managed storage, kept 60 days", "none"],
    [c("standard"), "in this landing zone, so conversations with PHI stay in our tenant; production requires it for confidential and "
     "highly_confidential agents", "Cosmos DB (serverless), Storage and AI Search, Entra only, shared by the landing zone's projects and "
     "named on each as its " + term("capability settings") + " (documentStore, blobStore, vectorStore); each project identity's roles on them"],
])}
<p>In <code>agent-staff-assistant</code> there is none: the entry <code>staff-assistant-foundry</code> in <code>infra/agents.tf</code> is
commented out. Adding it for dev and proving it with {test_link("T12")}: {pg("12", "12 · a Foundry agent", "foundry")}.</p>
<h2>The staff assistant's configuration (environment variables)</h2>
<p>Set by <code>infra/container-agents.tf</code> (the settings every agent shares, the agent's own settings from the map, the telemetry
contract) and read by <code>agents/staff-assistant/staff_assistant/config.py</code> (the test job reads its own in
<code>agents/staff-assistant/smoke/config.py</code>). None is a secret. <code>config.py</code> also has defaults it is not given here:
<code>MAX_COMPLETION_TOKENS</code> 800 and <code>PORT</code> 8080. The agent refuses to start if <code>GATEWAY_KEY</code>, <code>OPENAI_API_KEY</code>,
<code>AZURE_OPENAI_API_KEY</code> or <code>AZURE_OPENAI_AD_TOKEN</code> is set: its key comes only from Key Vault.</p>{tcfg}
<h2>Layout of agent-staff-assistant</h2><pre>{E(tree)}</pre>
<h2>Lab and production</h2>{lp}
<p><b>Next:</b> {pg("08")} — how this landing zone is attached to the gateway.</p>"""
    return page("07-agent-landing-zone.html", "Agent landing zone",
                "One landing zone per agent workload, per environment: the template module, the internal Container Apps environment with each "
                "container agent's app and test job, an identity per agent, the Key Vault with each agent's gateway key, the optional "
                "Foundry agent, the shared registry, the one link to the AI hub — and how the staff assistant answers a question.",
                d, steps, boxes=("rg", "vnet", "snet", "zone"), flows=("data", "id", "peer", "mgmt", "log", "blocked"), notes=notes,
                learn=[f"What an agent workload is, and what its landing zone shares and keeps per agent ({adr(52)})",
                       "What the platform's template creates and what the workload repository adds (and what onboarding adds later)",
                       "The template's inputs and outputs, the workload's own outputs and the staff assistant's environment variables",
                       "How an agent pulls its image, gets its token and reads its own gateway key from the landing zone's Key Vault "
                       f"({adr(53)})",
                       "The telemetry contract: every container agent traced by default, without message text in its own spans",
                       "How the staff assistant answers: 12 snippets embedded at start-up, ranked per question, gpt-5-mini through the gateway",
                       "A Foundry agent of the same workload: prompt agents on new Microsoft Foundry, through the gateway's Foundry entrance (ADR-050)",
                       f"How the test job proves the private path ({test_link('T1')}, {test_link('T3')}, {test_link('T14')}, "
                       f"{test_link('T4')}, {test_link('T8')})"],
                below=below,
                sources=f"Values: data.py (NET, RES, SHARED, APP, NSG, DNS, REPOS) · code: aiplz-platform/modules/agent-landing-zone (key-vault.tf, "
                        f"network.tf, telemetry.tf, variables.tf, outputs.tf, README), agent-staff-assistant (infra/agents.tf, container-agents.tf, "
                        f"outputs.tf, pipelines/, agents/staff-assistant/staff_assistant/config.py, gateway.py and telemetry.py) · decisions {adr(7)}, "
                        f"{adr(12)}, {adr(15)}, {adr(23)}, {adr(26)}, {adr(31)}, {adr(42)}–{adr(46)}, {adr(47)}, {adr(49)}, {adr(50)}, {adr(52)}, {adr(53)}.")


# not in data.py yet: agent-staff-assistant/infra/container-agents.tf, the telemetry contract in each container (verbatim, comment kept).
TELEMETRY_HCL = """\
      # The template's telemetry contract. Sensitive as a whole (the connection string, an identifier rather than a
      # credential: ingestion uses the app identity), so plans hide it.
      dynamic "env" {
        for_each = module.landing_zone.telemetry_env
        content {
          name  = env.key
          value = env.value
        }
      }"""
# not in data.py yet: the pipeline files (paths in each repository).
PIPE_FILE = {"aiplz-platform-ci": "pipelines/aiplz-platform-ci.yml", "aiplz-platform-cd": "pipelines/aiplz-platform-cd.yml",
             "lab-up": "pipelines/lab-up.yml", "lab-down": "pipelines/lab-down.yml",
             "aiplz-gateway-config-ci": "pipelines/aiplz-gateway-config-ci.yml",
             "aiplz-gateway-config-cd": "pipelines/aiplz-gateway-config-cd.yml",
             "agent-staff-assistant-ci": "pipelines/agent-staff-assistant-ci.yml",
             "agent-staff-assistant-cd": "pipelines/agent-staff-assistant-cd.yml",
             "agent-staff-assistant-up": "pipelines/agent-staff-assistant-up.yml",
             "agent-staff-assistant-down": "pipelines/agent-staff-assistant-down.yml"}
# not in data.py yet: excerpts of the pipeline code, release v1.0.0 (each kept line verbatim; … marks lines left out).
LABUP_YAML = """\
trigger: none
pr: none

parameters:
  - name: environment
    displayName: Environment
    type: string
    values: [dev, prod]
  - name: platformOnly
    displayName: Platform only (first build, guide 2.5)
    type: boolean
    default: false
…
stages:
  - stage: lab_up_${{ parameters.environment }}
    displayName: lab-state = up (${{ parameters.environment }})
    dependsOn: []
    jobs:
      - template: templates/jobs/lab-state.yml
        parameters:
          environment: ${{ parameters.environment }}
          state: up
          platformAlias: self

  - template: stages/deploy.yml
    parameters:
      environment: ${{ parameters.environment }}
      dependsOn:
        - lab_up_${{ parameters.environment }}

  - ${{ if eq(parameters.platformOnly, false) }}:
      - template: pipelines/stages/deploy.yml@gwcfg
      …
      # Proves the gateway's public access matches its switch and the private API refuses the internet (ADR-050), and is
      # the agents' signal: their <repo>-up pipelines trigger on this stage's success (stage filter). failed() covers
      # the whole dependency graph (Learn, Expressions, "failed"), so a failed platform or gateway-config stage skips it
      # and no agent deploys against a half-built gateway; stages skipped for having no changes do not.
      - stage: lab_prove_${{ parameters.environment }}
        displayName: T2 + T9 from outside (${{ parameters.environment }})
        dependsOn:
          - plan_platform_${{ parameters.environment }}_gateway
          - apply_platform_${{ parameters.environment }}_gateway
          - plan_gwcfg_${{ parameters.environment }}_landing_zone_orphans
          - apply_gwcfg_${{ parameters.environment }}_landing_zone_orphans
        condition: and(not(failed()), not(canceled()))
        …
              - bash: >-
                  python3 "$(Pipeline.Workspace)/s/aiplz-platform/scripts/t2_public_refused.py"
                  --suffix "$(NAME_SUFFIX)" --environment ${{ parameters.environment }} --location "$(LOCATION)" --require-up
                displayName: T2 the internet gets nothing without a gateway key"""
# not in data.py yet: the smoke stage's job name, agent-staff-assistant/pipelines/stages/smoke-test.yml (verbatim line).
SMOKE_YAML = """\
          - template: pipelines/templates/jobs/container-app-job.yml@platform
            parameters:
              name: smoke_${{ replace(replace(agent, '-', '_'), ':', '_') }}
              displayName: Smoke test of ${{ agent }} in ${{ parameters.environment }} (T1, T3-T6, T8, T11, T14 for the staff assistant)"""
LABDOWN_YAML = """\
schedules:
  - cron: "0 2 * * *"
    displayName: Nightly lab-down (both environments)
    branches:
      include: [main]
    always: true # run even when main has not changed (otherwise Azure DevOps skips the schedule)

parameters:
  - name: environment
    displayName: Environment
    type: string
    default: both
    values: [both, dev, prod]
  - name: force
    displayName: Tear down even if lab-state says down
    type: boolean
    default: false
…
stages:
  # Independent chains: a failure in one environment does not stop the other's teardown.
  - ${{ if in(parameters.environment, 'both', 'dev') }}:
      - template: stages/lab-down-env.yml
        parameters:
          environment: dev
          force: ${{ parameters.force }}
  …"""
AGENTUP_YAML = """\
parameters:
  - name: environment
    displayName: Environment (auto = the one lab-up brought up; dev when run by hand)
    type: string
    default: auto
    values: [auto, dev, prod]

resources:
  repositories:
    - repository: platform
      type: git
      name: ai-platform/aiplz-platform
      ref: refs/heads/release/v1 # protected release branch: prod's branch check refuses a tag (ADR-047)
  …
  pipelines:
    - pipeline: labUpDev
      project: ai-platform
      source: '\\aiplz-platform\\lab-up'
      trigger:
        branches:
          include: [main]
        stages: [lab_prove_dev]
    - pipeline: labUpProd
      project: ai-platform
      source: '\\aiplz-platform\\lab-up'
      trigger:
        branches:
          include: [main]
        stages: [lab_prove_prod]
…
      - template: pipelines/templates/stages/env-gate.yml@platform
        parameters:
          stageName: agent_gate_dev
          …
          ${{ if eq(parameters.environment, 'auto') }}:
            condition: ne(variables['Resources.TriggeringAlias'], 'labUpProd')
…"""
STACK_YAML = """\
  - stage: plan_${{ parameters.stageId }}
    …
    ${{ else }}:
      condition: and(not(failed()), not(canceled()), ${{ parameters.condition }}, eq(dependencies.${{ parameters.gateStage }}.outputs['gate.check.isUp'], 'true'))
  …
  - ${{ if eq(parameters.apply, true) }}:
      - stage: apply_${{ parameters.stageId }}
        displayName: Apply ${{ parameters.displayName }}
        dependsOn: plan_${{ parameters.stageId }}
        # Not succeeded(): at stage level a skipped stage further up the chain (an unchanged stack's apply) makes it
        # false, which would skip every later apply. Ask for this plan's own result.
        condition: and(not(failed()), not(canceled()), in(dependencies.plan_${{ parameters.stageId }}.result, 'Succeeded', 'SucceededWithIssues'), eq(dependencies.plan_${{ parameters.stageId }}.outputs['plan.plan.hasChanges'], 'true'))"""
PROBE_HCL = """\
data "azapi_resource" "existing" {
  type                   = "Microsoft.ApiManagement/service@2024-05-01"
  …
  ignore_not_found       = true
  …
}

locals {
  apim_exists                   = data.azapi_resource.existing.exists
  public_network_access_enabled = !local.apim_exists || var.public_network_access_enabled
}"""
# not in data.py yet: the shared pipeline templates (aiplz-platform/pipelines/templates, released by the tag X.RELEASE).
TEMPLATES = [
    ("stages/terraform-stack.yml", "stages", "plan stage + apply stage for one Terraform root in one environment; the apply stage runs only when the saved plan has changes (ADR-033)"),
    ("stages/env-gate.yml", "stages", "gate stage: reads the lab-state tag; later stages read gate.check.isUp and skip a down environment (ADR-029)"),
    ("jobs/terraform-plan.yml", "jobs", "the read-only plan identity plans (-lock=false), publishes the saved plan as an artifact and sets hasChanges"),
    ("jobs/terraform-apply.yml", "jobs", "deployment job on <repo>-<env>: applies exactly the saved plan, then re-plans while maxPasses > 1 (the gateway's pass 2, ADR-035)"),
    ("jobs/terraform-destroy.yml", "jobs", "plain teardown job, never an environment, so it never waits for an approval (ADR-028)"),
    ("jobs/env-gate.yml", "jobs", "the gate job behind stages/env-gate.yml"),
    ("jobs/lab-state.yml", "jobs", "writes lab-state with the platform apply identity: up first in lab-up, down last in lab-down"),
    ("jobs/container-app-job.yml", "jobs", "starts the in-VNet smoke-test job through ARM, waits ≤ 15 min, prints its logs, fails unless it succeeded"),
    ("jobs/validate.yml", "jobs", "CI without Azure: fmt, init -backend=false, validate, tflint, terraform test, checkov"),
    ("steps/checkout.yml · azure-cli.yml · install-terraform.yml · git-auth.yml", "steps",
     "fixed checkout paths; AzureCLI@2 signed in as one pipeline identity (OIDC for Terraform); pinned, checksum-verified Terraform; "
     "git access to module sources at a tag"),
]


# =============================================================================================== 09
def p09():
    # Row 1 (repos, pipelines, connections, Azure) holds two Azure DevOps projects (ADR-047): the platform team's on top, the
    # agent workload's below. Rows 2-4 sit DY lower than they would with one project.
    H1, DY = 610, 180
    d = D(1780, 1420)
    prj = {p_["name"]: p_ for p_ in X.ADO["projects"]}
    pp, pa = prj[X.ADO["project"]], prj[X.ADO["agent_project"]]
    PY, PH, AY, AH = 66, 282, 356, 204          # project boxes: platform top + height, agent top + height (every column)
    prow = lambda i: 108 + 40 * i if i < 6 else 398 + 40 * (i - 6)   # pipeline row i (6 platform, then 4 agent)
    srow = lambda i: 108 + 40 * i if i < 4 else 398 + 40 * (i - 4)   # connection row i (4 platform, then 2 agent)
    # ------------------------------------------------------------------ row 1: repos, pipelines, connections, Azure
    d.node("eng", 20, 112, "user", "You", val="any persona", sub="branch → PR", w=135, h=74,
           props=[("Plays", "every persona in the lab (page 02)")])
    d.container("repos", 170, 25, 350, H1, "plain", "Azure Repos", icon="repo", val="3 repos · 2 projects · main only",
                props=[("Organisation", X.ADO["org"]), ("Projects", f"{pp['name']} (platform team), {pa['name']} (the staff assistant workload's team, ADR-047, ADR-052)"),
                       ("Branching", "trunk-based (ADR-016)"), ("Branch policies", "aiplz-platform/bootstrap/devops-branch-policies.tf")])
    d.container("prj-pr", 178, PY, 334, PH, "zone", f"Project {pp['name']}", val="platform team · 2 repos · 6 pipelines",
                props=[("Team", pp["team"]), ("Repositories", ", ".join(pp["repos"])), ("Created", pp["how"]), ("People", pp["people"])])
    d.container("prj-ar", 178, AY, 334, AH, "zone", f"Project {pa['name']}", val="workload sta · vended by the bootstrap",
                props=[("Team", pa["team"]), ("Repositories", ", ".join(pa["repos"])), ("Created", pa["how"]), ("People", pa["people"]),
                       ("Job scope", "limited to this project; its build identity reads aiplz-platform (ADR-047)")])
    rl = [("reviewers: Platform engineers", "+ Security on network paths · CI must pass"),
          ("reviewers: Gateway operators", "+ Security on /onboarding/* · CI must pass"),
          ("reviewers: Workload team", "CI must pass")]
    repo_pipes = {r["name"]: [p[0] for p in X.PIPELINES if p[1] == r["name"]] for r in X.REPOS}
    ry = [108, 194, 398]
    for i, r in enumerate(X.REPOS):
        y = ry[i]
        d.container(f"r-{i}", 185, y, 320, 78, "plain", r["name"], icon="repo", val=r["group"],
                    props=[("Project", r["project"]), ("Persona", r["persona"]), ("Pipelines", ", ".join(repo_pipes[r["name"]])),
                           ("State", r["state"]), ("Reviewers", r["reviewers"]), ("Change cadence", r["cadence"]), ("Blast radius", r["blast"])])
        d.lines(197, y + 52, list(rl[i]), "t-small", gap=13)
    d.lines(190, 292, ["Readers here: grp-agent-sta-devs (onboarding PRs", "into aiplz-gateway-config) and the agent-sta Build",
                       "Service (templates, module sources, lab-up)"], "t-small", gap=14)
    d.lines(190, 496, ["Contributors: grp-agent-sta-devs", "Readers: platform engineers, Security",
                       "Job scope: this project only"], "t-small", gap=14)
    d.lines(185, 580, ["Branch policy on main, every repo (bootstrap):", "no direct push · PR + 1 reviewer · CI build validation",
                       "solo lab: you approve your own PRs (not Security's)", "Azure Repos: CI runs from the policy, not YAML pr:"], "t-small", gap=15)

    d.container("pipes", 540, 25, 470, H1, "plain", "Azure Pipelines (YAML)", icon="pipeline",
                val="10 pipelines in 2 projects · ubuntu-latest, Microsoft-hosted",
                props=[("Agents", X.ADO["agents"]), ("Grant", X.ADO["grant"]),
                       ("Checked offline", f"{PIPE_CHECK} (release {X.RELEASE})")])
    d.container("prj-pp", 548, PY, 454, PH, "zone", f"Project {pp['name']}", val="6 pipelines · lab-up and lab-down know no agent",
                props=[("Pipelines", ", ".join(n for n, *_ in X.PIPELINES if X.PROJECT_OF[n] == pp["name"]))])
    d.container("prj-pa", 548, AY, 454, AH, "zone", f"Project {pa['name']}", val="4 pipelines, folder agent-staff-assistant",
                props=[("Pipelines", ", ".join(n for n, *_ in X.PIPELINES if X.PROJECT_OF[n] == pa["name"])),
                       ("New team", "the same four, named <repo>-ci/-cd/-up/-down; no platform template changes")])
    pv = {"aiplz-platform-ci": "PR · fmt, validate, tflint, checkov, test · plan dev + prod",
          "aiplz-platform-cd": "merge · governance → gate → dev → gate → prod",
          "lab-up": "manual · dev|prod · platformOnly · platform → gwcfg → T2 + T9",
          "lab-down": "02:00 UTC + manual · both | dev | prod · force · no approval",
          "aiplz-gateway-config-ci": "PR · check_onboarding.py · validate · plan dev + prod",
          "aiplz-gateway-config-cd": "merge · zones → agents → apis → removed: dev → prod",
          "agent-staff-assistant-ci": "PR · per agent: ruff, pytest, docker build · plan",
          "agent-staff-assistant-cd": "merge · images once → dev + smoke → approval → prod",
          "agent-staff-assistant-up": "after lab-up's lab_prove_<env> · manual: auto | dev | prod",
          "agent-staff-assistant-down": "01:30 UTC + manual · both | dev | prod · runtime off"}
    # not in data.py yet: what ADR-053 adds to two pipelines (gateway keys, T14).
    pextra = {"aiplz-gateway-config-cd": [("Gateway keys", "each agent's state creates its APIM product and key, regenerates the key every "
                                                           "60 days or when key_generation rises in its onboarding file, and writes it to "
                                                           "the agent's Key Vault or Foundry connection; never into a plan, a state or a log (ADR-053)")],
              "agent-staff-assistant-cd": [("Smoke", "T14 too: the agent's token without its gateway key → 401 subscription_key_missing")],
              "lab-up": [("T2 step", "T2 the internet gets nothing without a gateway key")]}
    for i, (name, repo, trig, does) in enumerate(X.PIPELINES):
        d.row(f"p-{i}", 555, prow(i), "pipeline", name, val=pv[name], w=440,
              props=[("Project", X.PROJECT_OF[name]), ("Repo", repo), ("File", PIPE_FILE[name]), ("Trigger", trig), ("Does", does)]
              + pextra.get(name, []))
    d.lines(555, 582, [f"Shared templates: aiplz-platform/pipelines/templates (tag {X.RELEASE})",
                       "lab-up's lab_prove_<env> starts agent-staff-assistant-up (→ right)."], "t-small", gap=15)

    d.container("scs", 1030, 25, 320, H1, "plain", "Service connections", icon="lock", val="ARM · workload identity federation",
                props=[("Count", "6 patterns × dev, prod = 12"), ("Projects", f"{pp['connections']} in {pp['name']}, {pa['connections']} in {pa['name']}"),
                       ("Secrets", "none"), ("Details", "page 06")])
    d.container("prj-ps", 1038, PY, 304, PH, "zone", f"Project {pp['name']}", val=f"{pp['connections']} connections",
                props=[("Repositories", ", ".join(pp["repos"]))])
    d.container("prj-as", 1038, AY, 304, AH, "zone", f"Project {pa['name']}", val=f"{pa['connections']} connections",
                props=[("Repository", ", ".join(pa["repos"])), ("Federated credential subject", f"sc://{X.ADO['org']}/{pa['name']}/<connection>")])
    for i, (ident, sc, rights) in enumerate(PIDS):
        d.row(f"sc-{i}", 1045, srow(i), "lock", sc, val=f"→ {ident}", w=290,
              props=[("Signs in as", ident), ("Rights", rights)]
              + ([("Branch control", "the prod apply connections work only for runs of main; gateway-config's and the agents' also accept aiplz-platform's protected release/* branches, where their templates come from (ADR-028, ADR-054)")] if sc.endswith("-apply") else []))
    d.lines(1050, 284, ["platform + gateway-config, plan and apply", "lab-up and lab-down use these"], "t-small", gap=14)
    d.lines(1050, 494, ["used only by agent-sta's four pipelines;", f"subject sc://{X.ADO['org']}/{pa['name']}/…"], "t-small", gap=14)
    d.lines(1045, 582, ["× dev and prod = 12 connections, no secrets", "prod apply: only from main (branch control)"], "t-small", gap=15)

    d.container("az", 1370, 25, 390, H1, "sub", "sub-platform", icon="sub", val="what the pipelines change",
                props=[("Subscription", X.SUB["name"]), ("Region", X.SUB["region"])])
    d.node("arm", 1385, 75, "monitor", "Azure Resource Manager", val="public management API (ADR-010)", w=360,
           props=[("Reached from", "Microsoft-hosted agents over the internet"), ("Decision", "ADR-010")])
    ncont = len(X.SHARED["state_containers"])
    d.container("state", 1385, 152, 360, 53 + 31 * ncont, "rg", X.SHARED["state_sa"], icon="state", val="Entra-only · key <env>/<stack>.tfstate",
                props=[("Resource group", X.SHARED["rg_state"]), ("Access", "Blob Data Reader (plan) / Contributor (apply), per container"),
                       ("Keys", X.SHARED["state_key"]), ("Decision", "ADR-011")])
    owner = {r["state"]: r["name"] for r in X.REPOS}
    for i, cn in enumerate(X.SHARED["state_containers"]):
        d.row(f"st-{i}", 1400, 195 + 31 * i, "state", cn, w=330,
              props=[("Container", cn), ("Repo", owner.get(cn, "bootstrap: run from your laptop; only you have data rights (ADR-030)")),
                     ("Keys", X.SHARED["state_key"])])
    ya = 152 + 53 + 31 * ncont + 10
    d.node("acr", 1385, ya, "acr", X.SHARED["acr"], val="ACR Basic", sub="images by digest", w=175, h=74,
           props=[("SKU", X.SHARED["acr_sku"]), ("Push", "agent-staff-assistant-cd (AcrPush)"),
                  ("Tags", "staff-assistant:<BuildId>, then env-dev / env-prod move to the tested digest")])
    d.node("res", 1570, ya, "rg", "dev + prod resources", val="hub, APIM, Foundry", sub="agent landing zone", w=175, h=74,
           props=[("Map", "page 03"), ("dev", X.RES["dev"]["uptime"]), ("prod", X.RES["prod"]["uptime"])])
    d.text(1385, ya + 98, "dev and prod: up on demand, down at night (lab-state tag)", "t-small")
    d.text(1385, ya + 113, "Each project deploys only its own resource groups:", "t-small")
    d.text(1385, ya + 128, f"{pp['name']}: hub and gateway; {pa['name']}: the agent.", "t-small")

    # ------------------------------------------------------------------ row 2: trunk-based promotion
    d.container("promo", 20, 475 + DY, 1740, 260, "zone", "Trunk-based promotion — the same path in every repo (ADR-016)", icon="branch",
                val="one main branch · dev applies on merge · prod waits for approval · only saved plans are applied",
                props=[("Decision", "ADR-016 trunk-based promotion, ADR-033 saved-plan promotion"), ("No", "develop branch, release branches")])
    chain = [("n-pr", "branch", "Pull request", "short-lived branch → main", "branch policy starts CI"),
             ("n-ci", "test", "CI pipeline", "checks + plan dev and prod", "plan identities: read-only"),
             ("n-merge", "repo", "Merge to main", "1 reviewer + CI passed", "starts the CD pipeline"),
             ("n-dev", "pipeline", "dev: gate → plan → apply", "saved plan (ADR-033)", "skipped while dev is down"),
             ("n-pplan", "lock", "prod: gate → plan", "saved prod plan", "skipped while prod is down"),
             ("n-prod", "approval", "Approval → apply prod", "only if the plan changed", "approvers: table below")]
    cprops = {"n-pr": [("Branch", "short-lived feature branch"), ("Policy", "PR into main only")],
              "n-ci": [("Runs", "<repo>-ci as build validation"), ("Identity", "plan connections (read-only)"), ("Shows", "plan for dev and prod on the PR")],
              "n-merge": [("Needs", "1 reviewer (+ Security on its paths) and a green CI"), ("Comments", "must be resolved")],
              "n-dev": [("Gate", "templates/stages/env-gate.yml reads lab-state (ADR-029)"),
                        ("Plan", "plan identity, -lock=false, saved plan as an artifact, hasChanges"),
                        ("Apply", "deployment job on <repo>-dev (no approval): exactly the saved plan, only if it has changes")],
              "n-pplan": [("Gate", "lab-state of prod: a down prod is skipped before any approval is asked"),
                          ("Plan", "the prod plan identity saves the plan")],
              "n-prod": [(e, a) for e, a in X.ADO_ENVS if e.endswith("-prod")]
              + [("Apply", "the saved prod plan, with the prod apply connection"), ("Images", "the digest dev tested (ADR-012)")]}
    for i, (sid, ic, lab, val, sub) in enumerate(chain):
        d.node(sid, 40 + 240 * i, 530 + DY, ic, lab, val=val, sub=sub, w=205, h=74, props=cprops[sid])
    d.node("n-pass", 1490, 530 + DY, "lock", "Gateway: existence probe", val="new → created open; exists → closed", sub="the apply job re-plans: maxPasses 2",
           w=250, h=74,
           props=[("Probe", "a data lookup (azapi_resource, ignore_not_found) asks whether APIM exists"),
                  ("New gateway", "created with public access on: Azure refuses to create it closed"),
                  ("Existing gateway", "public access off; later runs never reopen it"),
                  ("Same run", "the apply job re-plans with the apply identity and applies again while changes remain"),
                  ("Proof", "T9 (dev and prod)"), ("Decision", "ADR-035 (made ADR-006 concrete)")])
    for i in range(5):
        d.flow(f"c{i}", [d.pt(chain[i][0], "r"), d.pt(chain[i + 1][0], "l")], "mgmt", speed=50)
    d.flow("c5", [d.pt("n-prod", "r"), d.pt("n-pass", "l")], "mgmt", speed=40)
    d.lines(40, 634 + DY, ["agent-staff-assistant-cd builds each agent's image once; the smoke tests run in dev first, then prod runs the same digests (ADR-012, ADR-023).",
                           "The read-only identity plans and saves the plan; a deployment job applies exactly that plan; no changes means no apply and no approval (ADR-033).",
                           "The gateway stack asks whether APIM exists: a new one is created open, then the same apply job re-plans and closes it, unless foundry_agents_enabled keeps it open (ADR-035, ADR-050, T9).",
                           "A gate stage reads the lab-state tag: a down environment is skipped with a warning before any approval; lab-up (and the agent's -up) applies the latest main later (ADR-029)."],
            "t-small", gap=17)

    # ------------------------------------------------------------------ row 3: lab-up / lab-down, then each agent's -up / -down
    y3 = 755 + DY
    d.container("up", 20, y3, 1140, 270, "plain",
                f"lab-up / lab-down ({pp['name']}) and agent-staff-assistant-up / -down ({pa['name']})", icon="pipeline",
                val="lab-up: dev | prod, platformOnly · lab-down: both | dev | prod, force · agent-staff-assistant-up: auto | dev | prod",
                props=[("lab-up", X.PIPELINES[2][3]), ("lab-down", X.PIPELINES[3][3]),
                       ("agent-staff-assistant-up", X.PIPELINES[8][3]), ("agent-staff-assistant-down", X.PIPELINES[9][3]),
                       ("Parameters", "lab-up: environment dev | prod, platformOnly (default false); lab-down: environment both | dev | prod "
                                      "(default both), force (default false); agent-staff-assistant-up: environment auto | dev | prod (default auto)"),
                       ("Run time", "10–15 min per environment, then the agent's -up")])
    ny = y3 + 75
    ups = [("u0", "tag", "lab-state = up", "tag on rg-aiplz-net", "first: gates see up",
            [("Stage", "lab_up_<env>"), ("Job", "templates/jobs/lab-state.yml, with the platform apply identity"), ("Why first", "every later gate reads it")]),
           ("u1", "pipeline", "platform <env>", "5 stacks · APIM ×2", "network → … → gateway",
            [("Template", "aiplz-platform pipelines/stages/deploy.yml"), ("Stacks", "network → monitoring → identity → ai-services → gateway (maxPasses 2)"),
             ("Connections", "sc-aiplz-platform-<env>-plan / -apply"), ("platformOnly", "the run ends after this stage; no agent is triggered")]),
           ("u2", "apim", "gateway-config <env>", "zones → agents → apis", "→ removed agents, zones",
            [("Template", "pipelines/stages/deploy.yml@gwcfg"),
             ("Order", "every landing-zone state → every agent state → apis → destroy the agent states, then the landing-zone states "
                       "whose file is gone (ADR-037, ADR-052)"),
             ("Last stages", "plan_gwcfg_<env>_landing_zone_orphans, apply_gwcfg_<env>_landing_zone_orphans"),
             ("Connections", "sc-aiplz-gateway-config-<env>-plan / -apply"),
             ("Needs", "each landing zone's VNet and each agent's identity, which survive lab-down (the workload's own CD created them)"),
             ("Gateway keys", "each agent's state rotates its key when 60 days have passed or key_generation rose, and writes the "
                              "new one (ADR-053)")]),
           ("u3", "internet", "T2 + T9 from outside", "lab_prove_<env>", "triggers each -up",
            [("Stage", "lab_prove_<env>"), ("T9", "scripts/t9_gateway_public_access.py, as the platform plan identity"),
             ("T2", "step \"T2 the internet gets nothing without a gateway key\": scripts/t2_public_refused.py from the hosted agent "
                    "on the internet; both entrances answer 401 subscription_key_missing"),
             ("Runs only if", "nothing before it failed: a half-built gateway triggers no agent"),
             ("Then", "its success starts agent-staff-assistant-up in agent-sta (pipeline resource, stage filter)")])]
    for i, (sid, ic, lab, val, sub, pr) in enumerate(ups):
        d.node(sid, 40 + 150 * i, ny, ic, lab, val=val, sub=sub, w=144, h=74, props=pr)
    for i in range(3):
        d.flow(f"u-f{i}", [d.pt(ups[i][0], "r"), d.pt(ups[i + 1][0], "l")], "mgmt", speed=50)
    d.container("prj-up", 652, ny - 32, 490, 114, "zone", f"Project {pa['name']} · agent-staff-assistant-up",
                props=[("Pipeline", "agent-staff-assistant-up (pipelines/agent-staff-assistant-up.yml)"),
                       ("Trigger", "pipeline resources labUpDev / labUpProd on lab-up, stage filters lab_prove_dev / lab_prove_prod"),
                       ("Environment", "auto: Resources.TriggeringAlias picks it (labUpProd → prod, otherwise dev)"),
                       ("Down", "agent-staff-assistant-down: nightly 01:30 UTC, runtime off")])
    ags = [("a0", "tag", "gate + image", "env-<env> digest", "prod: env-dev if none",
            [("Stage", "agent_gate_<env>, then agent_<env>_image"), ("Gate", "lab-state must be up"),
             ("Image", "per agent, the digest behind its env-<env>; prod falls back to env-dev; an agent without a tag yet gets no "
                       "app and job")]),
           ("a1", "containerapps", "landing zone + agents", "infra by digest", "approval in prod",
            [("Stages", "plan_agent_<env>_infra, apply_agent_<env>_infra"), ("Connections", "sc-agent-staff-assistant-<env>-plan / -apply"),
             ("Prod", "waits for the agent-staff-assistant-prod approval")]),
           ("a2", "test", "smoke tests", "in-VNet, per agent", "T1, T3–6, T8, T11, T14",
            [("Stage", "agent_<env>_smoke → templates/jobs/container-app-job.yml@platform, a job smoke_<name>_<code> per container agent, "
                       "then promote_<name>_<code> moves that agent's env-<env>"),
             ("Runs", "az containerapp job start; waits up to 15 min; prints the logs; fails unless it succeeded"),
             ("Tests", "T1, T3, T4, T5, T6, T8, T11, T14 (T14: the agent's token without its gateway key → 401 "
                       "subscription_key_missing)"),
             ("Gateway key", "the job reads the agent's key once from Key Vault; the report never holds it")])]
    for i, (sid, ic, lab, val, sub, pr) in enumerate(ags):
        d.node(sid, 668 + 156 * i, ny, ic, lab, val=val, sub=sub, w=146, h=74, props=pr)
    d.flow("u-f3", [d.pt("u3", "r"), d.pt("a0", "l")], "mgmt", speed=40,
           props=[("Trigger", "lab_prove_<env> succeeded → agent-staff-assistant-up starts (a new run in agent-sta)"),
                  ("Across projects", f"pipeline resource with project: {pp['name']} and a stage filter (ADR-047)")])
    for i in range(2):
        d.flow(f"a-f{i}", [d.pt(ags[i][0], "r"), d.pt(ags[i + 1][0], "l")], "mgmt", speed=50)
    d.lines(40, ny + 92, [
        "lab-down (02:00 UTC nightly for both, or by hand: both | dev | prod, force), per environment: gate → gateway-config destroyed (apis, agents, then landing zones)",
        "→ stacks/gateway destroyed → lab-state = down last, so a failed teardown stays up and is retried. lab-up and lab-down check out only the platform project's repos.",
        "agent-staff-assistant-down (agent-sta) turns the runtime off half an hour earlier, at 01:30 UTC: gate → runtime_enabled = false. Plain jobs: teardown never waits (ADR-028).",
        "platformOnly (first build, setup step 2.5): lab-state = up and the platform only; lab_prove_<env> does not run, so no agent is triggered.",
        "One parallel job: each stage is a fresh job, in order; the agent's -up queues behind lab-up's last stage. Kept by both: VNets, DNS zones, identities, Foundry, state."],
        "t-small", gap=17)

    d.container("agents", 1180, y3, 580, 270, "plain", "Microsoft-hosted agents — free tier", icon="pool",
                val="contoso-healthcare · free grant",
                props=[("Grant", X.ADO["grant"]), ("Fallback", X.ADO["self_hosted"]), ("Decision", "ADR-010")])
    ag = [("clock", "1 parallel job", "one job runs at a time, across both projects; the others queue"),
          ("clock", "60 minutes per job", "each stage is its own job; APIM Standard v2 creates in minutes"),
          ("budget", "1,800 minutes per month", "≈ 100 busy runs use well under half"),
          ("pool", "Fallback", "1 free self-hosted parallel job")]
    for i, (ic, lab, val) in enumerate(ag):
        d.row(f"ag-{i}", 1195, 805 + DY + 40 * i, ic, lab, val=val, w=550, props=[(lab, val)])
    d.text(1195, 985 + DY, "Agents deploy through the public management API; the workload stays private.", "t-small")

    # ------------------------------------------------------------------ row 4: environments + why not an orchestrator
    d.container("envs", 20, 1045 + DY, 860, 180, "plain", "Environments and approvals", icon="approval",
                val="a prod apply pauses until an approver agrees; dev never waits",
                props=[(e, f"{a} (project {X.PROJECT_OF[e]})") for e, a in X.ADO_ENVS]
                + [("Teardown", "lab-down's and agent-staff-assistant-down's jobs target no environment: no approval (ADR-028)")])
    devs = [e for e in X.ADO_ENVS if e[0].endswith("-dev")]
    prods = [e for e in X.ADO_ENVS if e[0].endswith("-prod")]
    agent_mark = lambda e: f" · {X.PROJECT_OF[e]}" if X.PROJECT_OF[e] != pp["name"] else ""
    for i, (e, a) in enumerate(devs):
        d.row(f"e-dev-{i}", 40, 1095 + DY + 40 * i, "approval", e, val="no approval" + agent_mark(e), w=400,
              props=[("Environment", e), ("Project", X.PROJECT_OF[e]), ("Approvers", a)])
    for i, (e, a) in enumerate(prods):
        d.row(f"e-prod-{i}", 460, 1095 + DY + 40 * i, "approval", e, val=a.replace(" (grp-agent-sta-devs)", "") + agent_mark(e), w=400,
              props=[("Environment", e), ("Project", X.PROJECT_OF[e]), ("Approvers", a)])
    d.container("orch", 900, 1045 + DY, 860, 180, "warn", "Why not an orchestrator pipeline that waits for the other three?", icon="clock",
                props=[("Constraint", "1 Microsoft-hosted parallel job"), ("Result", "the waiting job blocks the jobs it waits for until it times out")])
    d.lines(912, 1090 + DY, ["An orchestrator would start aiplz-platform-cd, then aiplz-gateway-config-cd, then agent-staff-assistant-cd and wait for each.",
                             "Waiting is a running job, and the free tier has one. The pipeline it started queues behind it,",
                             "so the orchestrator waits for work that can't start until it times out (60 min): it blocks itself.",
                             "One pipeline with stages avoids this: each stage runs as its own job, in order, on the same single slot.",
                             "Each stage still signs in with its own repo's connection for that environment and writes only its own state container.",
                             "The agent's -up is started by a completion trigger once lab_prove_<env> succeeded: nothing waits, it just queues."],
            "t-small", gap=16)

    # ------------------------------------------------------------------ flows (row 1)
    d.flow("f-push", [(155, 149), (185, 149)], "mgmt", speed=30)
    ci_rows = {0: 0, 1: 4, 2: 6}
    for i in range(3):
        y_r = ry[i] + 39
        y_p = prow(ci_rows[i]) + 17
        d.flow(f"f-trig{i}", [(505, y_r), (555, y_p)], "mgmt", speed=50, curve=True,
               props=[("Starts", X.PIPELINES[ci_rows[i]][0]), ("On", "every PR into main (branch policy build validation)")])
    y_sc = prow(1) + 17      # aiplz-platform-cd → its apply connection (same row height)
    d.flow("f-sc", [(995, y_sc), (1045, y_sc)], "id", speed=40, props=[("Uses", "sc-aiplz-platform-<env>-apply")])
    d.flow("f-arm", [(1335, y_sc), (1360, y_sc), (1360, 106), (1385, 106)], "id", speed=40,
           props=[("Carries", "access token of the managed identity (federation)")])
    d.flow("f-state", [(1335, y_sc + 10), (1366, y_sc + 10), (1366, 222), (1385, 222)], "mgmt", speed=40,
           props=[("Does", "Terraform reads and writes its state (Entra auth, no storage key)")])
    d.flow("f-res", [(1745, 106), (1752, 106), (1752, ya + 37), (1745, ya + 37)], "mgmt", speed=50)
    y_acr = prow(7) + 17
    d.flow("f-acr", [(995, y_acr), (1020, y_acr), (1020, H1 + 35), (1376, H1 + 35), (1376, ya + 37), (1385, ya + 37)], "mgmt", speed=60,
           props=[("Does", "agent-staff-assistant-cd pushes each container agent's image once (AcrPush)")])
    d.flow("f-trigger", [(995, prow(2) + 17), (1004, prow(2) + 17), (1004, prow(8) + 17), (995, prow(8) + 17)], "mgmt", speed=60,
           props=[("Trigger", "lab-up's stage lab_prove_<env> → agent-staff-assistant-up (pipeline completion trigger)"),
                  ("Across projects", f"pipeline resources labUpDev / labUpProd name project {pp['name']} and a stage filter"),
                  ("Decision", "ADR-047")])
    d.flow("f-read", [(185, ry[2] + 55), (181, ry[2] + 55), (181, ry[0] + 62), (185, ry[0] + 62)], "id", speed=50,
           props=[("Who", X.ADO["build_identity"]), ("Reads", f"aiplz-platform at {X.RELEASE}: templates, scripts, module sources; lab-up (pipeline resource)"),
                  ("Allowed by", f"Readers of {pp['name']} (bootstrap devops-cross-project.tf); job scope stays limited to {pa['name']}"),
                  ("Decision", "ADR-047")])

    steps = [
        {"title": "Three repos, two projects, one branch",
         "text": f"The platform team's project {pp['name']} holds aiplz-platform and aiplz-gateway-config; the staff assistant workload's own project "
                 f"{pa['name']}, vended by the bootstrap, holds agent-staff-assistant (ADR-047). Every change starts as a pull request into "
                 "main. Branch policies on main (written by the bootstrap): no direct push, one reviewer, comments resolved, Security on "
                 "the network paths of aiplz-platform and on /onboarding/*, and the repo's CI pipeline as build validation.",
         "focus": ["eng", "repos", "prj-pr", "prj-ar", "r-0", "r-1", "r-2"], "flows": ["f-push"]},
        {"title": "Pull request → CI",
         "text": "The policy starts the repo's CI pipeline: checks without Azure, then a plan for dev and prod with the read-only plan connections, "
                 "shown on the PR (a down environment's plan is skipped with a warning).",
         "focus": ["n-pr", "n-ci", "p-0", "p-4", "p-6"], "flows": ["f-trig0", "f-trig1", "f-trig2", "c0", "c1"]},
        {"title": "Merge → gate → plan → apply dev",
         "text": "Merging starts the repo's CD pipeline. A gate stage reads dev's lab-state tag; if dev is down its stages are skipped with a "
                 "warning (ADR-029). The plan identity plans and saves the plan; a deployment job on <repo>-dev applies exactly that plan, and "
                 "only if it has changes (ADR-033).",
         "focus": ["n-merge", "n-dev", "p-1", "p-5", "p-7"], "flows": ["c2", "c3"]},
        {"title": "Approval → prod",
         "text": "Prod is gated, planned and saved the same way. Only a prod plan with changes asks the repo's prod approvers; then the saved "
                 "plan is applied with the prod apply connection, which works only for runs of main.",
         "focus": ["n-pplan", "n-prod", "envs", "e-prod-0", "e-prod-1", "e-prod-2"], "flows": ["c4"]},
        {"title": "The gateway's two passes",
         "text": "Azure refuses to create APIM Standard v2 closed. The gateway stack asks whether APIM exists: a new one is created open; the "
                 "apply job then re-plans (maxPasses 2) and applies again, which closes it; where foundry_agents_enabled (dev and prod) public access stays on for the Foundry entrance instead (ADR-050). An existing gateway is never reopened (ADR-035, T9).",
         "focus": ["n-pass", "n-prod", "p-1", "p-2"], "flows": ["c5"]},
        {"title": "Connection → identity → Azure",
         "text": "Each stage names a service connection in its own project; it federates to a managed identity; the token reaches Azure "
                 "Resource Manager and the repo's own state container (one per repo, Entra-only; tfstate-bootstrap is yours alone).",
         "focus": ["scs", "prj-ps", "prj-as", "sc-0", "sc-1", "sc-2", "sc-3", "sc-4", "sc-5", "arm", "state", "st-0", "st-1", "st-2", "st-3", "res", "p-1"],
         "flows": ["f-sc", "f-arm", "f-state", "f-res"]},
        {"title": "Images: build once",
         "text": "agent-staff-assistant-cd builds each container agent's image once (stage agent_build, one image per folder agents/<name>/) "
                 "and pushes it to the shared registry; dev and prod both deploy those digests, and each agent's green smoke test moves that "
                 "agent's env-dev / env-prod tag to the digest it tested, so one agent's failure never promotes another's (ADR-012, ADR-052).",
         "focus": ["p-7", "acr", "n-prod"], "flows": ["f-acr"]},
        {"title": "lab-up / lab-down, then the agent's own -up / -down",
         "text": "lab-up (environment dev | prod) checks out the platform project's two repos and runs: lab-state = up → platform → "
                 "gateway-config (which also rotates any gateway key that is due) → T2 + T9 from outside (lab_prove_<env>: the internet gets "
                 "nothing without a gateway key); platformOnly stops after the platform. That last stage's success "
                 "starts agent-staff-assistant-up in agent-sta: gate → each agent's env-<env> digest → landing zone + agents (approval in prod) "
                 "→ a smoke test per agent (T14 among them). lab-down (02:00 UTC, or both | dev | prod, force) runs the reverse without the agent; agent-staff-assistant-down "
                 "has turned the runtime off at 01:30. Both use plain jobs that never wait for an approval (ADR-028).",
         "focus": ["up", "u0", "u1", "u2", "u3", "prj-up", "a0", "a1", "a2", "p-2", "p-3", "p-8", "p-9"],
         "flows": ["u-f0", "u-f1", "u-f2", "u-f3", "a-f0", "a-f1"]},
        {"title": "Across projects",
         "text": "The agent project's jobs keep the job authorization scope limited to agent-sta. Their identity, agent-sta Build Service "
                 f"(contoso-healthcare), is a Reader of {pp['name']}: it checks out aiplz-platform at the release tag (templates, "
                 "scripts, module sources) and sees lab-up, whose lab_prove_<env> stage triggers agent-staff-assistant-up through a "
                 f"pipeline resource with a stage filter. Nothing in {pp['name']} names an agent (ADR-047).",
         "focus": ["prj-ar", "prj-pr", "r-0", "r-2", "prj-pp", "prj-pa", "p-2", "p-8"], "flows": ["f-read", "f-trigger"]},
        {"title": "One parallel job: no orchestrator",
         "text": "The free tier runs one job at a time, 60 min each, 1,800 min a month. An orchestrator that waits for other pipelines would "
                 "hold that one job while they queue behind it — it would block itself. Stages in one pipeline don't, and the agent's -up is "
                 "a separate run that simply queues after lab-up.",
         "focus": ["agents", "ag-0", "ag-1", "ag-2", "ag-3", "orch"]},
    ]
    notes = f"""<p>Three repos in two Azure DevOps projects, ten pipelines, one rule: change by pull request, apply dev on merge, apply prod
after an {term("environment approval")} ({adr(16)}). Only {term("saved plan", "saved plans")} are applied ({adr(33)}); a gate skips an
environment that is down ({adr(29)}). Pipelines sign in through {term("service connection", "service connections")} with
{term("workload identity federation")} ({pg("06")}); {term("Terraform state")} sits in one container per repo ({adr(11)}).</p>
<ul><li>Agents are Microsoft-hosted ({adr(10)}): one {term("parallel job")}, 60 min per job, 1,800 min per month.</li>
<li>Both environments run on demand ({adr(25)}): <code>lab-up</code> takes environment dev | prod and platformOnly; <code>lab-down</code> runs
nightly for both, or by hand for both | dev | prod, with force; teardown never waits for an approval ({adr(28)}).</li>
<li>Each agent workload has its own project ({term("workload vending")}, {adr(47)}, {adr(52)}): <code>agent-staff-assistant-up</code> follows each
<code>lab-up</code> through a {term("pipeline completion trigger")}, <code>agent-staff-assistant-down</code> turns the runtime off at 01:30 UTC.</li>
<li>Gateway keys go through the pipelines but never into them ({term("gateway key")}, {adr(53)}): gateway-config's CD and lab-up create
and rotate each agent's key and write it straight to its {term("Key Vault")} or Foundry connection; no plan, state or log holds it. The
smoke stage adds {test_link("T14")}; lab-up's T2 step proves the internet gets nothing without a key.</li>
<li>The YAML is checked offline (release {X.RELEASE}: {PIPE_CHECK}). The first runs are by hand, in setup steps
2.4–2.7, then on merges and with lab-up ({pg("12", "12 · Setup guide, chapter 2 Build", "build")}).</li></ul>
{talk("Say it as: <i>trunk-based, plan on PR, apply dev on merge, prod behind an approval, the reviewed plan is the applied plan, same artefact in every environment</i>.",
      "In the hospital, agents run in a Managed DevOps Pool inside the network, so state, registry and APIs can all be private.",
      "Each agent workload in its own project is the usual shape: its people, approvals and run history stay its own; the platform team publishes templates others read.",
      f"Proof in this lab: {test_link('T9')} checks that the gateway stack closed public access on both gateways, dev and prod.")}
<p>Related: {pg("02")} · {pg("06")} · {pg("14")}. <b>Next:</b> {pg("10")}.</p>"""

    t_pipes = table(["Pipeline", "File", "Project / repo", "Trigger", "What it does"],
                    [[c(a), c(PIPE_FILE[a]), c(f"{X.PROJECT_OF[b]}/{b}"), E(t), E(w)] for a, b, t, w in X.PIPELINES])
    t_tpl = table(["Template (aiplz-platform/pipelines/templates/)", "Kind", "What it does"],
                  [[c(f), k, E(w)] for f, k, w in TEMPLATES])
    t_par = table(["Pipeline", "Parameter", "Values (default)", "What it does"], [
        [c("lab-up"), c("environment"), "dev | prod", "the environment to bring up; prod stages wait for their approvals"],
        [c("lab-up"), c("platformOnly"), "true | false (false)", "first build (setup step 2.5): lab-state = up and the platform only; no agent is triggered"],
        [c("lab-down"), c("environment"), "both | dev | prod (both)", "the nightly schedule (02:00 UTC, always: true) uses the default, both"],
        [c("lab-down"), c("force"), "true | false (false)", "tear down even if lab-state says down"],
        [c("agent-staff-assistant-up"), c("environment"), "auto | dev | prod (auto)",
         "auto: the run lab-up triggered picks the environment (Resources.TriggeringAlias: labUpProd → prod, otherwise dev); dev when run by hand"],
        [c("agent-staff-assistant-down"), c("environment"), "both | dev | prod (both)", "the nightly schedule (01:30 UTC, always: true) uses the default, both"],
        [c("agent-staff-assistant-down"), c("force"), "true | false (false)", "turn the runtime off even if lab-state says down"],
    ])
    t_envs = table(["Environment", "Project", "Approvers", "Used by"],
                   [[c(e), c(X.PROJECT_OF[e]), E(a),
                     E("deployment jobs of agent-staff-assistant-cd and -up; never -down (plain jobs)" if e.startswith("agent-")
                       else f"deployment jobs of {e.rsplit('-', 1)[0]}-cd and lab-up; never lab-down (plain jobs)")]
                    for e, a in X.ADO_ENVS])
    t_sc = table(["Service connection (&lt;env&gt; = dev, prod)", "Project", "Managed identity", "Rights"],
                 [[c(sc), c(X.PROJECT_OF[sc.split("sc-", 1)[1].rsplit("-", 2)[0]]), c(i), E(r)] for i, sc, r in PIDS])
    t_min = table(["What", "Minutes"], [[E(a), E(b)] for a, b in X.MINUTES] + [["Free grant", E(X.ADO["grant"])], ["Fallback", E(X.ADO["self_hosted"])]])
    t_prj = table(["Project", "Team", "Repositories", "Pipelines", "Connections · environments", "Created", "People"],
                  [[c(p_["name"]), E(p_["team"]), " ".join(c(r) for r in p_["repos"]),
                    ", ".join(c(n) for n, *_ in X.PIPELINES if X.PROJECT_OF[n] == p_["name"]),
                    f"{p_['connections']} · {p_['environments']}", E(p_["how"]), E(p_["people"])] for p_ in X.ADO["projects"]])
    # not in data.py yet: the branch-policy paths and settings, from aiplz-platform/bootstrap/devops-branch-policies.tf.
    sec_paths = {"aiplz-platform": "/stacks/network/*, /environments/*/network.tfvars, /modules/network-hub/*, /modules/private-dns/*, "
                                   "/modules/agent-landing-zone/*",
                 "aiplz-gateway-config": "/onboarding/*", "agent-staff-assistant": "—"}
    t_bp = table(["Project / repo", "Required reviewers", "Security on", "Build validation"], [
        [c(f"{r['project']}/{r['name']}"), E(r["group"]), E(sec_paths[r["name"]]), c(r["pipelines"][0])] for r in X.REPOS])
    comp = {r[0]: r for r in X.COMPROMISES}
    lp = labprod([
        comp["Build agents"],
        comp["Terraform state"],
        comp["Container images"],
        ("Reviews and approvals", "you play every reviewer and approver; you may approve your own PR (not Security's paths)",
         "four-eyes: the author can't approve; approvers are separate people, often tied to a change record"),
        ("Availability (dev and prod)", "both on demand: lab-up per environment (then each agent's -up), nightly lab-down of both",
         "always on; changes released in a window, not torn down nightly"),
        ("Agent capacity", "1 Microsoft-hosted parallel job (free tier)", "a Managed DevOps Pool sized for the teams, inside the VNet"),
        ("Reading the platform's templates", f"the agent project's build identity is a Reader of {X.ADO['project']} ({adr(47)})",
         "a dedicated read-only identity for template reads, protected release tags, templates in a package or registry"),
    ])
    below = f"""<h2>Pipelines</h2>{t_pipes}
<h2>Two projects</h2>
<p>The platform team's project holds the platform and the gateway configuration; each agent workload gets its own project from the bootstrap
({term("workload vending")}, {adr(47)}): its repository, its four pipelines, its four connections, its two environments and three variable
groups with the same names as in the platform project (<code>vg-aiplz-common</code>, <code>-dev</code>, <code>-prod</code>), so the YAML
does not change between projects. A second workload is one more entry in <code>agent_workloads</code>; a further agent of a workload needs
none ({adr(52)}).</p>{t_prj}
<h3>Across projects</h3>
<p>The agent project's pipelines keep the job authorization scope limited to their own project and to the repositories they reference
(the bootstrap sets both). Their job token is the {term("project build identity")} <i>{E(X.ADO['build_identity'])}</i>; the bootstrap adds it
to the Readers of <code>{X.ADO['project']}</code>, which is what Microsoft documents for one project reading another, instead of widening the
job scope to the whole organisation. With it the agent's jobs check out <code>{X.ADO['project']}/aiplz-platform</code> at
<code>refs/heads/{X.RELEASE_BRANCH}</code> (templates, scripts; a protected branch, {adr(54)}), fetch the Terraform module sources from it at the tag <code>{X.RELEASE}</code> and see lab-up. The repository resource is
authorised per pipeline across projects. <code>agent-staff-assistant-up</code> declares two pipeline resources on lab-up
(<code>project: {X.ADO['project']}</code>, stage filters <code>lab_prove_dev</code> and <code>lab_prove_prod</code>): a
{term("pipeline completion trigger")}, so a lab-up that proved the gateway starts exactly one agent run, and
<code>Resources.TriggeringAlias</code> tells it which environment. Nothing in <code>{X.ADO['project']}</code> names an agent.</p>
{cmd(AGENTUP_YAML, "agent-staff-assistant/pipelines/agent-staff-assistant-up.yml — excerpt")}
<h2>Shared templates</h2>
<p>All three repositories use the templates of <code>aiplz-platform/pipelines/templates</code>: aiplz-platform from its own <code>main</code>, the other two from
its protected branch <code>{X.RELEASE_BRANCH}</code>, which changes only through a reviewed pull request ({adr(54)}); each repository keeps its
own <code>pipelines/stages/deploy.yml</code>. The platform's and the gateway configuration's are included by their CD pipeline and by lab-up and
lab-down; the workload's by its CD pipeline and by <code>agent-staff-assistant-up</code> and <code>-down</code> (the workload also has
<code>stages/build.yml</code> and <code>stages/smoke-test.yml</code>, which loop over its agents, <code>"staff-assistant:asst"</code>). A
template accepts any <code>agent-&lt;name&gt;</code> repository and <code>AGENT_&lt;CODE&gt;</code> identity, so a new workload changes no template. Typed parameters only; <code>aiplz-platform/scripts/check_pipelines.py</code> checks every template reference and
parameter in CI, also across projects.</p>{t_tpl}
<h2>Environments and approvals</h2><p>A deployment job that targets an environment waits for that environment's approvers; dev environments have none.
lab-up's and agent-staff-assistant-up's apply jobs target the same environments as the CD pipelines; the teardown jobs of lab-down and
agent-staff-assistant-down target none, so they never wait ({adr(28)}). The prod apply connections also carry a branch control check: they work
only for runs of main, and it checks every repository a run uses, so the templates must come from a protected branch ({adr(54)}). Each environment lives in its repository's project.</p>{t_envs}
<h2>Service connections</h2><p>Each one is federated with one managed identity ({term("workload identity federation")}, {adr(22)}); rights are explained on {pg("06")}.</p>{t_sc}
<h2>lab-up, lab-down and the agent's -up / -down: parameters</h2>{t_par}
<h2>Minutes budget</h2>{t_min}
<h2>What the pipelines look like</h2>
<p>Short excerpts of the real YAML (release {X.RELEASE}). Every kept line is as in the file; <code>…</code> marks lines left out.</p>
{cmd(LABUP_YAML, "aiplz-platform/pipelines/lab-up.yml — excerpt")}
<h3 id="gateway-keys">Gateway keys and the pipelines</h3>
<p>Each agent has its own {term("gateway key")} next to its token ({adr(53)}). The pipelines create and replace the keys, but never carry
them: in <code>aiplz-gateway-config-cd</code> (and in lab-up's gateway-config stages) each agent's state creates its {term("APIM product")}
and subscription, reads the key with an ephemeral call and writes it to the landing zone's Key Vault, or to the Foundry project's
connection, in a write-only argument. So no plan, state or pipeline log holds it. The key is replaced when 60 days have passed, at the next
apply of that agent's state, or at once when its onboarding file raises <code>key_generation</code> (1 → 2) by pull request; the merge's
CD run then applies that state. Steps: {pg("12", "12 · Rotate a gateway key", "rotate-key")}.</p>
<p>The proof runs in the pipelines too: lab-up's step <i>T2 the internet gets nothing without a gateway key</i> ({test_link("T2")}), and the
smoke stage of <code>agent-staff-assistant-cd</code> and <code>-up</code>, whose job now also covers {test_link("T14")} (token without key →
401 <code>subscription_key_missing</code>).</p>
{cmd(SMOKE_YAML, "agent-staff-assistant/pipelines/stages/smoke-test.yml — excerpt")}
{cmd(LABDOWN_YAML, "aiplz-platform/pipelines/lab-down.yml — excerpt")}
<p>Every stack runs through one template: the plan stage waits for the gate, and the apply stage runs only when the saved plan has changes.</p>
{cmd(STACK_YAML, "aiplz-platform/pipelines/templates/stages/terraform-stack.yml — excerpt")}
<p>The gateway's two passes ({adr(35)}): the stack asks Azure whether APIM exists. A new one is created open; the apply job (<code>maxPasses: 2</code>) re-plans
and applies again, which closes it, unless <code>foundry_agents_enabled</code> keeps public access on for the Foundry entrance (dev and prod, {adr(50)}). {test_link("T9")} proves that the result matches the switch.</p>
{cmd(PROBE_HCL, "aiplz-platform/modules/apim-gateway/main.tf — excerpt")}
<h2>Branch policies on main</h2>{t_bp}
<p>Every repo: no direct push, one approval (you may approve your own pull request in the solo lab, but Security's approval must come from Security),
votes reset on a new push, comments resolved, and the CI pipeline as build validation (valid 12 hours). Azure Repos does not use YAML <code>pr:</code>
triggers: the CI pipeline runs because the {term("branch policy")} adds it. The policies are switched on in {pg("12", "setup step 2.4", "s2-4")}
(<code>enable_branch_policies = true</code>), after the first push. A workload vended later into a running lab gets them once its new, empty
repository has had its first push (its own <code>branch_policies</code> switch in <code>agent_workloads</code>, {adr(47)}).</p>
<h2>Lab and production</h2>{lp}
<p><b>Next:</b> {pg("10")} — what the running lab reports, and what it costs.</p>"""
    return page("09-delivery-pipelines.html", "Delivery pipelines",
                "From a pull request to Azure: the three repos in two Azure DevOps projects and their branch policies, ten pipelines and their "
                "shared templates, environments and approvals, service connections, Terraform state, the hosted-agent limits — and how an "
                "environment is brought up and down, with the agent following from its own project.",
                d, steps, boxes=("sub", "rg", "zone"), flows=("mgmt", "id"), notes=notes,
                learn=["How a change travels: PR → CI → merge → gate → saved plan → dev → approval → prod (trunk-based)",
                       "Which identity each stage uses, and where Terraform keeps its state",
                       "How a down environment is skipped before any approval, and why teardown never waits for one",
                       "How the gateway stack's two passes work: the existence probe, and what the second pass closes",
                       "How lab-up / lab-down run the platform project's two repos in one pipeline, how the agent follows from its own "
                       f"project ({adr(47)}), and why an orchestrator would block itself"],
                below=below,
                sources=f"Values: data.py (PIPELINES, ADO, ADO_ENVS, PROJECT_OF, MINUTES, SHARED, PIPELINE_IDS, REPOS) · code: aiplz-platform/pipelines "
                        f"(README.md, lab-up.yml, lab-down.yml, templates/), bootstrap/devops-*.tf; agent-staff-assistant/pipelines "
                        f"(agent-staff-assistant-up.yml, -down.yml, stages/smoke-test.yml); aiplz-gateway-config/modules/app-onboarding/"
                        f"gateway-key.tf · decisions {adr(10)}, {adr(11)}, {adr(12)}, {adr(16)}, {adr(22)}, "
                        f"{adr(25)}, {adr(28)}, {adr(29)}, {adr(33)}, {adr(35)}, {adr(47)}, {adr(53)}.")
