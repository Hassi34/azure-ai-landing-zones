"""Pages 12, 15 and 16 of the AI gateway lab guide: the setup guide, the decisions (ADRs) and the reference + glossary.

Page 12 opens with the build order as an interactive map (each walkthrough step links to its run-book section); the
run book below is chips, numbered instructions with commands (copy buttons; shell comments are greyed and never copied),
"Check" lines, and a variables block repeated where a new terminal would lose it. Page 15 opens with a decision map.
Values come from data.py; anything that is not there yet is marked `# not in data.py yet:`.
"""
import html

import data
from data import (ADO, ADO_ENVS, ADRS, ASGS, CODE_CHECKS, COMPROMISES, CREDIT_PLAN, DNS, DOCS, ENTRA_APPS, EXPECTED,
                  GLOSSARY, LAB, NET, NSG, ONBOARDING_YAML, PERSONAS, PIPELINE_IDS, PIPELINES, QUOTA, REF_REPOS, REPOS,
                  PII, RES, RUNTIME_IDS, SHARED, SUB, SUPERNET, TENANT, TESTS, VERSIONS, PROJECT_OF, RELEASE)
from kit import adr, call, check, chips, cmd, kv, path, pg, pill, slug, table, talk, term, test_link, todo, todos
from lib import D, NAV, guide_page, page, span, usable

E = html.escape

# ------------------------------------------------------------------------------------------------ local values
# not in data.py yet: where the guide assumes the public repository was cloned (the folder with setup.sh). An example:
# build.py writes in the real folder when it builds the pages.
REPO_DIR = "$HOME/LandingZones"
# The values each developer types once (ai-gateway-lab/lab.py values): (variable, what, where to find it).
YOUR_VALUES = [
    ("TENANT_ID", "Tenant ID", "Entra admin center → Overview"),
    ("SUB_ID", "Subscription ID", "Azure portal → Subscriptions: one subscription that holds only this lab"),
    ("SUB_NAME", "Subscription name", "the same page (the bootstrap names its service connections after it)"),
    ("ADO_ORG", "Azure DevOps organisation", "the name in dev.azure.com/&lt;name&gt;; none yet? choose the name now "
                                             "and create it in 1.6"),
    ("ADMIN_EMAIL", "Your admin mailbox", "API Management requires a publisher address; no mail is sent"),
    ("TENANT_DOMAIN", "Domain for the test users", "a verified domain of your tenant (Entra admin center → Domain "
                                                   "names), for example yourname.onmicrosoft.com"),
    ("LAB", "Folder for your copies of the code", "outside OneDrive and iCloud; the default is ~/ai-gateway-lab"),
]
# not in data.py yet: user names for the three test personas (PERSONAS says "A test user you create").
TEST_USERS = [
    ("App team (agent developer)", "lab-appdev", "Lab App Developer", "grp-agent-sta-devs"),
    ("Security & compliance", "lab-security", "Lab Security Reviewer", "grp-aiplz-security"),
    ("FinOps", "lab-finops", "Lab FinOps Analyst", "grp-aiplz-finops"),
]
PROVIDERS = [
    ("Microsoft.CognitiveServices", "the Foundry account, model deployments, content safety"),
    ("Microsoft.ApiManagement", "the gateways (APIM Standard v2, dev and prod)"),
    ("Microsoft.App", "Container Apps environment, the app and the test job"),
    ("Microsoft.ContainerRegistry", "the shared registry " + SHARED["acr"]),
    ("Microsoft.OperationalInsights", "Log Analytics workspaces"),
    ("Microsoft.Insights", "Application Insights, diagnostic settings, alerts"),
    ("Microsoft.Network", "VNets, NSGs, peering, private endpoints, private DNS zones"),
    ("Microsoft.ManagedIdentity", "user-assigned identities and their federated credentials"),
    ("Microsoft.Storage", "the Terraform state account " + SHARED["state_sa"]),
    ("Microsoft.Web", "the delegation of the gateway's outbound subnet snet-apim-out (Microsoft.Web/serverFarms)"),
    ("Microsoft.Consumption", "the subscription budget (governance stack)"),
    ("Microsoft.KeyVault", "each workload landing zone's Key Vault, which holds its agents' gateway keys (ADR-053)"),
]
REPO_NAMES = [r["name"] for r in REPOS]
LABUP_TIME = dict(data.MINUTES)["lab-up / lab-down, one environment"].split(" (")[0]   # "10–15 min"
RELEASE_TAG = SHARED["release_tag"].split(" ")[0]                                       # "v1.0.0"
AGENT_PRJ = ADO["agent_project"]                                                        # "agent-sta"
# not in data.py yet: the in-VNet smoke job's tests, in the order it runs them (agent-staff-assistant/README.md).
SMOKE_TESTS = ["T3", "T14", "T1", "T11", "T4", "T6", "T8", "T5"]  # the smoke job's order; the app check runs after T11
SMOKE_BEFORE_APP = 4                                                 # T3, T14, T1, T11 run before the app check
# not in data.py yet: the staff assistant's gateway key (aiplz-gateway-config modules/app-onboarding, ADR-053).
KEY_PRODUCT = "aiplz-staff-assistant"                # its APIM product and subscription
KEY_SECRET = "aiplz-gateway-key-staff-assistant"     # its secret in the landing zone's Key Vault
KV_ZONE = "privatelink.vaultcore.azure.net"          # the Key Vault zone, in the hub's network resource group
# not in data.py yet: the variable groups bootstrap creates (aiplz-platform/bootstrap/README.md).
VAR_GROUPS = ["vg-aiplz-common", "vg-aiplz-dev", "vg-aiplz-prod"]
# not in data.py yet: the PAT scopes of aiplz-platform/bootstrap/README.md (scope, access, for).
PAT_SCOPES = [
    ("Project and Team", "Read, write & manage", "the projects and each project's pipeline settings; Entra groups in the "
                                                 "organisation (for the pipeline settings this is not yet confirmed on a "
                                                 "deployment: if refused, a one-day Full access token, revoked right after)"),
    ("Code", "Read, write & manage", "repositories, branch policies"),
    ("Build", "Read & execute", f"the pipeline definitions (6 in {ADO['project']}, 4 per agent project)"),
    ("Pipeline Resources", "Use & manage", "pipeline authorisations of connections, environments, variable groups, repositories "
                                           "(also across projects), the queues"),
    ("Service Connections", "Read, query & manage", "the 12 connections, branch control on them"),
    ("Environment", "Read & manage", "the 6 environments and their approvals"),
    ("Variable Groups", "Read, create & manage", "the three variable groups of each project"),
    ("Agent Pools", "Read", "looking up the hosted queue “Azure Pipelines” of each project"),
    ("Graph", "Read & manage", "materialising the persona groups"),
    ("Identity", "Read & manage", "group memberships (Contributors, Readers); looking up an agent project's build identity"),
    ("Security", "Manage", "repository and pipeline permissions of the persona groups"),
    ("Deployment Groups", "Read & manage", "group memberships (the provider's documented need)"),
    ("Work Items · Token Administration · Tokens", "Read · Read & manage · Read & manage",
     "needed by the provider for projects and group lookups"),
]
# not in data.py yet: the three repositories (each README; the platform has 11 modules).
CODE_REPOS = [
    ("aiplz-platform", REPOS[0]["persona"],
     "<b>Bootstrap</b>, the one run from your laptop (state, 12 pipeline identities, the Azure DevOps projects: the platform's and "
     "one per agent workload, connections, environments, pipelines). <b>6 stacks</b>: governance, network, monitoring, identity, ai-services, gateway. <b>11 modules</b>, "
     "including the agent landing zone template. The <b>shared pipeline templates</b>, lab-up, lab-down and the pipeline scripts.",
     ["README.md", "bootstrap/README.md", "pipelines/README.md"]),
    ("aiplz-gateway-config", REPOS[1]["persona"],
     "The <b>azure-openai API</b> (chat completions and embeddings only), backends, <b>policy XML</b> and the <b>onboarding file "
     "schemas</b> with their checker. Each attached landing zone and each onboarded agent has its own Terraform state.",
     ["README.md", "policies/", "onboarding/examples/"]),
    ("agent-staff-assistant", REPOS[2]["persona"],
     "<b>The workload</b>: one folder per container agent under <code>agents/</code>, the first the staff assistant (Python, "
     "FastAPI, Microsoft Agent Framework) with 12 synthetic policy snippets and its smoke test (in-VNet tests T1, T3, T4, T5, "
     "T6, T8, T11 and T14). <b>The landing zone</b>, once, built from the platform template with the agents map of "
     "<code>infra/agents.tf</code>.",
     ["README.md", "agents/staff-assistant/", "infra/agents.tf"]),
]
# not in data.py yet: where ADR-028–054 are recorded in the code (docs/adr/ of each repository).
ADR_FILES = {
    28: "aiplz-platform/docs/adr/ADR-028-teardown-without-approval.md",
    29: "aiplz-platform/docs/adr/ADR-029-environment-state-tag.md",
    30: "aiplz-platform/docs/adr/ADR-030-pipeline-identity-rights.md",
    31: "aiplz-platform/docs/adr/ADR-031-agent-landing-zone-own-log-analytics.md",
    32: "aiplz-platform/docs/adr/ADR-032-deterministic-name-suffix.md",
    33: "aiplz-platform/docs/adr/ADR-033-saved-plan-promotion.md",
    34: "aiplz-platform/docs/adr/ADR-034-platform-stack-split.md",
    35: "aiplz-platform/docs/adr/ADR-035-two-pass-gateway-close.md",
    36: "aiplz-platform/docs/adr/ADR-036-governance-guardrails.md",
    37: "aiplz-gateway-config/docs/adr/ADR-037-keyless-onboarding-one-state-per-app.md",
    38: "aiplz-gateway-config/docs/adr/ADR-038-caller-registry-in-the-api-policy.md",
    39: "aiplz-gateway-config/docs/adr/ADR-039-minimal-vendored-api-surface.md",
    40: "aiplz-gateway-config/docs/adr/ADR-040-uniform-errors-and-no-body-logging.md",
    41: "aiplz-gateway-config/docs/adr/ADR-041-policy-xml-golden-files-and-hash-triggered-updates.md",
    42: "agent-staff-assistant/docs/adr/ADR-042-agent-framework-chat-client-and-gateway-token.md",
    43: "agent-staff-assistant/docs/adr/ADR-043-guard-before-the-model.md",
    44: "agent-staff-assistant/docs/adr/ADR-044-one-image-for-app-and-smoke-job.md",
    45: "agent-staff-assistant/docs/adr/ADR-045-scale-to-zero-and-gateway-independent-probes.md",
    46: "agent-staff-assistant/docs/adr/ADR-046-retrieval-in-code-snippets-in-the-prompt.md",
    47: "aiplz-platform/docs/adr/ADR-047-one-devops-project-per-agent-team.md",
    48: "aiplz-gateway-config/docs/adr/ADR-048-pii-phi-anonymisation-at-the-gateway.md",
    49: "aiplz-platform/docs/adr/ADR-049-tracing-by-default-masked-content-in-the-central-workspace.md",
    50: "aiplz-platform/docs/adr/ADR-050-foundry-prompt-agents-through-a-public-identity-only-gateway-entrance.md",
    51: "aiplz-platform/docs/adr/ADR-051-per-request-usage-events-through-event-hub.md",
    52: "aiplz-platform/docs/adr/ADR-052-one-landing-zone-per-agent-workload.md",
    53: "aiplz-platform/docs/adr/ADR-053-products-and-subscription-keys-on-top-of-entra-identity.md",
    54: "aiplz-platform/docs/adr/ADR-054-shared-pipeline-templates-on-a-protected-release-branch.md",
}

_G = {slug(t) for t, _ in GLOSSARY}
_T = {t[0] for t in TESTS}
_A = {a[0] for a in ADRS}


def tm(word, text=None):
    """Glossary link that fails the build if the term is not in data.GLOSSARY."""
    assert slug(word) in _G, f"not in GLOSSARY: {word}"
    return term(word, text)


def tl(tid, text=None):
    assert tid in _T, f"not in TESTS: {tid}"
    return test_link(tid, text)


def ad(n, text=None):
    assert n in _A, f"not in ADRS: {n}"
    return adr(n, text)


def c(s):
    return f"<code>{E(str(s))}</code>"


def nm(s, env_var="$SFX"):
    """A data.py name with the {sfx} placeholder turned into a shell variable (for commands)."""
    return s.replace(data.SFX, env_var)


def nxt(num, why=""):
    return f'<p><b>Next:</b> {pg(num)}{" — " + why if why else ""}</p>'


# ------------------------------------------------------------------------------------------------ shell snippets
ENV_SH = """
setopt interactivecomments 2>/dev/null   # zsh: treat a pasted # as a comment (bash already does)
source ~/.aiplz-lab.env                  # your values from 1.2: LAB, TENANT_ID, SUB_ID, ADO_ORG, SFX …
echo "LAB=$LAB"; echo "TENANT_ID=$TENANT_ID"; echo "SUB_ID=$SUB_ID"; echo "SFX=$SFX"   # each must print a value
"""
ENV3_SH = ENV_SH   # SFX is in ~/.aiplz-lab.env from the start (lab.py works it out as the naming module does)
V = "load your values first: source ~/.aiplz-lab.env (1.2)"
VALUES_SH = f"""
cd "{REPO_DIR}"                       # the folder you cloned (setup.sh is there)
python3 ai-gateway-lab/lab.py values   # asks for each value; Enter keeps the one in [brackets]
"""
COPY_SH = f"""
python3 "${{LAB_REPO:?{V}}}/ai-gateway-lab/lab.py" copy   # the three repositories, with your values, into $LAB
ls "$LAB"                                        # agent-staff-assistant  aiplz-gateway-config  aiplz-platform
"""
LOGIN_SH = f"""
az login --tenant "${{TENANT_ID:?{V}}}"
az account set --subscription "${{SUB_ID:?{V}}}"
az account show --query "{{subscription:name, id:id, tenant:tenantId}}" -o table
"""
# The PAT goes from the clipboard into this terminal only (never typed, shown or saved), is checked to look like a token, and
# the clipboard is cleared. No prompt: you copy the token in the browser first, then run the line. A "press Enter" prompt
# would invite pasting the token into the terminal, where it shows in plain text.
PAT_SH = ('AZDO_PERSONAL_ACCESS_TOKEN="$(pbpaste | tr -d "[:space:]")"; pbcopy </dev/null; '
          'if printf %s "$AZDO_PERSONAL_ACCESS_TOKEN" | grep -Eq "^[A-Za-z0-9._~+/=-]{40,}$"; then export AZDO_PERSONAL_ACCESS_TOKEN; '
          'echo "PAT received (${#AZDO_PERSONAL_ACCESS_TOKEN} characters). Clipboard cleared."; else unset AZDO_PERSONAL_ACCESS_TOKEN; '
          'echo "No PAT in the clipboard: copy the token in the browser (copy icon), then run this line again."; fi')
PAT_HOW = ("<p><b>How:</b> in the browser, click the <b>copy icon</b> next to the new token (Azure DevOps shows it only once), "
           "then run this line in your terminal. It reads the token from the clipboard, checks it looks like a token, keeps it "
           "in this terminal only and clears the clipboard. It prints <i>PAT received (… characters). Clipboard cleared.</i> "
           "<b>Never paste the token anywhere</b>: not in the terminal, a file, a note or a chat.</p>")
PAT_LEAK = ("<b>If a token is ever visible</b> (pasted into a terminal, a chat or a file): revoke it at once "
            "(dev.azure.com → User settings → Personal access tokens → the token → Revoke), clear the terminal with "
            "<b>Cmd+K</b>, and create a new one.")

QUOTA_OPENAI = ('az cognitiveservices usage list --location eastus2 --subscription "$SUB_ID" '
                '--query "[?contains(name.value,\'OpenAI\')].{quota:name.value, used:currentValue, limit:limit}" -o table')
QUOTA_ACCOUNTS = ('az cognitiveservices usage list --location eastus2 --subscription "$SUB_ID" '
                  '--query "[?contains(name.value,\'AccountCount\')].{quota:name.value, used:currentValue, limit:limit}" -o table')
APIM_SKUS = ('az rest --method get --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.ApiManagement/skus?api-version=2024-05-01" '
             '--query "value[?name==\'StandardV2\'].{sku:name, locations:join(\', \', locations), restrictions:to_string(restrictions)}" -o table')
# The gateway's private DNS zone; each environment has its own, in rg-aiplz-net-<env>-eus2 (network stack).
GW_ZONE = DNS["dev"][0][0]


def onboarding_yaml(env):
    """The filled-in onboarding file of the staff assistant (data.ONBOARDING_YAML, the same fields as
    aiplz-gateway-config/onboarding/examples/staff-assistant.yaml)."""
    y = ONBOARDING_YAML.split("\n", 1)[1]   # drop the path comment: the block's title names the file
    step = "2.7" if env == "dev" else "2.11"
    y = y.replace("<object id, filled after the workload's first apply>", f"<object ID from {step}>")
    assert f"<object ID from {step}>" in y, "data.ONBOARDING_YAML's object ID placeholder changed"
    if env == "prod":
        y = y.replace("env: dev", "env: prod").replace("-dev-", "-prod-").replace("onboarding/dev/", "onboarding/prod/")
    return y


def lz_yaml(env):
    """The filled-in landing-zone file of the staff assistant workload (data.LANDING_ZONE_YAML, the same fields as
    aiplz-gateway-config/onboarding/examples/landing-zones/sta.yaml) with the subscription in place."""
    y = data.LANDING_ZONE_YAML.split("\n", 1)[1].replace("<sub>", SUB["id"])
    if env == "prod":
        y = y.replace("env: dev", "env: prod").replace("-dev-", "-prod-")
    return y


def pe_net(env):
    """'10.60.0.x' for dev: the private endpoint subnet (hub snet-pe) with the last octet open (assigned at deploy)."""
    return NET[env]["hub"]["subnets"][1][1].rsplit(".", 1)[0] + ".x"


def env_block(build=False):
    """The variables block of 1.2, repeated where a new terminal would lose it; build=True adds SFX (known from 2.2)."""
    return ('<div class="env-note"><b>New terminal?</b> Run this first: the commands below use these variables, and a new '
            'terminal window or tab starts without them.</div>'
            + cmd(ENV3_SH if build else ENV_SH, "Terminal · variables (from 1.2)"))


# ================================================================================================ page 12 — setup guide
# ------------------------------------------------------------------------------------------------ page 12: the hero map
# Lanes of the build order, top to bottom. (id, title, val, sub, icon, props)
MAP_LANES = [
    ("ln-before", "Before you start", "your Mac and the portals", "chapter 1 · costs nothing", "user",
     [("Chapter", "1 · Before you start (1.1–1.9)"), ("Where", "your Mac's terminal, the Azure portal, Entra admin centre, Azure DevOps"),
      ("Why", "only what Terraform can't do for itself, plus checks that the subscription can host the lab"),
      ("Cost", "none")]),
    ("ln-laptop", "Your laptop", "with a one-day PAT", "2.1–2.4 · cents a day", "lock",
     [("Where", "your terminal: aiplz-platform/bootstrap"),
      ("Runs", "the bootstrap once (2.2), again to switch on branch policies (2.4); later only to vend or change a team"),
      ("Needs", "a one-day PAT (2.1), revoked in 2.4"), ("Cost", "cents a day (state storage, registry)")]),
    ("ln-dev", "Azure DevOps · dev", "piece by piece, by hand", "2.5–2.9 · ≈ $1/hour while up", "devops",
     [("Where", f"lab-up (Platform only) in {ADO['project']}, then each CD pipeline by hand; Microsoft-hosted agent"),
      ("Approval", "none for dev"), ("Cost", RES["dev"]["cost_day"]),
      ("Nightly", "agent-staff-assistant-down 01:30 UTC, lab-down 02:00 UTC (both environments)")]),
    ("ln-prod", "Azure DevOps · prod", "one lab-up run", "2.10–2.11 · ≈ $1/hour while up", "devops",
     [("Where", f"lab-up, environment prod, in {ADO['project']}; it starts agent-staff-assistant-up in {AGENT_PRJ}"),
      ("Approval", "the prod environments, in both projects"), ("Cost", RES["prod"]["cost_day"]),
      ("Down", "agent-staff-assistant-down, then lab-down (environment: prod or both); nightly 01:30 / 02:00 UTC")]),
    ("ln-after", "After the build", "chapters 3–5", "prove · operate · extend", "clock",
     [("Prove it", "T1–T11 and T14 in both environments, T12 with a Foundry project, with evidence (page 13)"),
      ("Operate", "lab-up / lab-down per study session; nightly teardown (page 14); rotating an agent's gateway key"),
      ("Extend", "a further agent is a folder and an infra/agents.tf entry; one agent_workloads entry + its repository vends "
                 "the next workload (ADR-047, ADR-052)")]),
]
# Nodes per lane, left to right. (id, lane, icon, label, val, sub, props)
MAP_NODES = [
    ("m11", "ln-before", "test", "1.1–1.2 Tools, sign-in", "az · terraform · git", "variables in every terminal",
     [("Steps", "1.1 tools on your Mac, 1.2 variables and sign-in"), ("Terraform", dict(VERSIONS)["Terraform"]),
      ("Variables", "LAB, TENANT_ID, SUB_ID, LOCATION, the plugin cache in /tmp")]),
    ("m13", "ln-before", "policy", "1.3–1.6 Can it host the lab?", "providers · quota · tier · grant", "four checks, no cost",
     [("1.3", f"{len(PROVIDERS)} resource providers registered"), ("1.4", EXPECTED["model_quota"]), ("1.5", EXPECTED["apim_skus"]),
      ("1.6", EXPECTED["hosted_grant"])]),
    ("m17", "ln-before", "budget", "1.7 Credit end date", "$200 · 30 days", "plan the build inside it",
     [("Step", "1.7"), ("Offer", SUB["offer"]), ("Rule", "start 2.5 at least 14 days before the end date")]),
    ("m18", "ln-before", "rg", "1.8 Clean subscription", "no leftovers", "names are fixed per subscription",
     [("Step", "1.8"), ("Checks", "resource groups, soft-deleted APIM and Foundry, policy assignments, custom roles, Entra apps"),
      ("If one prints", "an earlier run of the lab left it: remove it as page 14 shows")]),
    ("m19", "ln-before", "group", "1.9 Persona groups", "5 groups · 3 test users", "rights go to groups",
     [("Step", "1.9"), ("Groups", ", ".join(g for _, g, _, _, _ in PERSONAS)),
      ("Test users", ", ".join(u for _, u, _, _ in TEST_USERS)), ("Why", "approvals and reviewers are groups, never people")]),
    ("m21", "ln-laptop", "lock", "2.1 Short-lived PAT", "1 day · custom scopes", "this terminal only",
     [("Step", "2.1"), ("What", "Azure DevOps token for the bootstrap only (AZDO_PERSONAL_ACCESS_TOKEN)"),
      ("Kept", "in this terminal, never in a file; revoked in 2.4")]),
    ("m22", "ln-laptop", "state", "2.2 Bootstrap", "state · 12 identities", f"projects {ADO['project']}, {AGENT_PRJ}",
     [("Step", "2.2"), ("Creates", "13 resource groups, the state account, the registry, 12 pipeline identities, three custom "
                                   f"roles, Graph grants, the Azure DevOps projects {ADO['project']} and {AGENT_PRJ} (ADR-047)"),
      ("Prints", "name_suffix (SFX)")]),
    ("m23", "ln-laptop", "storage", "2.3 Move the state", "→ " + SHARED["state_containers"][0], "laptop copy deleted",
     [("Step", "2.3"), ("What", "bootstrap's own state moves into " + SHARED["state_sa"] + " / " + SHARED["state_containers"][0])]),
    ("m24", "ln-laptop", "repo", "2.4 Push the 3 repos", "+ tag " + RELEASE_TAG, "governance · policies · revoke",
     [("Step", "2.4"), ("Repos", ", ".join(f"{PROJECT_OF[r]}/{r}" for r in REPO_NAMES)), ("Tag", RELEASE_TAG + " on aiplz-platform"),
      ("Then", "aiplz-platform-cd once (governance approval), branch policies on, the PAT revoked")]),
    ("m25", "ln-dev", "apim", "2.5 lab-up dev", "Platform only", "two-pass gateway",
     [("Step", "2.5"), ("Pipeline", "lab-up, environment dev, Platform only"),
      ("Stacks", "network → monitoring → identity → ai-services → gateway"),
      ("Gateway", "APIM Standard v2: pass 1 creates it open; pass 2 keeps public access for the Foundry entrance "
                  "(foundry_agents_enabled) or closes it (ADR-035, ADR-050)"),
      ("Cost", "starts here: " + RES["dev"]["cost_day"])]),
    ("m26", "ln-dev", "policy", "2.6 Gateway config", "API + policies", "every call still refused",
     [("Step", "2.6"), ("Pipeline", "aiplz-gateway-config-cd (by hand)"),
      ("What", "the azure-openai API (two operations), shared fragments, an empty caller registry")]),
    ("m27", "ln-dev", "containerapps", "2.7 Agent dev", "images · landing zone · agent", "smoke test fails: expected",
     [("Step", "2.7"), ("Pipeline", f"agent-staff-assistant-cd in {AGENT_PRJ} (by hand)"),
      ("What", "build each agent's image once, the landing zone from the template, the staff assistant's app and smoke job"),
      ("Smoke test", "fails: the workload is not onboarded yet (expected)")]),
    ("m28", "ln-dev", "approval", "2.8 Onboarding PR", "landing zone · agent", "Security reviews",
     [("Step", "2.8"), ("Files", "onboarding/dev/landing-zones/sta.yaml (peering, DNS links) and onboarding/dev/staff-assistant.yaml "
                                 "(allow-list, limits)"), ("Reviewers", "gateway operators + Security"),
      ("Gateway key", f"the agent's state creates it and writes it to {RES['dev']['key_vault']}; nobody copies it (ADR-053)"),
      ("Then", "the agent CD again: the smoke test passes and env-dev moves")]),
    ("m29", "ln-dev", "test", "2.9 Dev tests", "T1–T11 · T14", "smoke job + 5 scripts",
     [("Step", "2.9"), ("In the landing zone VNet", RES["dev"]["test_job"] + ": " + ", ".join(SMOKE_TESTS)),
      ("From your terminal", "T2, T9, T7, T10 and T11's log check (t11_pii_logs.py)")]),
    ("m210", "ln-prod", "pipeline", "2.10 lab-up prod", "approvals · then -up", "smoke test fails: expected",
     [("Step", "2.10"), ("Order", "lab-state up → platform → gateway-config → T2 + T9, then agent-staff-assistant-up in "
                                  + AGENT_PRJ + ": images → landing zone + agents → smoke tests"),
      ("Time", LABUP_TIME)]),
    ("m211", "ln-prod", "test", "2.11 Prod onboarding", "PR · approval · tests", "then down for the night",
     [("Step", "2.11"), ("Files", "onboarding/prod/landing-zones/sta.yaml and onboarding/prod/staff-assistant.yaml"),
      ("Then", "T1–T11 and T14 in prod, agent -down, lab-down")]),
    ("m3", "ln-after", "test", "3 Prove it", "T1–T11, T14 · evidence", "page 13",
     [("Chapter", "3"), ("Keep", "the smoke job's JSON report, the refused calls' status, T7 rows, T9 report, T10 denial, T11 log check")]),
    ("m4", "ln-after", "clock", "4 Operate", "lab-up · lab-down · keys", "page 14 · rotate a key",
     [("Chapter", "4"), ("Routine", "lab-up when you study; the agent follows by itself; down at night (01:30 / 02:00 UTC)"),
      ("Gateway keys", "rotate on their own every 60 days; rotate one now by raising key_generation in its onboarding file "
                       "(ADR-053)")]),
    ("m5", "ln-after", "branch", "5 Extend", "another agent · workload", "agents map · agent_workloads",
     [("Chapter", "5"), ("Another agent", "a folder agents/<name>/, an entry in infra/agents.tf and its onboarding file: no "
                                         "bootstrap run, no new landing zone (ADR-052)"),
      ("Another workload", "one agent_workloads entry + its repository: project, pipelines, identities, resource groups (ADR-047)")]),
]
MAP_X0, MAP_W, MAP_GAP, MAP_LANE_H, MAP_LANE_GAP, MAP_TOP = 250, 220, 50, 112, 22, 44


def hero_build_map():
    """The build order as an interactive map: five lanes (before you start, your laptop, dev, prod, after the build)."""
    lanes_y = {lid: MAP_TOP + i * (MAP_LANE_H + MAP_LANE_GAP) for i, (lid, *_rest) in enumerate(MAP_LANES)}
    most = max(sum(1 for n in MAP_NODES if n[1] == lid) for lid, *_rest in MAP_LANES)
    width = MAP_X0 + most * (MAP_W + MAP_GAP) - MAP_GAP + 40
    d = D(width, MAP_TOP + len(MAP_LANES) * (MAP_LANE_H + MAP_LANE_GAP))
    d.text(20, 26, "The build order · top to bottom, left to right · hover a step for its details", "t-cap")
    for lid, title, val, sub, icon, props in MAP_LANES:
        d.container(lid, 20, lanes_y[lid], width - 30, MAP_LANE_H, "plain", title, val=val, sub=sub, icon=icon, props=props)
    slot = {}
    for nid, lane, icon, label, val, sub, props in MAP_NODES:
        k = slot.get(lane, 0)
        slot[lane] = k + 1
        d.node(nid, MAP_X0 + k * (MAP_W + MAP_GAP), lanes_y[lane] + 19, icon, label, val=val, sub=sub, w=MAP_W, props=props,
               kind="Setup step")
    order = [n[0] for n in MAP_NODES]
    num = {n[0]: n[3].split(" ")[0] for n in MAP_NODES}   # "2.5", "1.1–1.2", "3" …
    for a, b in zip(order, order[1:]):
        (ax, ay, aw, ah), (bx, by, bw, bh) = d.box[a], d.box[b]
        if ay == by:
            d.flow(f"o-{a}-{b}", [(ax + aw, ay + ah / 2), (bx, by + bh / 2)], "mgmt", speed=45,
                   props=[("Order", f"{num[a]} before {num[b]}")])
        else:   # next lane: down through the gap between the lanes, back to its first step
            gy = by - 19 - MAP_LANE_GAP / 2
            d.flow(f"o-{a}-{b}", [(ax + aw / 2, ay + ah), (ax + aw / 2, gy), (bx + bw / 2, gy), (bx + bw / 2, by)], "mgmt",
                   speed=45, props=[("Order", f"{num[a]}, then {num[b]} in the next lane")])
    # badges: where cost starts, where a failure is expected, where approvals are asked
    for nid, text, color in (("m25", "cost starts", "amber"), ("m27", "fails: expected", "grey"),
                             ("m210", "approvals", "green"), ("m18", "optional", "grey")):
        x, y, w, h = d.box[nid]
        d.badge(x + w - len(text) * 5.8 - 16, y - 8, text, color)
    return d


MAP_STEPS = [
    {"title": "Before you start", "focus": ["ln-before", "m11", "m13", "m17", "m18", "m19"],
     "flows": ["o-m11-m13", "o-m13-m17", "o-m17-m18", "o-m18-m19"], "link": "#before", "linkText": "Open chapter 1 below ↓",
     "text": "Chapter 1 costs nothing: the tools on your Mac and the variables (1.1–1.2), then four checks that the "
             "subscription can host the lab at all: resource providers, model quota, the APIM tier, the Azure DevOps hosted "
             "grant (1.3–1.6). Note the trial's end date (1.7), check that nothing of an earlier run of the lab is left (1.8) and "
             "create the five persona groups (1.9): every right and approval goes to a group."},
    {"title": "A one-day token", "focus": ["ln-laptop", "m21"], "flows": ["o-m19-m21"], "link": "#s2-1",
     "linkText": "Open step 2.1 below ↓",
     "text": "The Azure DevOps objects are created by Terraform's Azure DevOps provider, which needs a personal access token. "
             "It is the only secret of the whole build: custom scopes, one day, held in one terminal (never in a file) and "
             "revoked in 2.4."},
    {"title": "Bootstrap from your laptop", "focus": ["m22"], "flows": ["o-m21-m22"], "link": "#s2-2",
     "linkText": "Open step 2.2 below ↓",
     "text": "The one Terraform run with high rights: 13 resource groups, the state account, the registry, the 12 pipeline "
             f"identities with their federated credentials and rights (three custom roles), and both Azure DevOps projects, "
             f"{ADO['project']} and {AGENT_PRJ} (ADR-047). Read the plan, apply exactly that plan, and note the suffix it prints."},
    {"title": "The state moves into Azure", "focus": ["m23"], "flows": ["o-m22-m23"], "link": "#s2-3",
     "linkText": "Open step 2.3 below ↓",
     "text": f"The bootstrap's own state leaves the laptop for its container {SHARED['state_containers'][0]} in "
             f"{SHARED['state_sa']}: the next bootstrap change can start from any machine, and no pipeline can touch it."},
    {"title": "Push, tag, policies, revoke", "focus": ["m24"], "flows": ["o-m23-m24"], "link": "#s2-4",
     "linkText": "Open step 2.4 below ↓",
     "text": f"The three repositories go to their projects, aiplz-platform with the tag {RELEASE_TAG} that the others pin. "
             "aiplz-platform-cd runs once by hand to apply governance (one approval). Then branch policies go on and the PAT "
             "is revoked: from here on only pipelines change the estate."},
    {"title": "Dev platform: lab-up, Platform only", "focus": ["ln-dev", "m25"], "flows": ["o-m24-m25"], "link": "#s2-5",
     "linkText": "Open step 2.5 below ↓",
     "text": "Cost starts here. lab-up with environment dev and Platform only marks dev up, then applies network, "
             "monitoring, identity, ai-services and gateway. The gateway's apply job applies up to twice: pass 1 creates APIM "
             "Standard v2 open; public access stays on for the Foundry entrance, where it is off pass 2 closes it (ADR-035, ADR-050)."},
    {"title": "Gateway config, then the agent", "focus": ["m26", "m27"], "flows": ["o-m25-m26", "o-m26-m27"],
     "link": "#s2-6", "linkText": "Open steps 2.6 and 2.7 below ↓",
     "text": "aiplz-gateway-config-cd publishes the API (chat completions and embeddings only, a gateway key required) with an "
             "empty caller registry: every call is still refused. agent-staff-assistant-cd builds each agent's image once, the "
             "landing zone (with its Key Vault) and the staff assistant's app and smoke job; its smoke test fails because the "
             "workload is not onboarded yet. That failure is expected."},
    {"title": "Onboard the workload and its agent", "focus": ["m28"], "flows": ["o-m27-m28"], "link": "#s2-8",
     "linkText": "Open step 2.8 below ↓",
     "text": "Two reviewed files: onboarding/dev/landing-zones/sta.yaml attaches the landing zone once (peering, the DNS links), "
             "and onboarding/dev/staff-assistant.yaml grants the agent's identity (the object ID in the allow-list), token "
             "limits and its own gateway key, which the merge writes to the landing zone's Key Vault (ADR-053). Security "
             "reviews the pull request; the merge applies both; the agent's CD runs again and its smoke test passes."},
    {"title": "Test dev", "focus": ["m29"], "flows": ["o-m28-m29"], "link": "#s2-9", "linkText": "Open step 2.9 below ↓",
     "text": "The smoke job inside the landing zone VNet runs " + ", ".join(SMOKE_TESTS[:-1]) + " and " + SMOKE_TESTS[-1]
             + "; from your terminal T2, T9, T7, T10 and T11's log check (the gateway's traces hold placeholders only). All "
             "twelve pass in dev before prod is built."},
    {"title": "Prod in one lab-up run", "focus": ["ln-prod", "m210"], "flows": ["o-m29-m210"], "link": "#s2-10",
     "linkText": "Open step 2.10 below ↓",
     "text": "lab-up with environment prod runs in full: platform (the gateway's two passes), gateway-config, then T2 and T9 "
             f"from outside. That stage starts agent-staff-assistant-up in {AGENT_PRJ}, which deploys the digests dev tested. "
             "Each prod stage with changes waits for its approval."},
    {"title": "Prod onboarding, tests, down", "focus": ["m211"], "flows": ["o-m210-m211"], "link": "#s2-11",
     "linkText": "Open step 2.11 below ↓",
     "text": "The same two files as 2.8 for prod, a prod approval, the same twelve tests in prod, then the agent's -down and "
             "lab-down (or the nightly runs at 01:30 and 02:00 UTC)."},
    {"title": "After the build: prove, operate, extend", "focus": ["ln-after", "m3", "m4", "m5"],
     "flows": ["o-m211-m3", "o-m3-m4", "o-m4-m5"], "link": "#prove", "linkText": "Open chapters 3–5 below ↓",
     "text": "Keep the evidence of T1–T11 and T14 in both environments (page 13), bring either environment up and down per "
             "study session (page 14), rotate an agent's gateway key when you want a new one now (ADR-053), add an agent to "
             "the workload, or vend the next workload with one agent_workloads entry and its repository (ADR-047, ADR-052)."},
]


def s_start():
    return f"""
<p class="lead">The whole build, step by step: from a trial subscription with nothing in it to a private AI gateway with one
agent attached, tested in dev and prod. Each step says <b>where</b> you work, <b>who</b> acts, what it <b>costs</b>, what it
<b>needs</b> and how long it takes, <b>why</b> it exists, the exact command or portal path, and a <b>Check</b> of what
success looks like.</p>
{table(["Chapter", "What", "Where"], [
    ('<a href="#before">1 · Before you start</a>', "tools, sign-in, checks that the subscription can host the lab, persona groups (1.1–1.9)", "your Mac, the portals"),
    ('<a href="#build">2 · Build</a>', "bootstrap from your laptop (2.1–2.4), dev piece by piece (2.5–2.9), prod in one run (2.10–2.11)", "your laptop, then Azure DevOps"),
    ('<a href="#prove">3 · Prove it</a>', "T1–T11 and T14 in both environments, with evidence", pg("13")),
    ('<a href="#operate">4 · Operate</a>', "lab-up and lab-down per study session, the nightly teardown, a rebuild, "
     "rotating a gateway key", pg("14") + "; a pull request in aiplz-gateway-config"),
    ('<a href="#extend">5 · Extend</a>', "another agent, the next workload, and ideas to try", "the workload repository; your laptop"),
])}
<p>The map above shows the order; each step of its walkthrough opens the matching section below. The commands come from
the run books in the code: <code>aiplz-platform/bootstrap/README.md</code> (2.1–2.4), <code>aiplz-platform/pipelines/README.md</code>
and the pipeline YAML (2.5, 2.10), <code>aiplz-gateway-config/README.md</code> (2.6, 2.8, 2.11) and
<code>agent-staff-assistant/README.md</code> (2.7, 2.10). Results shown are what the code expects; what only a deployment
can confirm is listed in <a href="#unconfirmed">What only a deployment can confirm</a>.</p>
{call("<b>Never put a password, token or key in a file.</b> The Azure DevOps token (PAT) lives only in your terminal session "
      "(2.1) and is revoked the same day (2.4). Pipelines sign in with " + tm("workload identity federation") + " (no secrets). "
      "Apps call the gateway with " + tm("managed identity", "managed identity") + " tokens (" + ad(8) + ") and their own "
      + tm("gateway key") + ": onboarding writes it to the landing zone's " + tm("Key Vault") + " and the agent reads it there "
      "at run time, so nobody copies it (" + ad(53) + "). Files like "
      "<code>*.tfstate</code>, <code>*.auto.tfvars</code>, <code>*.backend.hcl</code>, <code>*_override.tf</code> and "
      "<code>tfplan</code> never go into git: each repository's <code>.gitignore</code> excludes them, and the push loop of 2.4 "
      "stops if one is staged.")}
{call("<b>Cost starts at 2.5</b>, when the dev gateway is created. Everything before it costs nothing or cents. Dev and prod "
      "are built the same way and each costs " + E(RES["dev"]["cost_day"]) + "; <code>lab-down</code> takes both down every "
      "night at 02:00 UTC (" + ad(21) + ", " + ad(25) + ").")}
{call("<b>How to run the commands.</b> Use <b>one terminal</b> per step and keep it open until the step is done: the "
      "variables of 1.2, <code>TF_DATA_DIR</code> and the token live in that terminal only. A new window or tab starts without "
      "them, so every step that needs them shows the variables block again. Each command block starts with the <code>cd</code> "
      "into its folder, so Terraform always runs where its files are (a run in the wrong folder plans nothing and creates an "
      "empty plan file there: delete it). <b>Use the Copy button</b>: the grey <code># …</code> notes in a block are for "
      "reading and are not copied, because zsh (the macOS shell) would pass a pasted comment to the command as extra "
      "arguments.")}
{call(PAT_LEAK, warn=True)}
<p>Stuck at a step? <a href="#trouble">If something goes wrong</a> lists the usual symptoms and what to do. The background
for every step is on the earlier pages, linked where it matters.</p>
"""


def s_before():
    rows = [
        ('<a href="#s1-1">1.1</a>', "Tools on your Mac", "az, terraform, git and python3 each print a version"),
        ('<a href="#s1-2">1.2</a>', "Your values, sign-in and the code",
         "az account show shows your lab subscription in your tenant; $LAB holds the three repositories"),
        ('<a href="#s1-3">1.3</a>', "Resource providers", E(EXPECTED["providers"])),
        ('<a href="#s1-4">1.4</a>', "Model and account quota", E(EXPECTED["model_quota"]) + "; " + E(EXPECTED["account_quota"])),
        ('<a href="#s1-5">1.5</a>', "APIM tiers in East US 2", E(EXPECTED["apim_skus"])),
        ('<a href="#s1-6">1.6</a>', "Azure DevOps hosted grant", E(EXPECTED["hosted_grant"])),
        ('<a href="#s1-7">1.7</a>', "Trial credit end date", "you know the end date and the balance; 2.5 fits at least 14 days before it"),
        ('<a href="#s1-8">1.8</a>', "Check the subscription is clean", "every check prints nothing"),
        ('<a href="#s1-9">1.9</a>', "Persona test users and groups", "five groups and three test users, each in its group"),
    ]
    return f"""
<p>Only what Terraform can't do for itself, plus the checks that tell you the trial subscription can host this lab at all.
Nothing in this chapter costs money. Each check can run again any time, for example before 2.5.</p>
{table(["Step", "What", "Check: what you should see"], rows)}
"""


def s11():
    return f"""
{chips("your Mac · Terminal", "you", "none", time="5 minutes")}
<p><b>Why:</b> the Azure CLI signs you in and runs every check on this page; Terraform runs the one bootstrap from your
laptop (2.2); git pushes the three repositories (2.4); python3 runs the test scripts (2.9, 2.11). The code pins Terraform
{E(dict(VERSIONS)["Terraform"])}, with provider lock files. The test scripts use Python's standard library only and are
written for Python 3.12.</p>
<p><b>Terraform must be exactly 1.14.5</b>, the version every pipeline installs. Other 1.x releases are allowed by the code
but don't always behave the same: 1.17, for example, treats a missing value differently in some checks, so tests that pass
in CI fail on the laptop. Homebrew's Terraform package always installs (and later upgrades to) the newest release, so this
page uses <b>tfenv</b> instead: it installs the exact version, checks the download, and inside each repository picks the
version written in its <code>.terraform-version</code> file.</p>
{todos(
    todo("t11-versions", "Check the four tools",
         cmd('''
az version            # Azure CLI
terraform version     # Terraform v1.14.5 exactly (the version the pipelines use)
git --version         # git
python3 --version     # Python (3.12 for the test scripts)
''')),
    todo("t11-install", "Install what is missing (skip if all four printed a version and Terraform is v1.14.5)",
         cmd('''
brew install azure-cli
brew install tfenv && tfenv install 1.14.5 && tfenv use 1.14.5   # Terraform exactly as the pipelines run it
brew install --cask git-credential-manager   # browser sign-in when git pushes to Azure DevOps (2.4)
''', "Terminal · only if needed")
         + "<p>git itself comes with the Xcode command line tools (<code>xcode-select --install</code>).</p>"),
    todo("t11-tf-switch", "Terraform printed another version? Switch to tfenv",
         "<p>Only if <code>terraform version</code> printed something other than v1.14.5, usually because Terraform came from "
         "Homebrew (<code>hashicorp/tap/terraform</code>). tfenv and Homebrew's Terraform both provide the "
         "<code>terraform</code> command, so remove that one first:</p>"
         + cmd('''
brew uninstall hashicorp/tap/terraform     # Homebrew's Terraform: always the newest release
brew install tfenv && tfenv install 1.14.5 && tfenv use 1.14.5
hash -r && terraform version               # Terraform v1.14.5
''', "Terminal · only if Terraform is not v1.14.5")
         + "<p>A state already written by a later 1.x (a bootstrap run with it) is normally read by 1.14.5 too: the file "
           "format is the same. If Terraform ever refuses one, use that version for that one run, for example "
           "<code>tfenv install 1.17.3</code> and then <code>TFENV_TERRAFORM_VERSION=1.17.3 terraform plan …</code>.</p>"),
)}
{check("<code>az version</code>, <code>git --version</code> and <code>python3 --version</code> each print a version",
       "<code>terraform version</code> prints <b>Terraform v1.14.5</b>, also inside each repository folder")}
"""


def s12():
    asked = table(["Variable", "Asked for", "Where to find it"], [(c(v), E(w), h) for v, w, h in YOUR_VALUES])
    return f"""
{chips("Terminal", "you", "none", "1.1", "5 minutes")}
<p><b>Why:</b> nothing in this guide or the code is tied to one tenant. Your values (tenant, subscription, Azure DevOps
organisation, mailbox) are typed once: <code>lab.py values</code> asks for each one and saves them in
<code>~/.aiplz-lab.env</code>, on this computer only. Every command reads them from there, and the guide, rebuilt
afterwards, shows them too. Then <code>lab.py copy</code> puts the three repositories into your own folder,
<code>$LAB</code>, with your values written in: that copy is what you build, commit and push to your Azure DevOps.
The repository you cloned keeps example values only, because it is public. <code>$LAB</code> sits outside OneDrive and
iCloud, and Terraform's plugin cache in <code>/tmp</code>: a synced folder would upload hundreds of megabytes of provider
binaries and Terraform's working files.</p>
{todos(
    todo("t12-values", "Save your values (once per computer; setup.sh may have asked already)",
         cmd(VALUES_SH, "Terminal · the folder you cloned")
         + "<p>It asks for each of these, says where to find it, and checks the form (a GUID, a domain…). If you are "
           "already signed in with <code>az</code>, it offers that tenant and subscription; Enter keeps the value in "
           "brackets. Run it again any time to change one. It also works out the name suffix <code>SFX</code> from the "
           f"subscription ID, as the naming module does ({ad(32)}).</p>" + asked),
    todo("t12-vars", "Load your values (again in every new terminal)", cmd(ENV_SH, "Terminal · your values")),
    todo("t12-login", "Sign in to your tenant and the lab subscription",
         cmd(LOGIN_SH)
         + "<p>The last command must show your lab subscription in your tenant (the IDs <code>echo</code> printed). If "
           "<code>az login</code> lists subscriptions to choose from, pick that one.</p>"),
    todo("t12-code", "Copy the three repositories into <code>$LAB</code>, with your values",
         cmd(COPY_SH, "Terminal · same terminal")
         + "<p>Each folder becomes a new git repository on <code>main</code>, with no commit yet (2.4 makes the first). "
           "Your organisation is written into the module sources and links, your tenant and subscription into "
           "<code>aiplz-platform/bootstrap/bootstrap.tfvars.example</code>, your mailbox into "
           "<code>aiplz-platform/environments/*/gateway.tfvars</code>. It refuses to overwrite a copy that is already "
           "there. Changed something in <code>$LAB</code> that the public repository should have too? "
           "<code>python3 \"$LAB_REPO/ai-gateway-lab/lab.py\" publish</code> copies it back with the example values "
           "put back.</p>"),
)}
{call("Your sign-in may also see subscriptions that are not part of this lab (another tenant, other subscriptions in "
      "yours). Always pass <code>--tenant</code> and <code>--subscription</code>, and never select or change those.", warn=True)}
{check("The four <code>echo</code> lines print values", "<code>az account show</code> shows your lab subscription in your "
       "tenant", "<code>ls \"$LAB\"</code> lists the three repositories")}
"""


def s13():
    rows = [(c(p), E(why)) for p, why in PROVIDERS]
    names = " ".join(p for p, _ in PROVIDERS)
    return f"""
{chips("Terminal", "you", "none", "1.2", "5–10 minutes (registration takes a few minutes each)")}
<p><b>Why:</b> a subscription can only create a resource type once its <i>resource provider</i> is registered. A trial
starts with few of them; Terraform would stop with <code>MissingSubscriptionRegistration</code> half-way through a
pipeline run. The lab needs these {len(PROVIDERS)}:</p>
{table(["Resource provider", "Needed for"], rows)}
{todos(
    todo("t13-register", f"Register all {len(PROVIDERS)}",
         cmd(f'''
for ns in {names}; do
  az provider register --namespace "$ns" --subscription "${{SUB_ID:?{V}}}" --wait
done
''') + "<p><code>--wait</code> returns when each one is registered. Registering one that is already registered is harmless.</p>"),
    todo("t13-check", f"Check all {len(PROVIDERS)}",
         cmd(f'''
for ns in {names}; do
  printf '%-32s %s\\n' "$ns" "$(az provider show --namespace "$ns" --subscription "$SUB_ID" --query registrationState -o tsv)"
done
''')),
)}
{check("Every line ends in <code>Registered</code>")}
<p><b>Only for the optional de-identification detector</b> (off in the lab; {pg("12", "5 · switch it on", "deid")}): one more
provider, for the Health Data Services de-identification service. Skip it unless you plan to switch the detector on.</p>
{cmd(f'''
az provider register --namespace Microsoft.HealthDataAIServices --subscription "${{SUB_ID:?{V}}}" --wait
''')}
<p><b>Only for a Foundry project in the standard setup</b> ({pg("12", "5 · a Foundry project", "foundry")}, {ad(50)}): the
stores that keep the agents' state in the landing zone. The basic setup (the lab's default) needs nothing more.</p>
{cmd(f'''
for ns in Microsoft.DocumentDB Microsoft.Search; do
  az provider register --namespace "$ns" --subscription "${{SUB_ID:?{V}}}" --wait
done
''')}
<p><b>Only for the optional usage pipeline</b> ({pg("12", "5 · switch it on", "usage")}, {ad(51)}): Event Hubs for the usage
events. Its function, storage and data collection rule use providers already in the list.</p>
{cmd(f'''
az provider register --namespace Microsoft.EventHub --subscription "${{SUB_ID:?{V}}}" --wait
''')}
"""


def s14():
    q = table(["Model", "Deployment type", "Limit (East US 2)", "Lab use"],
              [(c(m), E(t), E(lim), E(use)) for m, t, lim, use in QUOTA])
    return f"""
{chips("Terminal", "you", "none", "1.3 (Microsoft.CognitiveServices)", "2 minutes")}
<p><b>Why:</b> a trial subscription doesn't always get model quota. Without it the lab has no models. Run these two
commands now, and again any time (for example before 2.5) to see what is used.</p>
{todos(
    todo("t14-models", "Model quota in East US 2", cmd(QUOTA_OPENAI)),
    todo("t14-accounts", "Account quota (how many Foundry / Azure OpenAI accounts you may create)", cmd(QUOTA_ACCOUNTS)),
)}
<h3>What a trial subscription shows, and how the lab uses it</h3>
{q}
<p>Accounts: {E(EXPECTED["account_quota"])}. So the lab uses a {tm("Foundry account")} (AIServices kind), one per environment,
never a classic Azure OpenAI resource. Dev and prod share the region's quota: dev 100K + prod 300K of the 500K
{tm("Tokens per minute (TPM)", "TPM")} for gpt-5-mini. Chat runs as {tm("Global Standard")} because every
{tm("Data Zone Standard")} chat model has 0 quota ({ad(9)}); the full table is on {pg("16", "16 · Reference", "quota")}.</p>
{check("gpt-5-mini GlobalStandard shows a limit of 500K and text-embedding-3-small DataZoneStandard 1,000K",
       "AIServices.S0.AccountCount shows 100")}
"""


def s15():
    return f"""
{chips("Terminal", "you", "none", "1.3 (Microsoft.ApiManagement)", "1 minute")}
<p><b>Why:</b> both environments run {tm("APIM Standard v2", "Standard v2")} in East US 2 ({ad(5)}, {ad(6)}). Some
subscription types are refused some tiers; this asks Azure whether it offers the tier to this subscription, and where.</p>
{todos(todo("t15-skus", "List the tier and any restrictions", cmd(APIM_SKUS)))}
<p><b>Expected:</b> {E(EXPECTED["apim_skus"])}: the <code>restrictions</code> column is empty (<code>[]</code>). The query
asks for <code>StandardV2</code> only, the tier both environments use.</p>
{check("<code>StandardV2</code> lists <code>eastus2</code>, with no restrictions")}
"""


def s16():
    return f"""
{chips("dev.azure.com/" + ADO["org"], "you", "$0 (free tier)", time="2 minutes")}
<p><b>Why:</b> every deployment runs on Microsoft-hosted agents ({ad(10)}). A new organisation sometimes has to ask for the
free grant; without it no pipeline runs. The grant also sets the limits the pipelines are designed around: one job at a
time and <b>60 minutes per job</b>. Each stage is its own job, and the longest planned run, <code>lab-up</code> for one
environment, takes {E(LABUP_TIME)} in all.</p>
{todos(
    todo("t16-org", "No organisation yet? Create one, connected to your tenant",
         "<p>Sign in at <code>aex.dev.azure.com</code> with your account in the lab's tenant → <b>Create new "
         "organization</b> → the name you gave <code>lab.py values</code> (<code>echo $ADO_ORG</code>; another name? run "
         "<code>lab.py values</code> again and change it before 1.2's copy). An organisation created this way is "
         "connected to the tenant you signed in with.</p>"),
    todo("t16-grant", "Check the hosted grant",
         f"<p>{path('dev.azure.com/' + ADO['org'], 'Organization settings', 'Pipelines', 'Parallel jobs')}.</p>"
         f"<p>Expected: <b>{E(ADO['grant'])}</b>. Self-hosted: {E(ADO['self_hosted'])}.</p>"),
    todo("t16-entra", "While you are there: check the organisation is connected to your tenant's directory",
         f"<p>{path('Organization settings', 'Microsoft Entra')} names your tenant's directory (the one of "
         "<code>$TENANT_ID</code>). The persona users and groups from 1.9 can only be given access if it is.</p>"),
)}
{check("Microsoft-hosted: " + E(EXPECTED["hosted_grant"]), "The organisation is connected to your tenant")}
"""


def s17():
    plan = table(["Plan", "Credit"], [(E(a), E(b)) for a, b in CREDIT_PLAN])
    return f"""
{chips("Azure portal", "you", "none", time="2 minutes")}
<p><b>Why:</b> {E(SUB["offer"])}. When the credit is used up or the 30 days end, the spending limit stops the services
instead of billing you, so the build must fit inside that window. The plan assumes about two weeks of study sessions,
with each gateway up only while you use it:</p>
{plan}
{todos(todo("t17-credit", "Find and write down the credit end date and the balance left",
            f"<p>{path('portal.azure.com', 'Cost Management + Billing', 'Azure credits')}. Write both in "
            "<a href='#values'>Values you fill in along the way</a>.</p>"))}
{call("Start 2.5 (the first step that costs money by the hour) at least 14 days before the end date. Whether to upgrade to "
      "pay-as-you-go when the trial ends is your decision; nothing in this guide does it.", warn=True)}
{check("You know the end date and the balance, and 2.5 fits at least 14 days before it")}
"""


def s18():
    return f"""
<p><b>Why:</b> every name in the lab is fixed per subscription (the suffix comes from the subscription ID, ADR-032). Anything an
earlier run of this lab left behind (a resource group, the lab's policy assignments or custom roles, the gateway's Entra app, or a
deleted API Management service or Foundry account, which keeps its name for 48 hours until purged) makes the build fail
on a name that is taken. In a subscription that never held the lab, every check prints nothing.</p>
<p>One leftover is not a problem: a landing zone's deleted {tm("Key Vault")} stays soft-deleted for 7 days and can't be
purged (purge protection). The rebuild recovers it instead of creating a new one ({ad(53)}).</p>
{chips("Terminal", "you", "none", "1.1, 1.2", "2 minutes")}
{env_block()}
{todos(
    todo("t18-check", "Run the checks (read-only)",
         cmd('''
az group list --subscription "$SUB_ID" --query "[?starts_with(name,'rg-aiplz') || starts_with(name,'rg-agent-')].name" -o tsv
az apim deletedservice list --subscription "$SUB_ID" --query "[].name" -o tsv
az cognitiveservices account list-deleted --subscription "$SUB_ID" --query "[].name" -o tsv
az policy assignment list --subscription "$SUB_ID" --query "[?starts_with(name,'aiplz')].name" -o tsv
az role definition list --subscription "$SUB_ID" --custom-role-only true --query "[?starts_with(roleName,'aiplz')].roleName" -o tsv
az ad app list --filter "startswith(displayName,'app-aigw-')" --query "[].displayName" -o tsv
''', "Terminal · each line prints nothing")
         + f"<p>And in {path('dev.azure.com/' + ADO['org'], 'Projects')}: no project named <code>{E(ADO['project'])}</code> or "
           f"<code>{E(AGENT_PRJ)}</code>.</p>"),
    todo("t18-clean", "If a line prints a name: remove what an earlier run left",
         "<p>Follow <a href='14-operate-and-teardown.html#teardown'>14 · Full teardown</a> for that item (it has the purge "
         "commands for API Management and Foundry), then run the checks again.</p>"),
)}
"""


def s19():
    prow = [(E(p), c(g), E(by)) for p, g, by, _, _ in PERSONAS]
    users = table(["Persona", "User name", "Display name", "Group"],
                  [(E(p), c(f"{u}@{TENANT['domain']}"), E(n), c(g)) for p, u, n, g in TEST_USERS])
    groups = " ".join(g for _, g, _, _, _ in PERSONAS)
    return f"""
{chips("entra.microsoft.com", "you", "none (" + E(TENANT["licence"]) + " allows it)", "1.2", "20–30 minutes")}
<p><b>Why:</b> the lab practises five personas ({pg("02")}). Each is an Entra security group; the pipelines, repository
permissions, approvals and the FinOps workbook are given to groups, never to people. You play the platform engineer and
the gateway operator; three test users play the others, so you can sign in as Security to approve a pull request and see
what an app developer can and can't do.</p>
{table(["Persona", "Entra group", "Played by"], prow)}
<h3>The five groups in the {E(TENANT["name"])} tenant</h3>
{table(["Key in bootstrap.auto.tfvars", "Group", "Object ID (an example: yours differ, 2.2 looks them up)", "Members"],
       [(c(k), c(g), c(i), E(m)) for k, g, i, m in data.GROUP_IDS])}
<p>The bootstrap (2.2) gives rights and approvals to groups, never to users. Every group still needs a member: the branch
policies (2.4) make each repository's owning group a required reviewer, and a required-reviewer group with nobody in it
blocks every pull request. So you are in the platform engineers and the gateway operators; <b>lab-appdev</b> is in
<code>grp-agent-sta-devs</code>, the owner of <code>agent-staff-assistant</code>; <b>lab-security</b> is in
<code>grp-aiplz-security</code>, which signs off the onboarding pull requests (2.8) and changes on the network paths;
<b>lab-finops</b> is in <code>grp-aiplz-finops</code>, for the showback check T7. Each later app gets its own group,
<code>grp-agent-&lt;code&gt;-devs</code>; the other four groups are one each for the whole organisation.</p>
{todos(
    todo("t19-users", "Create the three test users",
         f"<p>{path('entra.microsoft.com', 'Identity', 'Users', 'All users', 'New user', 'Create new user')}. Let Entra "
         "<b>auto-generate</b> the password and keep it in your password manager (not in a file or a chat).</p>" + users),
    todo("t19-groups", "Create the five security groups",
         f"<p>{path('Identity', 'Groups', 'All groups', 'New group')} → Group type <b>Security</b> → the name → Membership type "
         "<b>Assigned</b> (dynamic membership needs Entra ID P1) → Owners: you → Create. Or from the terminal:</p>"
         + cmd(f'''
for g in {groups}; do
  az ad group create --display-name "$g" --mail-nickname "$g" --query "{{name:displayName, id:id}}" -o tsv
done
''')),
    todo("t19-members", "Add the members",
         "<p>You in <code>grp-aiplz-platform-engineers</code> and <code>grp-aiplz-gateway-operators</code>; each test user in "
         "the group of its persona (table above). In the portal: the group → Members → Add members. Or:</p>"
         + cmd(f'''
ME=$(az ad signed-in-user show --query id -o tsv)
az ad group member add --group grp-aiplz-platform-engineers --member-id "$ME"
az ad group member add --group grp-aiplz-gateway-operators --member-id "$ME"
''' + "".join(f'az ad group member add --group {g} --member-id "$(az ad user show --id {u}@${{TENANT_DOMAIN:?{V}}} --query id -o tsv)"\n'
              for _, u, _, g in TEST_USERS))),
    todo("t19-signin", "Sign in once as each test user",
         "<p>In a private browser window, sign in at <code>portal.azure.com</code>, change the password, and register the "
         "Authenticator app when Security Defaults asks for it. Then close the window.</p>"),
    todo("t19-ids", "Check the group object IDs",
         cmd('''az ad group list --query "[?starts_with(displayName,'grp-aiplz') || starts_with(displayName,'grp-agent')].{name:displayName, id:id}" -o table''')
         + "<p>In this tenant they match the table above; in another tenant they differ, and that is fine: you don't copy "
           "them by hand, because the first command of 2.2 writes them into the bootstrap's settings file.</p>"),
)}
{check("Five groups exist; you are in platform engineers and gateway operators",
       "lab-appdev, lab-security and lab-finops exist, are in their groups and have signed in once with MFA")}
"""


def s_build():
    return f"""
<p>The build in Azure, in the order the pieces depend on each other. Four steps run once from your laptop (2.1–2.4): they
create the state, the pipeline identities and both Azure DevOps projects, the platform team's {c(ADO["project"])} and the
staff assistant workload's {c(AGENT_PRJ)} ({ad(47)}, {ad(52)}). After that everything is a pipeline you start, watch and approve, as the platform
team would in the hospital.</p>
<p>Dev and prod are built the same way: {tm("APIM Standard v2", "Standard v2")} with an inbound private endpoint and outbound
{tm("VNet integration")}, applied up to twice in one job ({tm("two-pass apply")}, {ad(6)}, {ad(35)}). The first time, dev comes up
with <code>lab-up</code>, environment <b>dev</b>, <b>Platform only</b> (2.5): it marks dev as up and builds the platform only.
The gateway-config CD (2.6) and the agent CD (2.7) then run by hand, one at a time, so you see each piece; the onboarding
pull request (2.8) attaches the app and the tests (2.9) prove it. Prod comes up in one full <code>lab-up</code> run, which
starts the agent's own <code>agent-staff-assistant-up</code> in <code>{AGENT_PRJ}</code> once T2 and T9 have proved the gateway from outside
(2.10), and gets its own onboarding (2.11). From then on <code>lab-up</code> (environment dev | prod) and <code>lab-down</code>
(both | dev | prod) bring either one up and down; the agent follows lab-up by itself and goes off half an hour before
lab-down ({ad(25)}).</p>
{call("<b>Plan 2.5–2.9 for one sitting (about two hours).</b> <code>lab-down</code> runs every night at 02:00 UTC and takes "
      "dev down too (the agent's own <code>agent-staff-assistant-down</code> turns the app off at 01:30). If a night falls in "
      "between, run <code>lab-up</code> with environment <b>dev</b> the next day (tick <b>Platform only</b> if you were still "
      "before 2.6; leave it off from 2.6 on) and carry on from the step you were on. While an environment is down, every CD "
      "stage for it is skipped with a warning before any approval is asked: the tag <code>lab-state</code> on "
      "<code>rg-aiplz-net-&lt;env&gt;-eus2</code> says whether it is up (" + ad(29) + ").", warn=True)}
<p>The Python scripts some steps run (in <code>aiplz-platform/scripts/</code>) use the standard library only and your
<code>az login</code>; they are written for Python 3.12 (check with <code>python3 --version</code>).</p>
{talk("Bootstrap is the one place a person runs Terraform with high rights. A hospital does it once per tenant, under a "
      "change record and a just-in-time role (PIM), and then only pipelines change the estate.",
      "PATs are often restricted by organisation policy. The same bootstrap can run as a service principal or managed "
      "identity added to Azure DevOps; the lab uses a one-day PAT and revokes it.",
      "Prod approvals are the evidence a change board asks for: who signed off, which saved plan, which image digest ("
      + ad(33) + ").")}
"""


def s_unconfirmed():
    rows = [
        ("The PAT's custom scopes may set each project's pipeline settings (if Azure DevOps refuses: a one-day Full access "
         "token for that apply, revoked right after)", '<a href="#s2-2">2.2</a>'),
        ("The agent project's build identity exists right after the project is created and the bootstrap finds it by name; "
         "as a Reader of " + c(ADO["project"]) + " it can check out aiplz-platform, fetch the module sources and see lab-up "
         "(" + ad(47) + ")", '<a href="#s2-2">2.2</a>, <a href="#s2-7">2.7</a>'),
        ("lab-up's " + c("lab_prove_<env>") + " starts exactly one " + c("agent-staff-assistant-up") + " run across "
         "projects, and " + c("Resources.TriggeringAlias") + " picks its environment (" + c("labUpProd") + " → prod)",
         '<a href="#s2-10">2.10</a>'),
        ("The prod-only paths: prod approvals in both projects, branch control on the prod apply connections, and the "
         "agent's fallback from " + c("env-prod") + " to the digest behind " + c("env-dev"),
         '<a href="#s2-10">2.10</a>, <a href="#s2-11">2.11</a>'),
        ("APIM's " + c("llm-content-safety") + " in the app's fragment refuses a prompt injection with 403 "
         "(Prompt Shields)", '<a href="#s2-9">2.9</a> (' + tl("T6") + ")"),
        ("A " + c("lab-up") + " after a " + c("lab-down") + " recovers the soft-deleted gateway "
         "(" + c("recover_soft_deleted") + ", " + ad(35) + ")", '<a href="#operate">chapter 4</a> (the first lab-up after a lab-down)'),
        ("Calls through the gateway's private endpoint show a private endpoint connection or the app's private address to "
         + c("/openai") + "'s source rule (else every app call gets 403 " + c("private_access_only") + ", " + ad(50) + ")",
         '<a href="#s2-9">2.9</a> (' + tl("T1") + ")"),
        ("Foundry requests a token for the custom audience " + c("api://app-aigw-<env>") + ", its calls to the gateway do not "
         "stream, the static model list puts the deployment in the path, the agent service works behind the Foundry "
         "resource's network rules (" + ad(50) + "), and the connection's custom " + c("api-key") + " header reaches the "
         "gateway (" + ad(53) + ")", '<a href="#foundry">chapter 5</a> (' + tl("T12") + ")"),
        ("Azure Policy refuses a model deployment in an agent resource group before the parent account is looked up ("
         + ad(36) + ")", tl("T10")),
        ("APIM's built-in all-access subscription is " + c("master") + ", and the " + c("apis") + " stack's "
         + c("suspended") + " state sticks (" + ad(53) + ")", '<a href="#s2-6">2.6</a>'),
        ("APIM's own key refusals reach " + c("on-error") + ", so they answer in the uniform shape (" + c("subscription_key_missing")
         + ", " + c("subscription_key_invalid") + ", " + ad(53) + ")",
         '<a href="#s2-9">2.9</a> (' + tl("T2") + ", " + tl("T14") + ")"),
        ("The onboarding state writes the " + tm("gateway key") + " over the management plane into a Key Vault with public "
         "access off, from a Microsoft-hosted agent; the role on that one secret lets the agent read it and no other ("
         + ad(53) + ")", '<a href="#s2-8">2.8</a> (' + tl("T1") + ")"),
        ("After a rotation the running agent makes one refused call, reads its key again and retries (App Insights: one 401, "
         "one Key Vault call, one 200)", '<a href="#rotate-key">4 · Rotate a gateway key</a>'),
    ]
    return f"""
<p>The offline checks (<code>make all</code> in each repository: formatting, validation, Terraform tests with mocked
providers, linting, security scanning, the Python tests) prove the code is what was meant. A few facts only a deployment
can show. Each is listed here with the step where it first shows up; if one fails there, the step's notes and
<a href="#trouble">If something goes wrong</a> say what to do, and each has a small, local fix.</p>
{table(["Not yet confirmed on a deployment", "First seen in"], rows)}
<p>The ADRs name the same items under their consequences ({pg("15")}).</p>
"""


def s21():
    scopes = table(["Scope", "Access", "For"], [(E(s), E(a), E(f)) for s, a, f in PAT_SCOPES])
    return f"""
{chips("dev.azure.com/" + ADO["org"] + ", then Terminal", "you", "none",
       "chapter 1; organisation owner (or Project Collection Administrator) in " + E(ADO["org"]), "10 minutes")}
<p><b>Why:</b> the Azure DevOps objects (project, repositories, service connections, environments, variable groups,
pipelines) are created by Terraform's Azure DevOps provider, which signs in with a personal access token from the
variable <code>AZDO_PERSONAL_ACCESS_TOKEN</code>. It is the only secret in the whole build: it lives in one terminal for
one day and is revoked in 2.4. Open that terminal now: 2.2–2.4 all run in it.</p>
{todos(
    todo("t21-term", "Open the terminal for 2.1–2.4: variables and sign-in",
         cmd(ENV_SH, "Terminal · variables (from 1.2)") + cmd(LOGIN_SH, "Terminal · sign in")),
    todo("t21-create", "Create the PAT: 1 day, custom scopes",
         f"<p>{path('dev.azure.com/' + ADO['org'], 'User settings (top right)', 'Personal access tokens', '+ New Token')} → "
         f"organisation <b>{E(ADO['org'])}</b> → expiry <b>1 day</b> (custom) → <b>Custom defined</b>, with these scopes "
         "(from <code>aiplz-platform/bootstrap/README.md</code>; the provider documents no per-resource list):</p>" + scopes
         + "<p>Don't copy the token anywhere yet.</p>"),
    todo("t21-hand", "Hand it to the terminal",
         PAT_HOW + cmd(PAT_SH, "Terminal · the token, from the clipboard")
         + "<p>Closing the terminal forgets the token. If you close it before 2.4, create a new token (Azure DevOps shows a "
           "token only once) and run this line again.</p>"),
)}
{call(PAT_LEAK, warn=True)}
{check("The terminal printed <i>PAT received</i>", "<code>az account show</code> shows " + E(SUB["name"]),
       "The token exists nowhere else: not in a file, a note or a chat")}
"""


def s22():
    rgs = ", ".join(c(x) for x in (SHARED["rg_state"], SHARED["rg_cicd"], SHARED["rg_app_shared"]))
    env_rgs = c("rg-aiplz-{net,mon,ai,gw}-<env>-eus2") + ", " + c("rg-agent-sta-<env>-eus2")
    creates = table(["Area", "What bootstrap creates (from its README)"], [
        ("Resource groups", f"13: {rgs}; per environment {env_rgs}. {c(RES['dev']['rg_net'].replace('-dev-', '-<env>-'))} starts with "
                            f"the tag <code>lab-state = down</code> ({ad(29)})"),
        ("State", f"{c(SHARED['state_sa'])}: Entra only (shared keys off), versioning, 30-day soft delete, a public endpoint (lab "
                  "compromise), protected from destroy; containers " + ", ".join(c(x) for x in SHARED["state_containers"])
                  + f" ({ad(11)})"),
        ("Registry", f"{c(SHARED['acr'])}: {E(SHARED['acr_sku'])} ({ad(12)})"),
        ("Pipeline identities", f"12 user-assigned managed identities in {c(SHARED['rg_cicd'])} (plan + apply × 3 repositories × "
                                f"dev/prod), each federated with its service connection; their rights ({ad(30)}), including three "
                                "custom roles: <i>aiplz Terraform Plan Reader</i> for the plan identities; <i>aiplz Gateway Key "
                                f"Writer</i> for {c('id-aiplz-gwcfg-apply-<env>')} on each workload's resource group, with RBAC "
                                "Administrator there limited to Key Vault Secrets User; <i>aiplz Deleted Key Vault Reader</i> on the "
                                f"subscription for each workload's apply identity ({ad(53)})"),
        ("Microsoft Graph", "<code>Application.Read.All</code> for the platform plan and apply identities, "
                            "<code>Application.ReadWrite.OwnedBy</code> for the platform apply identity"),
        ("Azure DevOps", "two projects (" + ad(47) + "): "
                         + "; ".join(f"{c(p_['name'])} with " + ", ".join(c(r) for r in p_["repos"]) + f" (empty), {p_['connections']} "
                                     f"service connections, {p_['pipelines']} pipelines, {p_['environments']} environments"
                                     for p_ in ADO["projects"])
                         + ". In both, the pipeline settings at their strictest (job authorization scope limited to the "
                         "project, repositories protected in YAML pipelines). Branch control (main only) on the three prod "
                         "apply connections; approvals on the prod environments "
                         + ", ".join(c(e) for e, _ in ADO_ENVS if e.endswith("-prod")) + "; variable groups "
                         + ", ".join(c(v) for v in VAR_GROUPS) + f" in each project; the {len(PIPELINES)} pipelines of {pg('09')}; "
                         "the persona groups' rights; " + E(ADO["build_identity"]) + " joins the Readers of " + c(ADO["project"])),
    ])
    return f"""
{chips("Terminal · <code>aiplz-platform/bootstrap</code> (the terminal of 2.1)", "you",
       "cents a day (state storage, registry)",
       "2.1; 1.3 all registered; 1.9 group IDs; Owner on " + E(SUB["name"]) + "; Global Administrator or Privileged Role "
       "Administrator (the Graph grants)", "about 20 minutes")}
<p><b>Why:</b> pipelines need somewhere to keep state, identities to run as, and Azure DevOps projects to run in, before
the first pipeline can exist. That chicken-and-egg is solved once, from your laptop, with local state (moved into the
storage account in 2.3).</p>
{creates}
{todos(
    todo("t22-settings", "Write the settings file (with your group IDs) and switch on local state for this first run",
         "<p>The settings file <code>bootstrap.auto.tfvars</code> doesn't exist yet. This copies the example, writes each "
           "group's object ID (looked up by name) and stops you if one is missing; then it switches on local state.</p>"
         + cmd(f'''
cd "${{LAB:?{V}}}/aiplz-platform/bootstrap" && export TF_DATA_DIR=/tmp/tfdata/aiplz-bootstrap
cp bootstrap.tfvars.example bootstrap.auto.tfvars && for k in {" ".join(f"{k}={g}" for k, g, _, _ in data.GROUP_IDS)}; do id=$(az ad group show --group "${{k#*=}}" --query id -o tsv) && sed -i '' "s|^\\( *${{k%%=*}} *= *\\)\\"00000000-0000-0000-0000-000000000000\\"|\\1\\"$id\\"|" bootstrap.auto.tfvars; done
grep -q "00000000-0000-0000-0000-000000000000" bootstrap.auto.tfvars && echo "STOP: a group ID is missing (1.9)" || echo "All five group IDs filled in."
cp backend_override.tf.example backend_override.tf      # local state for this first run only (2.3 removes it)
''', "Terminal · aiplz-platform/bootstrap")
         + "<p>Both files are git-ignored and hold nothing secret. Tenant, subscription, organisation URL and the platform "
           "project's name (" + c(ADO["project"]) + ") come from the example, where <code>lab.py copy</code> wrote your "
           "values (1.2). The workload team's group sits in the "
           "<code>agent_workloads</code> entry <code>sta</code>, which also vends its project " + c(AGENT_PRJ) + " (" + ad(47)
           + ", " + ad(52) + "). "
           "<code>enable_branch_policies = false</code> stays for this first apply: a policy would refuse the first push, "
           "and 2.4 switches it on. The file then reads:</p>"
         + cmd("persona_group_object_ids = {\n"
               + "".join(f'  {k:<18} = "{i}" # {g}\n' for k, g, i, _ in data.GROUP_IDS if k != "developers_group_object_id")
               + "}\n\nagent_workloads = {\n  sta = {\n"
               + f'    repository_name            = "{REPOS[2]["name"]}"\n'
               + "".join(f'    {k} = "{i}" # {g}\n' for k, g, i, _ in data.GROUP_IDS if k == "developers_group_object_id")
               + "  }\n}\n\nenable_branch_policies = false",
               "aiplz-platform/bootstrap/bootstrap.auto.tfvars (part)")),
    todo("t22-plan", "Plan (the terminal of 2.1, with the token)",
         cmd(f'''
cd "${{LAB:?{V}}}/aiplz-platform/bootstrap" && export TF_DATA_DIR=/tmp/tfdata/aiplz-bootstrap
terraform init -input=false
terraform plan -input=false -out=tfplan
terraform show -no-color tfplan | grep -E "^  # |^Plan:"   # one line per resource, then the totals
''') + "<p>It should only <b>create</b>: every line reads <i>will be created</i> and the last one <i>Plan: N to add, 0 "
           "to change, 0 to destroy</i>. A <i>401 Unauthorized</i> from Azure DevOps names the scope the token lacks: edit "
           "the token, add it, plan again. Never apply a plan you have not read: if a line is unclear, look it up in the "
           "provider's documentation first.</p>"),
    todo("t22-apply", "Apply exactly the plan you read, then note the suffix",
         cmd('''
terraform apply tfplan            # ends with a 120 s wait for role propagation
terraform output                  # name_suffix, state account, project URLs, repository URLs …
[ "$(terraform output -raw name_suffix)" = "$SFX" ] && echo "Suffix $SFX, as in ~/.aiplz-lab.env" || echo "STOP: name_suffix differs from SFX"
''') + "<p><code>name_suffix</code> is derived from the subscription ID (" + ad(32) + "), the same formula "
           "<code>lab.py values</code> used for <code>SFX</code>, so the last line prints <i>Suffix …, as in "
           "~/.aiplz-lab.env</i>. A <i>STOP</i> means the bootstrap ran against another subscription than "
           "<code>$SUB_ID</code>: check <code>bootstrap.auto.tfvars</code> before going on.</p>"
           "<p>If the apply stops on the pipeline settings of a project with <i>401 Unauthorized</i>, the custom scopes are "
           "not enough for that API (not yet confirmed on a deployment, <a href='#unconfirmed'>see the list</a>): create a "
           "one-day <b>Full access</b> token instead, "
           "hand it to the terminal as in 2.1, apply again, and revoke it in 2.4 as planned. "
           "If it stops at <code>data.azuredevops_identity_user.app_build_service</code> (<i>Could not find user</i>), "
           "the agent project's build identity does not exist yet: apply again a minute later, or add <b>"
           + E(ADO["build_identity"]) + "</b> to the Readers of " + c(ADO["project"]) + " by hand ("
           + path("Project settings", "Permissions", "Readers", "Members", "Add") + ").</p>"),
    todo("t22-pipeset", "Check the pipeline settings of both projects",
         f"<p>In {c(ADO['project'])} and in {c(AGENT_PRJ)}: {path('Project settings', 'Pipelines', 'Settings')} shows "
         "<i>Limit job authorization scope to current project</i> and <i>Protect access to repositories in YAML "
         "pipelines</i> <b>on</b>. The bootstrap sets them in every project it owns; the pipelines are written for both.</p>"),
    todo("t22-people", "Give the two test users access to Azure DevOps",
         f"<p>{path('Organization settings', 'Users', 'Add users')} → <code>lab-security</code> and <code>lab-appdev</code> → "
         f"access level <b>Basic</b> (the first five users are free) → projects {c(ADO['project'])} and {c(AGENT_PRJ)}. "
         f"The bootstrap gives the rights inside the projects: {c('grp-agent-sta-devs')} is Contributor in {c(AGENT_PRJ)} and "
         f"Reader in {c(ADO['project'])} (onboarding pull requests); Security is a Reader in {c(AGENT_PRJ)} and a required "
         "reviewer on the network and onboarding paths. FinOps needs no Azure DevOps access.</p>"),
    todo("t22-check", "Check what was created",
         cmd(f'''
az group list --subscription "$SUB_ID" \\
  --query "[?starts_with(name,'rg-aiplz') || starts_with(name,'rg-agent-sta')].name" -o tsv     # 13 names
az identity list --resource-group {SHARED["rg_cicd"]} --subscription "$SUB_ID" --query "[].name" -o tsv   # 12 names
az role definition list --subscription "$SUB_ID" --custom-role-only true \\
  --query "[?starts_with(roleName,'aiplz')].roleName" -o tsv                               # 3 names
''')),
)}
{check("Azure DevOps shows two projects: " + "; ".join(
           f"{c(p_['name'])} with {len(p_['repos'])} empty repositor{'y' if len(p_['repos']) == 1 else 'ies'}, {p_['connections']} "
           f"service connections, {p_['environments']} environments, 3 variable groups, {p_['pipelines']} pipelines"
           for p_ in ADO["projects"]) + " (plus the default repository Azure DevOps names after each project: 2.4 deletes it)",
       "Both projects have the two pipeline settings on; lab-security and lab-appdev have Basic access",
       "Azure shows the 13 resource groups, the state account, the registry, the 12 identities and the three custom roles "
       "<i>aiplz Terraform Plan Reader</i>, <i>aiplz Gateway Key Writer</i> and <i>aiplz Deleted Key Vault Reader</i>",
       "The suffix check printed <i>Suffix …, as in ~/.aiplz-lab.env</i>")}
"""


def s23():
    return f"""
{chips("Terminal (same folder, same terminal)", "you", "none", "2.2", "5 minutes")}
<p><b>Why:</b> the bootstrap's own state is still a file on your laptop. Moving it into its own container,
{c(SHARED["state_containers"][0])}, means the next bootstrap change can start from any machine you sign in on, and the
laptop copy can be deleted. Only the person who runs bootstrap has data rights on that container; no pipeline does
({ad(30)}).</p>
{todos(
    todo("t23-state", "Move the state into its container",
         cmd('''
terraform output -raw backend_hcl > bootstrap.backend.hcl   # git-ignored; keep it for later bootstrap runs
rm backend_override.tf
terraform init -migrate-state -backend-config=bootstrap.backend.hcl   # answer yes
rm -f terraform.tfstate terraform.tfstate.backup tfplan   # the backup exists only if a state was overwritten
''') + "<p><i>403 AuthorizationPermissionMismatch</i>: your data role has not propagated yet. Wait 5–10 minutes and run "
       "the <code>terraform init -migrate-state …</code> line again.</p>"),
    todo("t23-check", "Check the state is in the account",
         cmd(f'''
az storage blob list --account-name "{nm(SHARED["state_sa"])}" --container-name {SHARED["state_containers"][0]} --auth-mode login \\
  --query "[].name" -o tsv                                   # bootstrap/bootstrap.tfstate
''')),
)}
{check("The blob list shows <code>bootstrap/bootstrap.tfstate</code>",
       "No <code>terraform.tfstate</code> or <code>backend_override.tf</code> is left in the folder; "
       "<code>bootstrap.backend.hcl</code> is (git-ignored)")}
"""


def s24():
    loop = "\n".join([
        f'for r in {" ".join(f"{PROJECT_OF[r]}/{r}" for r in REPO_NAMES)}; do',
        '  cd "$LAB/${r#*/}" || break',
        '  git add -A',
        "  if git diff --cached --name-only | grep -E '\\.tfstate|\\.auto\\.tfvars|\\.terraform/|backend\\.hcl|tfplan|_override\\.tf$'; then",
        '    echo "STOP: a local-only file is staged in ${r#*/}"; break',
        '  fi',
        '  git commit -qm "First version"',
        f'  git remote add origin "https://dev.azure.com/${{ADO_ORG:?{V}}}/${{r%%/*}}/_git/${{r#*/}}"',
        '  git push -u origin main',
        f'  if [ "${{r#*/}}" = {REPO_NAMES[0]} ]; then git tag {RELEASE_TAG} && git push origin {RELEASE_TAG} main:refs/heads/{data.RELEASE_BRANCH}; fi',
        'done',
    ])
    reviewers = [(c(g), E(m)) for k, g, _, m in data.GROUP_IDS if k != "finops"]
    return f"""
{chips("Terminal, then Azure DevOps", "you", "none", "2.3", "20 minutes")}
<p><b>Why:</b> from here on the code in Azure DevOps is the only source pipelines deploy from. <code>aiplz-platform</code>
goes first, <b>with the tag {c(RELEASE_TAG)} and the branch {c(data.RELEASE_BRANCH)}</b>: the other repositories' pipelines take
the shared templates from <code>aiplz-platform@refs/heads/{data.RELEASE_BRANCH}</code> (a branch, because prod's branch check
refuses a tag, {ad(54)}), and their Terraform takes <code>modules/naming</code> and
<code>modules/agent-landing-zone</code> at <code>?ref={RELEASE_TAG}</code>. Each repository goes to its own project:
<code>aiplz-platform</code> and <code>aiplz-gateway-config</code> to {c(ADO["project"])}, <code>agent-staff-assistant</code> to
{c(AGENT_PRJ)} ({ad(47)}; <code>terraform output repository_urls</code> lists the three addresses). Each folder in
<code>$LAB</code> is already a git repository on the branch <code>main</code> (1.2's copy), with no commit and no remote yet: the loop makes the first commit, adds
the remote and pushes. Branch policies on <code>main</code> are switched on <i>after</i> this first push (a policy would
block it); then the PAT is no longer needed.</p>
{todos(
    todo("t24-push", "Push the three repositories, and the tag",
         "<p>The first push opens a browser sign-in (Git Credential Manager). The loop stops if a local-only file is staged: "
         "then push nothing more until that file is git-ignored or deleted.</p>" + cmd(loop, "Terminal · same terminal (LAB is set)")),
    todo("t24-cd", "Run <code>aiplz-platform-cd</code> by hand once, and approve governance",
         "<p>The pushes start <b>no</b> pipeline runs: the bootstrap created the pipeline definitions before their YAML "
         "existed, so Azure DevOps doesn't connect the first pushes to them. That is expected; the pipelines themselves "
         "are fine. Start the platform CD by hand: " + path(ADO["project"], "Pipelines", "aiplz-platform-cd", "Run pipeline",
         "branch main", "Run") + ".</p><ul>"
         "<li>It plans the subscription-wide governance stack (Azure Policy guardrails and the budget, " + ad(36) + ", "
         + ad(21) + ") and <b>asks for the <code>aiplz-platform-prod</code> approval once: approve it</b>.</li>"
         "<li>Both environments are <code>down</code> (" + ad(29) + "), so every environment stage is skipped with a "
         "warning; nothing needs cancelling.</li></ul>"
         "<p>The other pipelines run by hand in their own steps: <code>aiplz-gateway-config-cd</code> in 2.6, "
         "<code>agent-staff-assistant-cd</code> (in " + c(AGENT_PRJ) + ") in 2.7, which also builds the agent's first image. "
         "A first run may ask to <b>Permit</b> a resource: bootstrap authorised them all, so it should not. If it does, "
         "permit it and note which one (see <a href='#trouble'>If something goes wrong</a>).</p>"),
    todo("t24-defrepo", "Delete the default repository of each project",
         "<p>Azure DevOps creates a repository named after each new project (" + c(ADO["project"]) + ", " + c(AGENT_PRJ)
         + "). The lab doesn't use them, and the repository picker in <b>Repos</b> may open one first. In each project: "
         + path("Project settings", "Repositories", "the repository named after the project", "Delete") + " (type the name to "
         "confirm). Delete it only now that the lab repositories hold their files; if Azure DevOps refuses (the last "
         "repository of a project), disable it instead.</p>"),
    todo("t24-policies", "Switch on the branch policies on <code>main</code>",
         "<p>In the settings file, so that later bootstrap runs keep them. Run it in <b>the terminal of 2.2 and 2.3</b>: it "
         "still has the variables, your sign-in, the PAT (the bootstrap writes the policies to Azure DevOps with it) and "
         "<code>TF_DATA_DIR</code>, the folder where Terraform keeps its working files for the bootstrap, outside OneDrive.</p>"
         "<p><b>Only if you closed that terminal:</b> open a new one and run the variables and sign-in of <a href='#s2-1'>2.1</a>, "
         "copy the PAT again and run 2.1's PAT line (or make a new PAT if you no longer have it), then these two lines. "
         "Without them Terraform does not find the bootstrap's state in Azure and its plan would create everything again.</p>"
         + cmd('''
cd "$LAB/aiplz-platform/bootstrap" && export TF_DATA_DIR=/tmp/tfdata/aiplz-bootstrap
terraform init -input=false -backend-config=bootstrap.backend.hcl   # reconnects to the state of 2.3
''', "Terminal · only in a new terminal")
         + "<p>Then, in either case:</p>"
         + cmd('''
cd "$LAB/aiplz-platform/bootstrap"
sed -i '' 's/^enable_branch_policies *= *false/enable_branch_policies = true/' bootstrap.auto.tfvars
terraform plan -out=tfplan        # only branch policies added (main; release/* in aiplz-platform), branch control verifies protection
terraform apply tfplan && rm tfplan
''') + "<p>The plan adds the branch policies and updates the branch control checks; it destroys nothing. If it wants to "
       "create the projects or the state account again, Terraform is not connected to the state: stop, and run the two "
       "lines above. In aiplz-platform every policy also covers the release branches (<code>release/v1</code>, " + ad(54) + "). What the policies require: one reviewer "
       "(in the solo lab you may approve your own pull request), resolved comments, the repository's CI pipeline as build "
       "validation, the owning persona's group as reviewer, and Security on network and onboarding paths.</p>"
       + call("<b>Every required-reviewer group needs a member</b>, or no pull request in its repository can complete. They "
              "all have one since 1.9: " + "; ".join(f"{g} → {m}" for g, m in reviewers) + ".")),
    todo("t24-check", "Check governance is in place",
         cmd('''az policy assignment list --scope "/subscriptions/$SUB_ID" --query "[?starts_with(name,'aiplz')].name" -o tsv''')
         + "<p>Seven names: <code>aiplz-deny-ai-public-access</code>, <code>aiplz-deny-ai-key-access</code>, "
           "<code>aiplz-allowed-locations</code>, <code>aiplz-audit-apim-private-link</code>, "
           "<code>aiplz-deny-model-deployments</code>, <code>aiplz-deny-ai-accounts-outside-platform</code>, "
           "<code>aiplz-deny-ml-workspaces</code>.</p>"),
    todo("t24-revoke", "<b>Revoke the PAT</b>",
         f"<p>{path('User settings', 'Personal access tokens', 'the token', 'Revoke')}. Close the terminal it was in.</p>"),
)}
{check("Each repository shows its files on <code>main</code> in its project; <code>aiplz-platform</code> has the tag "
       + c(RELEASE_TAG) + "; no default repository is left (or it is disabled)",
       "aiplz-platform-cd ran once: the governance stage passed its approval and applied seven <code>aiplz-</code> policy assignments and the budget",
       "A direct push to <code>main</code> is now refused", "The PAT is revoked")}
"""


def s25():
    r = RES["dev"]
    (out_s, out_cidr, _), (pe_s, pe_cidr, _) = NET["dev"]["hub"]["subnets"][:2]
    return f"""
{chips("Azure DevOps · <code>lab-up</code> (environment: dev, Platform only)", "you start and watch",
       "<b>dev starts: " + E(r["cost_day"]) + "</b>", "2.4; 1.7 leaves ≥ 14 days",
       "about " + E(LABUP_TIME.replace(" min", " minutes")))}
<p><b>Why:</b> the AI hub for dev. <code>lab-up</code> first sets <code>lab-state = up</code> on
{c(r["rg_net"])} ({ad(29)}), then applies the platform stacks in order ({ad(34)}): <b>network</b> (hub VNet, subnets,
NSGs, private DNS zones, {pg("04")}) → <b>monitoring</b> ({c(r["law"])}, {c(r["appi"])}) → <b>identity</b> (the gateway's
Entra app {c(r["entra_app"])}) → <b>ai-services</b> (the {tm("Foundry account")}, its two model deployments and private
endpoint) → <b>gateway</b> ({pg("05")}). Each stack is a plan stage (the read-only identity saves the plan) and, when the
plan has changes, an apply stage that applies exactly that plan; dev has no approval ({ad(33)}).</p>
<p>The gateway is {E(r["apim_sku"])}. Azure won't create it with public access disabled, so its apply job applies up to twice:
<b>pass 1</b> creates it open, with its private endpoint {c(r["pe"][0])} in {c(pe_s)} ({c(pe_cidr)}) and outbound
integration in {c(out_s)} ({c(out_cidr)}); it then plans again, and <b>pass 2</b> sets public access as
<code>foundry_agents_enabled</code> says: kept for the {tm("Foundry entrance")} (dev and prod, {ad(50)}), closed without it
({tm("two-pass apply")}, {ad(35)}). The gateway publishes nothing until 2.6, so the minutes between the passes expose an
empty gateway only. <b>Platform only</b> leaves out gateway-config and the outside tests, so no agent is started either:
their turn is 2.6–2.9.</p>
{env_block(build=True)}
{todos(
    todo("t25-run", "Run <code>lab-up</code>: environment dev, Platform only ticked",
         f"<p>{path('Pipelines', 'lab-up', 'Run pipeline')} → <b>Environment</b>: <code>dev</code> → tick <b>Platform only "
         f"(first build, guide 2.5)</b> → <b>Run</b>.</p>"),
    todo("t25-watch", "Watch the stages",
         "<p><i>lab-state = up (dev)</i>, then plan and apply for network, monitoring, identity, ai-services and gateway. The "
         "gateway's apply job applies the saved plan and plans again: with the Foundry entrance on (dev) public access stays on, "
         "so normally nothing is left to apply; with it off, the second apply changes one setting, <code>publicNetworkAccess</code>.</p>"),
    todo("t25-check", "Check: dev is up, the gateway's public access matches the switch, its private endpoint, the models and the DNS zones",
         cmd(f'''
python3 "$LAB/aiplz-platform/scripts/lab_state.py" get --environment dev                               # up
python3 "$LAB/aiplz-platform/scripts/t9_gateway_public_access.py" --suffix "$SFX" --environment dev --require-up   # T9
az apim show --name "{nm(r["apim"])}" --resource-group {r["rg_gw"]} \\
  --query virtualNetworkConfiguration.subnetResourceId -o tsv      # ends in /subnets/{out_s}
az network private-dns record-set a list --zone-name {GW_ZONE} --resource-group {r["rg_net"]} \\
  --query "[].{{name:name, ip:aRecords[0].ipv4Address}}" -o table   # the gateway name → an address in {pe_cidr}
az cognitiveservices account deployment list --name "{nm(r["foundry"])}" --resource-group {r["rg_ai"]} \\
  --query "[].{{name:name, type:sku.name, capacity:sku.capacity}}" -o table
az network private-dns zone list --resource-group {r["rg_net"]} --query "[].name" -o tsv
''') + f"<p>The second line is {tl('T9')} for dev: it prints a JSON report whose result is <code>PASS</code> when "
       "<code>publicNetworkAccess</code> matches <code>foundry_agents_enabled</code>: <code>Enabled</code> in the lab (the "
       "Foundry entrance, " + ad(50) + "), <code>Disabled</code> where the switch is off.</p>"),
)}
{check("<code>lab_state.py get</code> prints <code>up</code>; the T9 report says <code>PASS</code> (StandardV2, Enabled for the Foundry entrance)",
       f"Outbound subnet {c(out_s)}; {c(GW_ZONE)} holds an A record for the gateway name pointing to its private endpoint "
       f"{c(r['pe'][0])}: an address in {c(pe_s)} {c(pe_cidr)} (≈ {pe_net('dev')}, assigned at deploy)",
       "Deployments: " + " and ".join(f"{c(m)} {E(t)} {cap}" for m, t, cap, _ in r["models"]),
       "Zones: " + ", ".join(c(z) for z, _, _, _ in DNS["dev"]))}
"""


def s26():
    r = RES["dev"]
    api, apipath, _, _ = data.GATEWAY_APIS[0]
    return f"""
{chips("Azure DevOps · <code>aiplz-gateway-config-cd</code>", "you start and watch", "none extra", "2.5", "about 10 minutes")}
<p><b>Why:</b> the gateway exists but publishes nothing yet. This run checks that dev is up, then applies, in order
({ad(37)}, {ad(52)}): every landing-zone file and every agent's onboarding file (none yet) → <b>apis</b>: the <code>{api}</code> API at <code>{apipath}</code> with two
operations only, chat completions and embeddings ({ad(39)}), its backends, the shared policy fragments (token
validation, errors, header stripping, token metrics, content safety, the PII step and its restore, {ad(48)}), the
diagnostic without message bodies ({ad(40)})
and an empty caller registry ({ad(38)}) → removed agents, then removed landing zones (none). Since {ad(53)} the API also
requires a {tm("subscription key")}, and <code>apis</code> suspends APIM's built-in all-access subscription, so the only keys
that will ever open it are the agents' own {tm("gateway key", "gateway keys")}, created by their onboarding (2.8). Prod is
down, so its stages are skipped with a warning. No agent is onboarded, so every call is still refused: that is the point
({pg("05")}).</p>
{env_block(build=True)}
{todos(
    todo("t26-run", "Run it: this is its turn",
         f"<p>{path('Pipelines', 'aiplz-gateway-config-cd', 'Run pipeline', 'branch main', 'Run')}.</p>"),
    todo("t26-check", "Check the API, its two operations, and that the all-access subscription is suspended",
         cmd(f'''
az apim api list --service-name "{nm(r["apim"])}" --resource-group {r["rg_gw"]} \\
  --query "[].{{api:name, path:path, key:subscriptionRequired}}" -o table
az apim api operation list --service-name "{nm(r["apim"])}" --resource-group {r["rg_gw"]} --api-id {api} \\
  --query "[].{{operation:name, method:method, url:urlTemplate}}" -o table
az rest --method get --query properties.state -o tsv \\
  --url "https://management.azure.com/subscriptions/$SUB_ID/resourceGroups/{r["rg_gw"]}/providers/Microsoft.ApiManagement/service/{nm(r["apim"])}/subscriptions/master?api-version=2024-05-01"
''') + "<p>The last command reads the built-in all-access subscription's state only (a GET never returns its keys). Its "
       "ID is <code>master</code>, and the apis stack suspends it at every run (both confirmed on 15 Dec).</p>"),
)}
{check(f"The API list shows {c(api)} at {c(apipath.lstrip('/'))} with <code>key</code> <code>True</code>, and two operations "
       "(chat completions, embeddings)",
       "The all-access subscription's state is <code>suspended</code>",
       "The prod stages were skipped with a warning (prod is down)")}
"""


def s27():
    r = RES["dev"]
    app = NET["dev"]["app"]
    return f"""
{chips("Azure DevOps · <code>agent-staff-assistant-cd</code> (project " + c(AGENT_PRJ) + ")", "you start and watch",
       "≈ $0 idle (scale to zero) + the registry + the Key Vault's private endpoint (≈ $0.24/day, always on)", "2.6",
       "15–20 minutes")}
<p><b>Why:</b> the workload team's side ({pg("07")}, {ad(52)}). The pipeline builds each container agent's image <b>once</b>
(here one: the staff assistant, <code>agents/staff-assistant/</code>) and pushes it to {c(SHARED["acr"])}, then builds the
landing zone from the platform's template (pinned at {c(RELEASE_TAG)}) with the agents map of <code>infra/agents.tf</code>:
once for the workload, the VNet {c(app["vnet"])} ({c(app["cidr"])}), its NSG, the probe identity {c(r["probe_identity"])},
the workspace {c(r["app_law"])} ({ad(31)}), the internal Container Apps environment {c(r["aca_env"])} and the
{tm("Key Vault")} {c(r["key_vault"])} for the agents' gateway keys (public access off, purge protection on, its private
endpoint {c(r["key_vault_pe"])} in the landing zone's <code>snet-pe</code>, {ad(53)}); per agent, its identity
{c(r["app_identity"])}. On top it deploys the agent's app {c(r["app"])} and its smoke-test job {c(r["test_job"])}, both on
the agent's image digest ({ad(12)}, {ad(44)}), with <code>GATEWAY_KEY_SECRET_URI</code>: where the agent's key will be, never
the key. The app scales to zero and its probes don't need the gateway ({ad(45)}).</p>
{call("<b>Smoke test (dev) fails on this first run: that is expected.</b> The workload isn't onboarded yet: its landing zone "
      "is neither peered to the hub nor linked to " + c(GW_ZONE) + ", so the gateway name doesn't resolve to the private "
      "endpoint; the agent's identity isn't in the allow-list; and its gateway key doesn't exist yet (the agent's onboarding "
      "creates it), so the checks that need the key fail. Because the smoke test failed, <code>env-dev</code> isn't "
      "moved and the prod stages don't run. 2.8 fixes it.", warn=True)}
{env_block(build=True)}
{todos(
    todo("t27-run", "Run it",
         f"<p>{path(AGENT_PRJ, 'Pipelines', 'agent-staff-assistant-cd', 'Run pipeline', 'branch main', 'Run')}. Stages: build "
         "and push the images (one per container agent) → is dev up? → landing zone + agents (dev): plan, apply → smoke test "
         f"(dev), one job per agent. This is the first run that reads {c('aiplz-platform')} across projects (the templates at "
         f"{c(RELEASE_TAG)}): if a banner says the pipeline <i>needs permission</i> to a resource, <b>Permit</b> it and note "
         "which one.</p>"),
    todo("t27-ids", "Collect the values onboarding needs",
         "<p>The apply job of <i>landing zone + agents (dev)</i> ends its log with Terraform's <b>Outputs</b>: "
         "<code>landing_zone_attachment</code> (the landing-zone file, with <code>network.vnet_id</code>) and "
         "<code>onboarding</code> (one entry per agent, with its <code>callers[0].object_id</code>). Or from your terminal:</p>"
         + cmd(f'''
az identity show --name {r["app_identity"]} --resource-group {app["rg"]} --query principalId -o tsv   # the agent's object ID
az network vnet show --name {app["vnet"]} --resource-group {app["rg"]} --query id -o tsv              # the landing zone's VNet ID
az containerapp show --name {r["app"]} --resource-group {app["rg"]} \\
  --query "properties.template.containers[0].image" -o tsv     # …/staff-assistant@sha256:… : the digest
''') + "<p>Use the <b>object (principal) ID</b>, not the client ID, and never the probe identity's: " + tl("T4")
         + " proves that an identity outside the file is refused. Write both values in <a href='#values'>Values</a>.</p>"),
)}
{check(f"{c(r['app'])} and {c(r['test_job'])} exist in {c(app['rg'])}, on an image digest",
       "You have the agent identity's object ID and the landing zone's VNet ID",
       "Smoke test (dev) failed only because the workload isn't onboarded")}
"""


def s28():
    r = RES["dev"]
    app = NET["dev"]["app"]
    lz_pe = app["subnets"][1][1]   # the landing zone's snet-pe: the Key Vault's private endpoint is there
    return f"""
{chips("Terminal, then Azure DevOps (pull request)", "you as the workload team; the Security test user approves",
       "none extra (peering: cents)", "2.7 (the landing zone and its Key Vault exist)", "20–30 minutes")}
<p><b>Why:</b> onboarding is how a workload and its agents get access ({pg("08")}, {ad(52)}). Two reviewed files: the
{tm("landing-zone attachment")} <code>onboarding/dev/landing-zones/sta.yaml</code> grants the network once for the whole
workload (peering both ways, links to the gateway's and the Key Vault's private DNS zones, and the vault's DNS record), and
the agent's file <code>onboarding/dev/staff-assistant.yaml</code> grants identity (its object ID in the allow-list), limits
(tokens per minute and per month) and the agent's own {tm("gateway key")}. The merge applies each as its own Terraform state,
the landing zone first ({ad(37)}). The landing zone must exist before the files merge, because its VNet and its
{tm("Key Vault")} {c(r["key_vault"])} do (2.7). Nothing is clicked in the portal; Security reviews every change to
<code>onboarding/</code>: its test user <code>lab-security</code> has had Azure DevOps access since 2.2.</p>
<p><b>The gateway key, without a manual step</b> ({ad(53)}): the agent's state creates its {tm("APIM product")} and
subscription {c(KEY_PRODUCT)}, reads the key without storing it and writes it as the secret {c(KEY_SECRET)} into the
landing zone's Key Vault, over the management plane (the vault itself stays private). Only the agent's identity may read
that secret (Key Vault Secrets User on it alone). The agent reads it at run time and sends it with its token on every call;
the gateway checks that key and token belong to the same caller (the {tm("key binding")}). The key is never in a file, a
plan, the state or a log, and nobody copies it.</p>
{env_block(build=True)}
{todos(
    todo("t28-file", "Write the two onboarding files on a branch",
         cmd(f'''
cd "${{LAB:?{V}}}/aiplz-gateway-config"
git switch main && git pull
git switch -c onboard/sta-dev
cp onboarding/examples/landing-zones/sta.yaml onboarding/dev/landing-zones/sta.yaml
cp onboarding/examples/staff-assistant.yaml onboarding/dev/staff-assistant.yaml
open -e onboarding/dev/landing-zones/sta.yaml onboarding/dev/staff-assistant.yaml
''') + "<p>Replace the all-zero placeholders: in the landing-zone file the subscription in <code>network.vnet_id</code> "
       f"becomes <code>{SUB['id']}</code> (or paste the whole VNet ID from 2.7); in the agent's file "
       "<code>callers[0].object_id</code> gets the object ID from 2.7 (lowercase). The agent's file has no "
       "<code>network</code> block: it names its landing zone. It needs nothing for the key: <code>key_generation</code> is "
       "optional (default 1) and matters only for a <a href='#rotate-key'>rotation</a>. Delete the <i>Example only</i> "
       "comment lines at the top of both. They then read:</p>"
         + cmd(lz_yaml("dev"), "onboarding/dev/landing-zones/sta.yaml")
         + cmd(onboarding_yaml("dev"), "onboarding/dev/staff-assistant.yaml")
         + cmd('''
git add onboarding/dev/landing-zones/sta.yaml onboarding/dev/staff-assistant.yaml
git commit -m "Onboard sta and staff-assistant (dev)"
git push -u origin onboard/sta-dev
''')),
    todo("t28-pr", "Open the pull request and let CI check it",
         f"<p>{path('Repos', 'Pull requests', 'New pull request', 'onboard/sta-dev into main', 'Create')}. "
         "The branch policies add <code>aiplz-gateway-config-ci</code> (the onboarding check, then plans: dev; prod is down, "
         "skipped) and two reviewers: <code>grp-aiplz-gateway-operators</code> (you) and <code>grp-aiplz-security</code> "
         "(the path is <code>onboarding/</code>). If CI refuses a file, its message names the rule "
         "(<a href='#trouble'>If something goes wrong</a>).</p>"),
    todo("t28-approve", "Approve as yourself and as Security, then complete",
         "<p>Approve as yourself (gateway operator). In a private window sign in as <code>lab-security</code>, open the pull "
         "request, read the plan, <b>Approve</b>. Back as yourself, <b>Complete</b> it.</p>"),
    todo("t28-cd", "Watch <code>aiplz-gateway-config-cd</code> apply dev",
         "<p>The merge starts it: the landing-zone state <code>dev/landing-zones/sta.tfstate</code> (peerings "
         "<code>peer-hub-to-agent-sta</code> and <code>peer-agent-sta-to-hub</code>, the DNS link "
         f"<code>link-agent-sta</code> on {c(GW_ZONE)} and on {c(KV_ZONE)}, the vault's A record) → the agent's state "
         "<code>dev/onboarding/staff-assistant.tfstate</code> (the fragment <code>app-staff-assistant</code>, the product and "
         f"subscription {c(KEY_PRODUCT)}, the secret {c(KEY_SECRET)} and the agent's right to read it) → <code>apis</code> "
         "(the API policy now includes the fragment; the product is linked to the <code>azure-openai</code> API, so the key "
         "opens <code>/openai</code> only) → removed agents, then removed landing zones (none). Prod is skipped. The plan "
         "never shows the key.</p>"
         + cmd(f'''
az network private-dns link vnet list --zone-name {GW_ZONE} --resource-group {r["rg_net"]} \\
  --query "[].{{link:name, vnet:virtualNetwork.id}}" -o table      # now also link-agent-sta
az network private-dns record-set a list --zone-name {KV_ZONE} --resource-group {r["rg_net"]} \\
  --query "[].{{name:name, ip:aRecords[0].ipv4Address}}" -o table   # kvagentstadev… → an address in {lz_pe}
az network vnet peering list --resource-group {app["rg"]} --vnet-name {app["vnet"]} \\
  --query "[].{{name:name, state:peeringState}}" -o table          # peer-agent-sta-to-hub  Connected
az rest --method get --query "{{generation:tags.\\"key-generation\\", version:properties.secretUriWithVersion, expires:properties.attributes.exp}}" \\
  --url "https://management.azure.com/subscriptions/$SUB_ID/resourceGroups/{app["rg"]}/providers/Microsoft.KeyVault/vaults/{nm(r["key_vault"])}/secrets/{KEY_SECRET}?api-version=2023-07-01"
''') + "<p>The last command reads the secret's metadata over the management plane, never its value: the generation "
       "(1), the current version and the expiry, in seconds since 1970 (<code>date -r</code> followed by that number "
       "prints it as a date, about 90 days ahead). The vault's data plane, where the value is, answers only inside the "
       "landing zone's VNet.</p>"),
    todo("t28-smoke", "Run the agent's CD again: now the smoke test passes",
         f"<p>{path('Pipelines', 'agent-staff-assistant-cd', 'Run pipeline', 'branch main', 'Run')}. It builds again, deploys "
         "dev by digest, and this time <i>Smoke test (dev)</i> passes: the agent's promote job points its <code>env-dev</code> at the "
         "tested digest, which every later <code>agent-staff-assistant-up</code> deploys. The prod stages skip (prod is down). Quicker, if dev "
         "stayed up since 2.7: in the 2.7 run, <i>Smoke test (dev)</i> → <b>Rerun failed jobs</b>.</p>"),
)}
{check("Security's approval is on the pull request and it is merged; the CD run applied dev",
       f"{c(app['vnet'])} is linked to {c(GW_ZONE)} and its peering is <code>Connected</code>; {c(KV_ZONE)} holds the "
       f"vault's A record, an address in {c(lz_pe)}",
       f"The secret {c(KEY_SECRET)} exists, with generation 1 and an expiry",
       "Smoke test (dev) passes (DNS, " + ", ".join(tl(t) for t in SMOKE_TESTS[:SMOKE_BEFORE_APP]) + ", the agent's own API, "
       + ", ".join(tl(t) for t in SMOKE_TESTS[SMOKE_BEFORE_APP:]) + ") and its promote job moved <code>env-dev</code>")}
"""


def s29():
    r = RES["dev"]
    rg = NET["dev"]["app"]["rg"]
    where = {t: "smoke job, in the landing zone VNet" for t in SMOKE_TESTS}
    where.update({"T2": "your terminal (outside)", "T7": "your terminal", "T9": "your terminal (asks Azure)",
                  "T10": "your terminal (asks Azure)", "T11": "smoke job, then your terminal (the log check)",
                  "T12": "your terminal, once the workload has a Foundry agent (chapter 5)",
                  "T13": "your terminal, once the usage pipeline is on (chapter 5)"})
    rows = [(tl(t), E(n), E(exp), E(where[t])) for t, n, _, exp, _ in TESTS]
    return f"""
{chips("Terminal + Azure DevOps", "you", "cents (tokens)", "2.8", "30 minutes")}
<p><b>Why:</b> a diagram that says “private” proves nothing; these tests do ({ad(23)}). The smoke job runs inside the
landing zone VNet, so it sees exactly what the agent sees. It reads the agent's {tm("gateway key")} once from the landing
zone's Key Vault, with the agent's identity, and never prints it. It checks DNS first, then {tl("T3")} (the key without a
token: 401), {tl("T14")} (the token without the key: 401 <code>subscription_key_missing</code>), {tl("T1")}, {tl("T11")}
(synthetic personal data, which must come back restored), the agent's own API, {tl("T4")} (the probe identity's token with
the agent's key: 403), {tl("T6")}, {tl("T8")} and, last, {tl("T5")} (it uses up the per-minute budget). {tl("T2")} calls the
gateway from outside, as anyone on the internet would, without a key: both entrances answer 401
<code>subscription_key_missing</code>, because APIM checks the key before any policy ({ad(53)}). {tl("T9")} and {tl("T10")}
ask Azure; {tl("T7")} reads the token metrics; T11's log check reads the gateway's traces of T11's call. How each test works
and what to keep as evidence: {pg("13")}.</p>
{table(["Test", "What", "Expected", "Runs from"], rows)}
{env_block(build=True)}
{todos(
    todo("t29-job", "Start the smoke job yourself and read its result",
         cmd(f'''
az containerapp job start --name {r["test_job"]} --resource-group {rg}
az containerapp job execution list --name {r["test_job"]} --resource-group {rg} \\
  --query "[].{{name:name, status:properties.status, started:properties.startTime}}" -o table
''') + "<p>Wait until the newest execution says <code>Succeeded</code> (up to 15 minutes). Its report is one JSON document "
       f"in the console log: portal → {c(r['test_job'])} → <b>Execution history</b> → <b>Console logs</b>, or the "
       f"workspace {c(r['app_law'])}. Start it exactly like this: an override on the start command (such as "
       "<code>--env-vars</code>) replaces the container's whole environment for that run, gateway settings included, so "
       "the job always runs its whole catalogue.</p>"),
    todo("t29-outside", "Run T2, T9, T7, T10 and T11's log check from your terminal",
         "<p>First copy T11's <code>operation_id</code> from the smoke report (T11's detail line prints the whole "
         "<code>t11_pii_logs.py</code> command with it); the last line but one reads it from the clipboard.</p>"
         + cmd(f'''
cd "${{LAB:?{V}}}/aiplz-platform/scripts"
python3 t2_public_refused.py --suffix "$SFX" --environment dev --require-up     # T2: no key, so 401 subscription_key_missing on both entrances
python3 t9_gateway_public_access.py --suffix "$SFX" --environment dev --require-up    # T9: publicNetworkAccess Enabled (the Foundry entrance is on)
python3 t7_showback.py --environment dev                                       # T7: token totals (waits up to 10 min)
python3 t10_policy_denies.py --environment dev --suffix "$SFX"                 # T10: refused by Azure Policy
OPERATION_ID="$(pbpaste | tr -d '[:space:]')"                                  # T11's operation_id, copied from the smoke report
python3 t11_pii_logs.py --environment dev --operation-id "$OPERATION_ID"       # T11: placeholders only in the traces (waits up to 10 min)
''') + "<p>Each prints a JSON report with <code>\"result\": \"PASS\"</code>. T10 tries to create "
       "<code>aif-policy-test-&lt;suffix&gt;</code> with public network access; if it were ever created, the script deletes "
       "and purges it at once. T11's log check needs Reader on <code>rg-aiplz-mon-dev-eus2</code> (you have it as owner) and "
       "never prints a trace's text.</p>"),
    todo("t29-t2key", "Optional: T2 with the agent's key, to see the private API refuse the internet",
         "<p>Without a key, T2 stops at APIM's key check. With the agent's key, the call gets further: "
         "<code>/openai</code> answers 403 <code>private_access_only</code> (the source check, before any token) and "
         "<code>/foundry/openai</code> 401 <code>subscription_key_invalid</code> (the agent's key opens <code>/openai</code> "
         "only). Your <code>az login</code> reads the key from APIM straight into a variable of that one command; it is "
         "never printed.</p>"
         + cmd(f'''
cd "${{LAB:?{V}}}/aiplz-platform/scripts"
AIPLZ_T2_KEY="$(az rest --method post --query primaryKey -o tsv \\
  --url "https://management.azure.com/subscriptions/$SUB_ID/resourceGroups/{r["rg_gw"]}/providers/Microsoft.ApiManagement/service/{nm(r["apim"])}/subscriptions/{KEY_PRODUCT}/listSecrets?api-version=2024-05-01")" \\
  python3 t2_public_refused.py --suffix "$SFX" --environment dev --require-up --key-env AIPLZ_T2_KEY
''')),
    todo("t29-pass", "All of T1–T11 and T14 pass in dev; keep the reports as evidence (chapter 3, <a href='#prove'>Prove it</a>)"),
)}
{check("The smoke job's newest execution is <code>Succeeded</code>; its report shows T3, T14 and T4 refused as expected",
       "The five scripts each report <code>PASS</code>")}
"""


def s210():
    r = RES["prod"]
    pe_s, pe_cidr, _ = NET["prod"]["hub"]["subnets"][1]
    return f"""
{chips("Azure DevOps · <code>lab-up</code> (environment: prod) in " + c(ADO["project"]) + ", then <code>agent-staff-assistant-up</code> in "
       + c(AGENT_PRJ), "you start and approve", "<b>" + E(r["cost_day"]) + "</b>", "2.9", LABUP_TIME.replace(" min", " minutes"))}
<p><b>Why:</b> each environment exists only while you use it ({ad(4)}, {ad(25)}). This time <code>lab-up</code> runs in
full, from the latest <code>main</code> of the platform project's two repositories: <i>lab-state = up (prod)</i> → the
platform stacks (the gateway's two passes, as in 2.5) → gateway-config → <i>T2 + T9 from outside (prod)</i>. That last
stage starts <code>agent-staff-assistant-up</code> in {c(AGENT_PRJ)} by itself ({ad(47)}): it checks that prod is up, takes
each agent's digest behind its <code>env-prod</code> (which falls back to <code>env-dev</code>: the digest dev tested), applies
the landing zone and the agents by those digests and runs <i>Smoke test (prod)</i>. Prod's gateway is built exactly like dev's:
{E(r["apim_sku"])}, private endpoint {c(r["pe"][0])} in {c(pe_s)} ({c(pe_cidr)}). Only the values differ: addresses, model
capacity, approvals and the Entra app ({c(r["entra_app"])}).</p>
{call("<b>Smoke test (prod) fails on this run: expected, as in 2.7.</b> Prod's landing zone and agent aren't onboarded yet (2.11). "
      "<i>T2 + T9 from outside (prod)</i> in <code>lab-up</code> runs before the agent and must pass.", warn=True)}
{env_block(build=True)}
{todos(
    todo("t210-run", "Run <code>lab-up</code>: environment prod, Platform only off",
         f"<p>{path(ADO['project'], 'Pipelines', 'lab-up', 'Run pipeline')} → <b>Environment</b>: <code>prod</code> → leave "
         "<b>Platform only</b> unticked → <b>Run</b>.</p>"),
    todo("t210-approve", "Approve each prod stage when asked, in both projects",
         "<p>One approval per prod stage whose plan has changes: "
         + "; ".join(f"{c(e)} ({c(PROJECT_OF[e])}): {E(a)}" for e, a in ADO_ENVS if e.endswith("-prod"))
         + ". Read the plan summary in the run before you approve: it lists what is created, changed, replaced or deleted.</p>"),
    todo("t210-agent", "Watch " + c("agent-staff-assistant-up") + " start in " + c(AGENT_PRJ),
         "<p>When <i>T2 + T9 from outside (prod)</i> is green, " + path(AGENT_PRJ, "Pipelines", "agent-staff-assistant-up")
         + " shows a new run triggered by <code>lab-up</code> (resource <code>labUpProd</code>): its prod stages run, dev's "
         "are skipped. It queues behind lab-up on the single parallel job. If it does not start: "
         "<a href='#trouble'>If something goes wrong</a>; it can also run by hand with <b>Environment</b>: <code>prod</code>.</p>"),
    todo("t210-check", "Check the gateway's public access (" + tl("T9") + " for prod) and its private address",
         cmd(f'''
python3 "$LAB/aiplz-platform/scripts/t9_gateway_public_access.py" --suffix "$SFX" --environment prod --require-up
az network private-dns record-set a list --zone-name {GW_ZONE} --resource-group {r["rg_net"]} \\
  --query "[].{{name:name, ip:aRecords[0].ipv4Address}}" -o table   # an address in {pe_cidr}
''')),
)}
{call("<b>Not yet confirmed on a deployment</b> (only Azure DevOps can tell, and this is the first time it happens): this "
      "<code>lab-up</code> starts exactly one <code>agent-staff-assistant-up</code> run in " + c(AGENT_PRJ) + " (resource "
      "<code>labUpProd</code>), and <code>Resources.TriggeringAlias</code> makes it run prod's chain only. Check the run "
      "history shows exactly one run, with prod's stages only (<a href='#unconfirmed'>the list</a>).")}
{call("Prod costs " + E(r["apim_cost"]) + ", like dev. <code>agent-staff-assistant-down</code> (01:30 UTC) and "
      "<code>lab-down</code> (02:00 UTC) run every night for both environments; 2.11 ends with them.", warn=True)}
{check("The stage <i>T2 + T9 from outside (prod)</i> is green; T9 reports <code>PASS</code>",
       c("agent-staff-assistant-up") + " started by itself and deployed prod; its smoke test failed only because prod "
       "isn't onboarded yet")}
"""


def s211():
    r = RES["prod"]
    app = NET["prod"]["app"]
    rows = [(tl(t), E(n), E(exp)) for t, n, _, exp, _ in TESTS]
    return f"""
{chips("Terminal + Azure DevOps (pull request)", "you; the Security test user approves", "≈ $1/hour while up", "2.10", "45 minutes")}
<p><b>Why:</b> the same onboarding as 2.8, for prod: the landing zone's and the agent's prod files, a second review, a
prod approval, and the full catalogue in prod. The prod agent gets its own {tm("gateway key")}, written to the prod landing
zone's Key Vault {c(r["key_vault"])}; it opens prod's gateway only ({ad(53)}).</p>
{env_block(build=True)}
{todos(
    todo("t211-ids", "Collect the prod object ID and VNet ID",
         "<p>From the outputs of the apply job in the <code>agent-staff-assistant-up</code> run of 2.10 (in " + c(AGENT_PRJ)
         + "), or:</p>"
         + cmd(f'''
az identity show --name {r["app_identity"]} --resource-group {app["rg"]} --query principalId -o tsv
az network vnet show --name {app["vnet"]} --resource-group {app["rg"]} --query id -o tsv
''')),
    todo("t211-file", "Write the two prod files on a branch",
         cmd(f'''
cd "${{LAB:?{V}}}/aiplz-gateway-config"
git switch main && git pull
git switch -c onboard/sta-prod
cp onboarding/dev/landing-zones/sta.yaml onboarding/prod/landing-zones/sta.yaml
cp onboarding/dev/staff-assistant.yaml onboarding/prod/staff-assistant.yaml
open -e onboarding/prod/landing-zones/sta.yaml onboarding/prod/staff-assistant.yaml
''') + "<p>In both, change <code>env</code> to <code>prod</code>; in the landing-zone file the VNet ID becomes the prod "
       "VNet's; in the agent's file the caller becomes the prod identity and its object ID. They then read:</p>"
         + cmd(lz_yaml("prod"), "onboarding/prod/landing-zones/sta.yaml")
         + cmd(onboarding_yaml("prod"), "onboarding/prod/staff-assistant.yaml")
         + cmd('''
git add onboarding/prod/landing-zones/sta.yaml onboarding/prod/staff-assistant.yaml
git commit -m "Onboard sta and staff-assistant (prod)"
git push -u origin onboard/sta-prod
''')),
    todo("t211-pr", "Pull request, approvals, merge, prod approval",
         "<p>As in 2.8 (in " + c(ADO["project"]) + "): CI checks the files and plans dev (nothing to change) and prod (up this "
         "time); you and <code>lab-security</code> approve; you complete it. <code>aiplz-gateway-config-cd</code> then plans dev "
         "(no changes, so no apply; skipped if dev is down) and waits for <code>aiplz-gateway-config-prod</code>: "
         "<b>approve</b> it.</p>"),
    todo("t211-tests", "Run T1–T11 and T14 in prod",
         cmd(f'''
az containerapp job start --name {r["test_job"]} --resource-group {app["rg"]}
cd "$LAB/aiplz-platform/scripts"
python3 t2_public_refused.py --suffix "$SFX" --environment prod --require-up
python3 t9_gateway_public_access.py --suffix "$SFX" --environment prod --require-up
python3 t7_showback.py --environment prod
python3 t10_policy_denies.py --environment prod --suffix "$SFX"
OPERATION_ID="$(pbpaste | tr -d '[:space:]')"     # T11's operation_id from the prod smoke report, copied first
python3 t11_pii_logs.py --environment prod --operation-id "$OPERATION_ID"
''') + f"<p>The job's result: <code>az containerapp job execution list</code> as in 2.9, with {c(r['test_job'])}. How each "
       f"test works: {pg('13')}.</p>"),
    todo("t211-down", "Take prod down when you finish (or leave it to the nightly runs)",
         "<p>First the agents: " + path(AGENT_PRJ, "Pipelines", "agent-staff-assistant-down", "Run pipeline") + " → "
         "<b>Environment</b>: <code>prod</code> → <b>Run</b>. Then the gateway: " + path(ADO["project"], "Pipelines", "lab-down",
         "Run pipeline") + " → <b>Environment</b>: <code>prod</code> (or <code>both</code>, the default, if dev is still up) → "
         "leave <b>Tear down even if lab-state says down</b> unticked → <b>Run</b>. No approval is asked (" + ad(28) + "). The "
         "nightly runs do both at 01:30 and 02:00 UTC anyway.</p>"),
)}
{table(["Test", "What", "Expected"], rows)}
{check("T1–T11 and T14 pass in prod", "Prod is down again (<code>lab_state.py get --environment prod</code> prints <code>down</code>), "
       "or will be at 02:00 UTC")}
"""


def s_prove():
    return f"""
{chips(pg("13"), "you", "cents (tokens)", "chapter 2", "an hour per environment")}
<p>Run the whole catalogue in both environments and keep the evidence: the smoke job's JSON report (each check with its
evidence, never a token), the HTTP status of each refused call, the {tl("T7")} rows, the {tl("T9")} report, the
{tl("T10")} denial, the {tl("T11")} log check. That evidence is what you would show a security reviewer in the hospital. How each test works, what it
exercises on the architecture and what it expects: {pg("13")}.</p>
{todos(todo("t3-evidence", "Save the evidence for T1–T11 and T14, dev and prod",
            "<p>Steps 2.9 and 2.11 run the tests; this keeps their reports together, one folder per environment and date. "
            "No report holds a token or a gateway key.</p>"))}
{check("Twelve results per environment, each <code>PASS</code> or with the expected refusal")}
"""


def s_operate():
    r = RES["dev"]
    app = NET["dev"]["app"]
    secret_url = (f"https://management.azure.com/subscriptions/$SUB_ID/resourceGroups/{app['rg']}/providers/"
                  f"Microsoft.KeyVault/vaults/{nm(r['key_vault'])}/secrets/{KEY_SECRET}?api-version=2023-07-01")
    return f"""
{chips(pg("14"), "you", "≈ $1/hour per environment while it is up", "chapter 2")}
<p>The routine, the same for both environments: <code>lab-up</code> with <b>environment: dev</b> or <b>prod</b> when you
study (Platform only off; it starts <code>agent-staff-assistant-up</code> in {c(AGENT_PRJ)} by itself),
<code>agent-staff-assistant-down</code> and then <code>lab-down</code> with the same environment when you finish. The nightly
runs at 01:30 and 02:00 UTC take both down if you forget ({ad(25)}, {ad(28)}, {ad(47)}). A merge made while an environment is
down skips it with a warning; the next <code>lab-up</code> applies the latest <code>main</code> ({ad(29)}). A gateway
that <code>lab-down</code> deleted stays soft-deleted for 48 hours; the next <code>lab-up</code> recovers it instead of failing
on its name (<code>recover_soft_deleted</code>, {ad(35)}; not yet confirmed on a deployment). Once, rebuild dev from nothing to
prove the code is the whole story ({pg("14")}). Watch the budget alerts ({E(SHARED["budget"].split(" · ")[0])}, {ad(21)}) and the
token showback ({pg("10")}). Each agent's gateway key changes on its own; to change one now, see
<a href="#rotate-key">Rotate a gateway key</a> below.</p>
{todos(todo("t4-cycle", "Run one full up / down cycle in each environment",
            "<p>lab-up, then the agent's -up follows; use it; agent -down, then lab-down (or leave it to the nightly runs).</p>"),
       todo("t4-rebuild", "Rebuild dev from nothing once", f"<p>The teardown order and the rebuild are on {pg('14')}. The "
            "landing zone's Key Vault can't be purged (purge protection): within its 7 days of soft delete the rebuild "
            f"recovers it, and the agents get new keys from their onboarding ({ad(53)}).</p>"))}
{check("<code>lab_state.py get</code> prints <code>up</code> while you work and <code>down</code> after the nightly runs",
       "A rebuild from nothing reaches the same T1–T11 and T14 results")}
<h3 id="rotate-key">Rotate a gateway key</h3>
{chips("Terminal, then Azure DevOps (pull request)", "you as the gateway operator; the Security test user approves", "none",
       "the agent onboarded (2.8; prod 2.11); its environment up", "20 minutes")}
<p><b>Why:</b> an agent's {tm("gateway key")} is its door code; its token is its staff badge. The gateway opens only when
both are valid and belong to the same agent ({ad(53)}). A door code should change now and then, and at once if it may have
leaked. Keys change on their own: 60 days after the last change, the next apply of the agent's onboarding state
regenerates it. In the lab that happens more often, because <code>lab-down</code> removes every onboarding state and the
next <code>lab-up</code> creates them again, with new keys. To change one key now, raise <code>key_generation</code> in the
agent's onboarding file: APIM regenerates the key, and the same apply writes the new one to the landing zone's
{tm("Key Vault")} as a new version of {c(KEY_SECRET)} (for a Foundry agent: into its project's connection). There is no
manual key step: you never see, copy or paste the key.</p>
<p>The running agent notices by itself. Its next call is refused once with 401 <code>subscription_key_invalid</code>; it
reads the secret again and retries, with no restart and no new revision. If the vault still holds the refused key, it waits
10 seconds before it reads again.</p>
{env_block(build=True)}
{todos(
    todo("t4-key-file", "Raise <code>key_generation</code> in the agent's onboarding file, on a branch",
         cmd(f'''
cd "${{LAB:?{V}}}/aiplz-gateway-config"
git switch main && git pull
git switch -c rotate-key/staff-assistant-dev
grep -n "^key_generation" onboarding/dev/staff-assistant.yaml     # the value it sets; no line: the default, 1
open -e onboarding/dev/staff-assistant.yaml
''') + "<p>Raise the number by one: <code>key_generation: 1</code> becomes <code>key_generation: 2</code>. If no line sets "
       "it (a file copied from the example has it only as a comment), the value is the default, 1: add the line "
       "<code>key_generation: 2</code> below <code>models</code>. Change nothing else.</p>"
         + cmd('''
git diff
git commit -am "Rotate the gateway key of staff-assistant (dev)"
git push -u origin rotate-key/staff-assistant-dev
''')),
    todo("t4-key-pr", "Open the pull request; approve as yourself and as Security; complete it",
         f"<p>{path('Repos', 'Pull requests', 'New pull request', 'rotate-key/staff-assistant-dev into main', 'Create')}. "
         "CI checks the file and plans dev: the agent's state replaces <code>terraform_data.key_roll</code>, the "
         "regeneration and the secret's write. The plan never shows the key. Approve as yourself and, in a private window, "
         "as <code>lab-security</code> (the path is <code>onboarding/</code>), then <b>Complete</b> it, as in 2.8.</p>"),
    todo("t4-key-cd", "Watch <code>aiplz-gateway-config-cd</code> apply the agent's state, then read the secret's metadata",
         "<p>The merge starts it. In dev it applies at once: APIM regenerates the key, then the state writes the new one "
         "into the Key Vault. For prod, the same change in <code>onboarding/prod/staff-assistant.yaml</code> waits for the "
         "<code>aiplz-gateway-config-prod</code> approval. An environment that is down is skipped with a warning, and its "
         "next <code>lab-up</code> applies the change (" + ad(29) + ").</p>"
         + cmd(f'''
az rest --method get --query "{{generation:tags.\\"key-generation\\", version:properties.secretUriWithVersion, expires:properties.attributes.exp}}" \\
  --url "{secret_url}"
''') + "<p>The generation now reads 2, and the version at the end of <code>version</code> is new (compare it with "
       "2.8). This reads the metadata over the management plane, never the value. The expiry is the 60-day clock's last "
       "turn plus 90 days, so a <code>key_generation</code> bump may leave it as it was.</p>"),
    todo("t4-key-agent", "Run the smoke job again: its key checks and the agent's own check",
         "<p>Start it as in 2.9, with no overrides (an override such as <code>--env-vars</code> would replace the "
         "container's whole environment). The job reads the new key when it starts, so " + tl("T1") + " proves the new key works and " + tl("T14")
         + " that a token without a key is still refused. Its app check (<code>APP</code>) asks the agent questions: a "
         "replica that still holds the old key is refused once, reads the secret again and retries; one that started after "
         f"the rotation reads the new key at once. In {c(r['appi'])} the agent's refused call shows as one 401 from the "
         "gateway, one call to the Key Vault, then a 200. That sequence is not yet confirmed on a deployment: confirm on "
         "your first build.</p>"
         + cmd(f'''
az containerapp job start --name {r["test_job"]} --resource-group {app["rg"]}
az containerapp job execution list --name {r["test_job"]} --resource-group {app["rg"]} \\
  --query "[].{{name:name, status:properties.status, started:properties.startTime}}" -o table
''')),
)}
{check("The secret's metadata shows generation 2 and a new version",
       "The newest smoke job execution is <code>Succeeded</code>: the whole catalogue passes, T1, T14 and the app check included; an agent replica that held "
       "the old key made one 401 <code>subscription_key_invalid</code> call and a successful retry",
       "Nobody saw the key: it is in no file, terminal, plan or log")}
"""


def s_extend():
    team = cmd('''
agent_workloads = {
  sta = { repository_name = "agent-staff-assistant", developers_group_object_id = "<grp-agent-sta-devs>" }
  wrt = { repository_name = "agent-ward-rota", developers_group_object_id = "<grp-agent-wrt-devs>", branch_policies = false }
}''', "aiplz-platform/bootstrap/bootstrap.auto.tfvars (part)")
    # not in data.py yet: an illustrative second container agent of the workload (ADR-052's example), not in the code.
    agent_tf = cmd('''
    leave-planner = {
      kind                = "container"
      code                = "leave"
      data_classification = "confidential"
      models              = ["gpt-5-mini"]
    }''', "agent-staff-assistant/infra/agents.tf (part: a second entry of the agents map)")
    agent_list = cmd('''
  - name: agents
    type: object
    default:
      - "staff-assistant:asst"
      - "leave-planner:leave"''', "agent-staff-assistant/pipelines/stages/build.yml and deploy.yml (part: the same list in both)")
    rows = [
        ("Load balancing across deployments", "an APIM backend pool across two model deployments (priority, weight, circuit "
                                               "breaker) so a 429 from one moves traffic to the other"),
        ("MCP through APIM", "expose a tool server through the gateway with the same token checks and limits"),
        ("Foundry standard setup", f"switch the landing zone to foundry_setup = \"standard\" and find the Foundry agents' "
                                   f"conversations in the landing zone's own Cosmos DB instead of Microsoft-managed storage ({ad(50)})"),
        ("VNet injection (not used here)", "compare a Premium v2 gateway injected into a subnet with the lab's private "
                                           "endpoint + VNet integration, in a short session (check the price first); "
                                           f"the practice {ad(5)} gives up"),
    ]
    return f"""
<h3 id="add-agent">Add an agent to the workload: a folder, a map entry, an onboarding file</h3>
{chips("pull requests in agent-staff-assistant and aiplz-gateway-config", "the workload team; the gateway operator and "
       "Security review", "cents a day (scale to zero)", "the build of chapter 2", "an hour")}
<p>An agent with the same owner and the same data scope joins the workload's landing zone ({ad(52)}): no bootstrap run, no
new project, VNet, peering or Key Vault. It gets its own image, Container App, smoke job and identity, its own onboarding
file and its own {tm("gateway key")} in the landing zone's Key Vault, so the gateway still allows, limits and records it
apart ({ad(53)}). The example is the leave planner of the decision: code
<code>leave</code>, names <code>ca-agent-sta-leave-&lt;env&gt;</code>, <code>caj-agent-sta-leave-test-&lt;env&gt;</code> and
<code>id-agent-sta-leave-&lt;env&gt;-eus2</code> (workload and agent codes together at most 11 characters).</p>
{todos(
    todo("t5-agent-folder", "Add its folder",
         "<p>In <code>agent-staff-assistant</code>, a new folder <code>agents/leave-planner/</code> with its Dockerfile, "
         "package, <code>smoke</code> package and unit tests; <code>agents/staff-assistant/</code> is the pattern, including "
         "<code>staff_assistant/gateway.py</code>, which reads the gateway key from Key Vault at run time and adds it to "
         "every call. The workload's container contract (its README): the image serves <code>/healthz</code> on 8080 and "
         "carries its own smoke package. Its app and smoke job get their own <code>GATEWAY_KEY_SECRET_URI</code> from the "
         "template; the key itself never goes into the environment.</p>"),
    todo("t5-agent-map", "Add its entry to the agents map and its name to the two agent lists",
         agent_tf + agent_list
         + "<p><code>tests/test_workload.py</code> fails CI until the folder, the map and both lists agree. Terraform "
           "refuses a <code>highly_confidential</code> agent here: the workload's <code>data_boundary</code> is "
           "<code>non-phi</code>, and a PHI agent belongs to another workload.</p>"),
    todo("t5-agent-merge", "Pull request in agent-sta, then merge",
         "<p>After the merge <code>agent-staff-assistant-cd</code> builds both images, creates the new identity, app and "
         "smoke job in dev, and runs both smoke tests: the new one fails until it is onboarded (expected, as in 2.7), so its "
         "<code>env-dev</code> does not move, while the staff assistant's still does.</p>"),
    todo("t5-agent-onboard", "Onboard it: one file, no new landing-zone file",
         "<p>In <code>aiplz-gateway-config</code>, <code>onboarding/dev/leave-planner.yaml</code> with <code>landing_zone: "
         "sta</code>, the same <code>owner_group</code>, its identity's name and object ID (the CD's output "
         "<code>onboarding</code> holds the whole file), its models and limits; reviewed by Security as in 2.8 ("
         + pg("08") + "). Its plan adds a fragment, the product and subscription <code>aiplz-leave-planner</code> and the "
         "secret <code>aiplz-gateway-key-leave-planner</code> with its identity's right to read it, and changes the API "
         "policy's include; nothing on the network.</p>"),
)}
{check("The onboarding plan adds the fragment app-leave-planner, the product aiplz-leave-planner and its key's secret, and "
       "creates no peering or DNS link",
       "Both agents' smoke tests pass; " + tl("T7") + " shows them as two callers")}
<h3 id="add-workload">Add an agent workload: one <code>agent_workloads</code> entry + its repository</h3>
{chips("your laptop (the bootstrap, with a fresh one-day PAT) + a new repository", "the platform engineer; the new workload's team",
       "cents a day until its runtime is up", "the build of chapter 2", "an hour")}
<p>Another owner or another data scope is another workload: HR and Finance are two, and PHI and non-PHI agents never share
one ({ad(52)}). Workloads are vended, not built by hand ({ad(47)}, {tm("workload vending")}). One more entry in
<code>agent_workloads</code> in the bootstrap's git-ignored settings file, and the workload's repository content, are all it
takes; no platform template changes:</p>
{team}
<p>The bootstrap plan only <b>adds</b>: the project <code>agent-wrt</code>, its repository, 4 identities and connections,
2 environments, the approval and branch control, variable groups, the 4 pipelines
<code>agent-ward-rota-ci/-cd/-up/-down</code> and their authorisations, the workload's resource groups, its registry
<code>cragentwrt&lt;sfx&gt;</code>, the state container <code>tfstate-agent-wrt</code>, the team's read roles and its
pull-request rights in <code>aiplz-gateway-config</code>, and the gateway-key rights for the new workload: <i>aiplz Gateway
Key Writer</i> and the limited RBAC Administrator for gateway-config's apply identity on its resource groups, <i>aiplz
Deleted Key Vault Reader</i> for its apply identities ({ad(53)}). Nothing of the platform project changes.</p>
{todos(
    todo("t5-entry", "Add the entry and apply the bootstrap",
         "<p>With a fresh one-day PAT (2.1) in the terminal: <code>terraform init -backend-config=bootstrap.backend.hcl</code>, "
         "plan (only additions), apply, revoke the PAT.</p>"),
    todo("t5-repo", "Push the workload's repository",
         "<p>Its <code>agents/</code>, <code>infra/agents.tf</code> and <code>pipelines/</code> follow "
         "<code>agent-staff-assistant</code>: <code>-up</code> triggers on lab-up's <code>lab_prove_&lt;env&gt;</code>, "
         "<code>-down</code> runs at 01:30 UTC. Its landing zone is the platform template at " + c(RELEASE_TAG) + " in the "
         "next free range (" + c(NET["dev"]["next_app"]) + " in dev, " + c(NET["prod"]["next_app"]) + " in prod). Then drop "
         "<code>branch_policies = false</code> and apply again.</p>"),
    todo("t5-onboard", "Onboard it by pull request",
         f"<p>Its landing-zone file <code>onboarding/&lt;env&gt;/landing-zones/wrt.yaml</code> and one file per agent, "
         f"reviewed by Security, exactly as in 2.8 ({pg('08')}).</p>"),
)}
{check("The new project, its 4 pipelines and its resource groups exist; the platform project is unchanged",
       "After onboarding, the new workload's smoke tests pass; the staff assistant's still do")}
<h3 id="deid">Switch on de-identification (optional)</h3>
{chips("pull requests in aiplz-platform and aiplz-gateway-config; then the pipelines", "the platform engineer; the gateway "
       "operator; the workload team", "per MB of text checked (50 MB a month free) plus a private endpoint", "1.3 (the extra provider); "
       "the build of chapter 2", "an hour")}
<p>The gateway's second PII detector, the Health Data Services {tm("De-identification service", "de-identification service")},
finds the 18 HIPAA identifiers and more; Language stays the default ({ad(48)}, {pg("11", "11 · the two detectors", "pii-detectors")}).
It is built only when switched on, per environment, and stays private: public access off, a private endpoint in the
hub, its zone linked to the hub only, the gateway's identity with DeID Realtime Data User. Dev first:</p>
{todos(
    todo("t5-deid-platform", "Platform: switch it on in dev",
         cmd(f'''
cd "${{LAB:?{V}}}/aiplz-platform"
git switch main && git pull
git switch -c deid-dev
sed -i '' 's/^deid_enabled = false/deid_enabled = true/' environments/dev/network.tfvars environments/dev/ai-services.tfvars environments/dev/gateway.tfvars
git commit -am "Switch on de-identification (dev)"
git push -u origin deid-dev
''') + "<p>Open the pull request; after the merge <code>aiplz-platform-cd</code> plans and applies dev: the network stack "
       "adds the ASG and nsg-pe rule 120, ai-services the service, its private endpoint and zone, the gateway stack the role "
       "(the gateway must be up for that stage).</p>"),
    todo("t5-deid-gwcfg", "Gateway config: let agents choose it in dev",
         "<p>In <code>aiplz-gateway-config</code> set <code>deid_enabled = true</code> in <code>environments/dev/apis.tfvars</code> "
         "and <code>environments/dev/onboarding.tfvars</code> (CI checks they agree); merge. The PII step now holds the "
         "de-identification call.</p>"),
    todo("t5-deid-app", "An agent chooses it",
         "<p>Add <code>detector: deid</code> to the agent's <code>data_protection</code> block by pull request, reviewed by "
         "Security (" + pg("08") + "); a <code>highly_confidential</code> agent (in a <code>phi</code> workload) should, the "
         "others may.</p>"),
    todo("t5-deid-prove", "Prove it",
         "<p>Run the agent's smoke job: " + test_link("T11") + " passes, and the prompt trace's metadata says "
         "<code>detector</code> <code>deid</code>. Prod follows the same way with its own tfvars and approval.</p>"),
)}
{check("The service exists with public network access Disabled and a connected private endpoint",
       "T11 passes for an agent with detector deid; its traces hold placeholders only")}
<h3 id="foundry">Add a Foundry agent: prompt agents through the gateway (dev)</h3>
{chips("pull requests in agent-staff-assistant and aiplz-gateway-config; your terminal", "the workload team; the gateway "
       "operator; Security; you for T12", "cents (tokens); the basic setup has no running cost", "the build of chapter 2 "
       "(the gateway's Foundry entrance is on in dev and prod)", "an hour")}
<p>A workload can run {tm("prompt agent", "Foundry prompt agents")} next to its container agents: an entry of kind
<code>foundry</code> in <code>infra/agents.tf</code> ({ad(52)}). The landing zone template then adds the workload's one
{tm("Foundry resource")} and the agent's own {tm("Foundry project")} (new Microsoft Foundry: no hub, no ML workspace). The
project's onboarding in aiplz-gateway-config then creates its {tm("project connection")} to the gateway's
{tm("Foundry entrance")}: the project's managed identity for the gateway's audience, plus the project's own
{tm("gateway key")} as the connection's <code>api-key</code> header ({ad(53)}). The agents' model calls then pass the same
registry, key binding, limits, masking and masked traces as a container agent's ({ad(50)},
{pg("07", "07 · Foundry agents", "foundry")}). A Foundry agent has no image, so the pipelines' agent lists stay as they are.</p>
{env_block(build=True)}
{todos(
    todo("t5-foundry-infra", "Workload team: add the Foundry agent in dev",
         cmd(f'''
cd "${{LAB:?{V}}}/agent-staff-assistant"
git switch main && git pull
git switch -c foundry-dev
sed -i '' '/^    # staff-assistant-foundry = {{/,/^    # }}/s/^    # /    /' infra/agents.tf
sed -i '' "s|^foundry_allowed_ip_ranges = \\[\\]|foundry_allowed_ip_ranges = [\\"$(curl -s https://api.ipify.org)/32\\"]|" infra/environments/dev.tfvars
git diff
git commit -am "Foundry agent staff-assistant-foundry (dev)"
git push -u origin foundry-dev
''') + "<p>The first <code>sed</code> removes the comment marks from the example entry <code>staff-assistant-foundry</code> in "
       "<code>infra/agents.tf</code> (kind <code>foundry</code>, code <code>fdry</code>, <code>environments = [\"dev\"]</code>); "
       "<code>git diff</code> shows it before you commit. The second puts your current public address into the Foundry "
       "resource's network rules (the portal and T12 come from it; everything else is refused). After the merge "
       "<code>agent-staff-assistant-cd</code> applies dev: the Foundry resource <code>aif-agent-sta-dev-eus2-&lt;sfx&gt;</code> "
       "and the project <code>proj-agent-sta-fdry-dev</code>, no model deployment. The project has no gateway connection "
       "yet: its onboarding creates it (next instruction).</p>"),
    todo("t5-foundry-onboard", "Gateway operator: onboard the project's identity",
         cmd(f'''
az resource show --ids "/subscriptions/$SUB_ID/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.CognitiveServices/accounts/aif-agent-sta-dev-eus2-$SFX/projects/proj-agent-sta-fdry-dev" \\
  --query identity.principalId -o tsv
cd "${{LAB:?{V}}}/aiplz-gateway-config"
cp onboarding/examples/staff-assistant-foundry.yaml onboarding/dev/staff-assistant-foundry.yaml
''') + "<p>Put the printed object ID into <code>callers[0].object_id</code> (or take the whole file from the CD's output "
       "<code>onboarding</code>). <code>kind: foundry-project</code> has no <code>network</code> block. It needs "
       "<code>landing_zone: sta</code> (the owner and PHI-boundary rules, and the Foundry resource that holds the project) "
       "and exactly one caller, the project <code>proj-agent-sta-fdry-dev</code>; nothing is peered. Run "
       "<code>make onboarding-check</code> and open the pull request; Security reviews it as any agent (" + pg("08") + "). "
       "After the merge, the project's onboarding state creates its product and key and the project's connection "
       "<code>aiplz-gateway</code>, with the key as its <code>api-key</code> header, written without entering the state. "
       "That the header reaches the gateway is not yet confirmed on a deployment: confirm on your first build (T12 shows "
       "it).</p>"),
    todo("t5-foundry-role", "You: may create agents in the project",
         cmd(f'''
az role assignment create --role "Azure AI User" --assignee "$(az ad signed-in-user show --query id -o tsv)" \\
  --scope "/subscriptions/$SUB_ID/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.CognitiveServices/accounts/aif-agent-sta-dev-eus2-$SFX/projects/proj-agent-sta-fdry-dev"
''') + "<p>Foundry User (its former name Azure AI User is what the CLI knows) lets you create and run agents; "
       "Owner alone does not include those data actions. The workload's pipeline cannot grant it: its delegation allows no "
       "Cognitive Services role.</p>"),
    todo("t5-foundry-t12", "Prove it: T12",
         cmd(f'''
cd "${{LAB:?{V}}}/aiplz-platform"
python3 scripts/t12_foundry_agent.py --environment dev --suffix "$SFX"
''') + "<p>The script creates a prompt agent in <code>proj-agent-sta-fdry-dev</code> with model "
       "<code>aiplz-gateway/gpt-5-mini</code>, asks it to repeat T11's synthetic values, deletes it, and reads the gateway's "
       "traces of that call (" + test_link("T12") + "). Prod follows the same way: add <code>\"prod\"</code> to the entry's "
       "<code>environments</code>, with its own tfvars and approval.</p>"),
)}
{check("T12 prints PASS: the answer holds the real values and the traces, with entrance foundry, hold placeholders only",
       "T2 still passes: without a key, both entrances answer 401 subscription_key_missing to the internet")}
<h3 id="usage">Switch on the usage pipeline (optional)</h3>
{chips("pull requests in aiplz-platform and aiplz-gateway-config; then the pipelines; your terminal for T13", "the platform "
       "engineer; the gateway operator; you for T13", "about $30 a month per environment while on (Event Hubs and its private "
       "endpoint), plus ingestion", "1.3 (Microsoft.EventHub); the build of chapter 2", "an hour")}
<p>The per-call {tm("Usage ledger", "usage ledger")}: the gateway writes one {tm("Usage event", "usage event")} per call to a
private {tm("Event Hub")}, and a small function writes it to <code>AiplzUsage_CL</code> in the central workspace for a year
({ad(51)}, {pg("10", "10 · the ledger", "usage")}). The token metrics stay as they are. It is built only when switched on,
per environment, in five tfvars that must agree; CI checks them. Dev first:</p>
{todos(
    todo("t5-usage-platform", "Platform: switch it on in dev",
         cmd(f'''
cd "${{LAB:?{V}}}/aiplz-platform"
git switch main && git pull
git switch -c usage-dev
sed -i '' 's/^usage_pipeline_enabled = false/usage_pipeline_enabled = true/' environments/dev/network.tfvars environments/dev/gateway.tfvars
sed -i '' 's/^usage_pipeline_enabled     = false/usage_pipeline_enabled     = true/' environments/dev/monitoring.tfvars
make python
git commit -am "Switch on the usage pipeline (dev)"
git push -u origin usage-dev
''') + "<p><code>make python</code> runs the check that the three tfvars agree. Open the pull request; after the merge "
       "<code>aiplz-platform-cd</code> applies dev: the network stack adds <code>snet-func</code>, its NSG, the Event Hubs "
       "ASG, nsg-pe rules 130 and 140 and the <code>privatelink.servicebus.windows.net</code> zone; the monitoring stack "
       "the Event Hubs namespace and its private endpoint, the function, the data collection rule, "
       "<code>AiplzUsage_CL</code> and the workbook's second tab; the stage <code>platform_dev_usage_ledger</code> deploys "
       "the function's code; the gateway stack (the gateway must be up) the logger <code>usage-eventhub-logger</code> and "
       "its Azure Event Hubs Data Sender role.</p>"),
    todo("t5-usage-gwcfg", "Gateway config: send the events in dev",
         "<p>In <code>aiplz-gateway-config</code> set <code>usage_pipeline_enabled = true</code> in "
         "<code>environments/dev/apis.tfvars</code> and <code>environments/dev/onboarding.tfvars</code> (CI checks they agree); "
         "merge. The CD re-renders every app fragment and the API policy: one usage event per authenticated call, on both "
         "entrances.</p>"),
    todo("t5-usage-check", "Check the function and its package",
         cmd(f'''
az functionapp show --resource-group rg-aiplz-mon-dev-eus2 --name "func-aiplz-usage-dev-eus2-$SFX" \\
  --query "{{state: state, package: tags.\\"usage-ledger-package\\"}}" -o json
''') + "<p><code>state</code> is <code>Running</code> and <code>package</code> holds a SHA-256: the CD deployed this "
       "version of <code>functions/usage-ledger</code>.</p>"),
    todo("t5-usage-smoke", "Run the smoke test and copy T1's operation ID",
         "<p>Run <code>agent-staff-assistant-up</code> for dev (or let <code>lab-up</code> start it). In its JSON report, "
         "T1's evidence holds <code>chat.operation_id</code> and <code>chat.total_tokens</code>, and the report its "
         "<code>marker</code>.</p>"),
    todo("t5-usage-t13", "Prove it: T13",
         cmd(f'''
cd "${{LAB:?{V}}}/aiplz-platform"
OPERATION_ID="$(pbpaste | tr -d '[:space:]')"
python3 scripts/t13_usage_events.py --environment dev --operation-id "$OPERATION_ID"
''') + "<p>Copy T1's <code>chat.operation_id</code> first; add <code>--total-tokens</code> and <code>--marker</code> "
       "from the report for the full check (" + test_link("T13") + "). Ingestion takes minutes: the script waits up to 15.</p>"),
    todo("t5-usage-workbook", "Open the ledger in the workbook",
         "<p>Azure portal → <code>appi-aiplz-dev-eus2</code> → Workbooks → <b>AI gateway showback (dev)</b> → tab "
         "<b>Per-request usage</b>: tokens per app and model per day, per month for charging, refusals by code, top callers. "
         "Prod follows the same way with its own tfvars and approval. To switch it off, reverse the order: gateway config "
         "first, then the platform.</p>"),
)}
{check("T13 prints PASS: one row for T1's chat call, staff-assistant and gpt-5-mini, with its tokens and no text or key in "
       "any column",
       "The token metrics and T7 are unchanged; nothing of the pipeline exists in prod until its own tfvars say so")}
<h3>Ideas to try</h3>
<p>Optional, after the lab works. Each is a small change on top of what exists, and each would get its own ADR.</p>
{table(["Idea", "What you would learn"], rows)}
"""


def s_values():
    gw_tfvars = "aiplz-platform/environments/&lt;env&gt;/gateway.tfvars"
    rows = [
        ("1.2", "Tenant ID and subscription ID", "the variables block (already filled in)", "✓"),
        ("1.7", "Trial credit end date and balance", "your calendar: 2.5 starts at least 14 days before", ""),
        ("1.9", "Object IDs of the five <code>grp-…</code> groups: " + ", ".join(f"{c(g)} {c(i)}" for _, g, i, _ in data.GROUP_IDS),
         "<code>aiplz-platform/bootstrap/bootstrap.auto.tfvars</code> → <code>persona_group_object_ids</code>; "
         "the workload team's group → <code>agent_workloads.sta.developers_group_object_id</code> (the first command of 2.2 writes "
         "them)", ""),
        ("before 2.4", "APIM publisher e-mail (Azure requires one; no notifications are configured)",
         f"<code>{gw_tfvars}</code> → <code>apim_publisher_email</code>: <code>john.doe@contoso.com</code>, your admin mailbox "
         "(<code>lab.py copy</code> wrote it in, 1.2)", "✓"),
        ("2.2", "The suffix: bootstrap output <code>name_suffix</code>",
         "<code>SFX</code> in <code>~/.aiplz-lab.env</code> (" + c(data.SFX) + "), worked out by <code>lab.py values</code>; "
         "every globally unique name (" + ad(32) + ")", "✓"),
        ("2.3", "<code>bootstrap.backend.hcl</code>", "stays in <code>aiplz-platform/bootstrap/</code> (git-ignored): later "
         "bootstrap runs start with <code>terraform init -backend-config=bootstrap.backend.hcl</code>", ""),
        ("2.5", f"Address of the dev gateway's private endpoint <code>{RES['dev']['pe'][0]}</code> (≈ {pe_net('dev')}, in hub snet-pe)",
         "nothing to copy (Terraform writes the DNS record); useful when troubleshooting; it may change at each "
         "<code>lab-up</code>, because <code>lab-down</code> removes the gateway and its private endpoint", ""),
        ("2.7", "Object ID of <code>" + RES["dev"]["app_identity"] + "</code> (output <code>onboarding</code>, "
         "<code>callers[0].object_id</code>)", "<code>onboarding/dev/staff-assistant.yaml</code> → <code>callers[0].object_id</code>", ""),
        ("2.7", "Resource ID of <code>" + NET["dev"]["app"]["vnet"] + "</code> (output <code>vnet_id</code>, also in "
         "<code>landing_zone_attachment</code>)", "<code>onboarding/dev/landing-zones/sta.yaml</code> → <code>network.vnet_id</code>", ""),
        ("2.8", f"The staff assistant's gateway key (secret <code>{KEY_SECRET}</code>)",
         "nothing, ever: onboarding writes it to the landing zone's Key Vault and the agent reads it there; never copy it "
         "into a file, a variable group or a chat (" + ad(53) + ")", ""),
        ("2.10", f"Address of the prod gateway's private endpoint <code>{RES['prod']['pe'][0]}</code> (≈ {pe_net('prod')})",
         "nothing to copy, as in dev", ""),
        ("2.10", "Object ID of <code>" + RES["prod"]["app_identity"] + "</code> and ID of <code>" + NET["prod"]["app"]["vnet"] + "</code>",
         "<code>onboarding/prod/staff-assistant.yaml</code> and <code>onboarding/prod/landing-zones/sta.yaml</code> (2.11)", ""),
    ]
    return (table(["Known after", "Value", "Put it in", "Preset"], rows)
            + "<p>✓ in <b>Preset</b>: the value is already in the code or the variables block for this tenant and subscription; "
              "check it, don't copy it.</p>"
            + "<p>The audience of every gateway call needs no copying: it is fixed as <code>api://app-aigw-&lt;env&gt;</code> "
              f"({pg('06')}). The identities, the VNets and the landing zones' Key Vaults survive <code>lab-down</code>, so the "
              "onboarding files stay valid.</p>")


def s_trouble():
    rows = [
        ("<code>az login</code> fails with <i>Tenant 'v2.0' not found</i>, or a command prints <i>set the variables first</i>",
         "A new terminal without your values: <code>source ~/.aiplz-lab.env</code> (1.2). <i>No such file</i>: run "
         "<code>python3 ai-gateway-lab/lab.py values</code> in the folder you cloned."),
        ("<i>MissingSubscriptionRegistration</i> for a namespace", "Register it as in 1.3, then run again."),
        ("A prod stage stops at its checkpoint with <i>Branch protection check failed</i>",
         "Open the failed check: its log lists every repository the run uses, each with its branch and protection status. "
         "A tag, or a branch without a policy, fails. The templates must come from aiplz-platform's <code>release/v1</code>, "
         "and that branch must exist and carry the policies (2.4, " + ad(54) + ")."),
        ("Terraform: <i>a bool is required; to convert from string, use lowercase \"false\"</i> for a <code>TF_VAR_</code>",
         "A <code>true</code>/<code>false</code> written in a unit's <code>env</code> reaches Terraform capitalised (the shared "
         "template passes it as an object). Leave it to the variable's default, as <code>agent-staff-assistant-down</code> does "
         "for <code>runtime_enabled</code>; the workload's tests refuse such a literal."),
        ("A model deployment fails with <i>InsufficientQuota</i>", "Dev and prod share the region's quota (1.4): check what is "
         "used with the 1.4 command; something else may hold capacity."),
        ("Bootstrap: <i>401 Unauthorized</i> from Azure DevOps", "The PAT lacks a scope; the error names the API that refused. "
         "Edit the token, add that scope (the value stays the same), plan again. If a plan ever wants to <i>replace</i> the "
         "project, stop: don't apply it."),
        ("<code>terraform init -migrate-state</code> fails with <i>403 AuthorizationPermissionMismatch</i>",
         "Your data role on the state account hasn't propagated yet: wait 5–10 minutes and run the init again."),
        ("<code>git push</code> asks for a password", "Git Credential Manager isn't installed (1.1). Never type the PAT there."),
        ("No pipeline run starts after the pushes of 2.4", "Expected: the bootstrap created the pipeline definitions before "
         "their YAML existed, so the first pushes start nothing. Run <code>aiplz-platform-cd</code> by hand once (2.4); the "
         "gateway-config and agent CD pipelines run by hand in 2.6 and 2.7. Later merges start their CD by themselves."),
        ("The push loop prints <i>STOP: a local-only file is staged</i>", "Push nothing more; note which file. It belongs "
         "in <code>.gitignore</code> or must be deleted first."),
        ("<i>This pipeline needs permission to access a resource</i>", "Bootstrap authorised every resource, also "
         "<code>aiplz-platform</code> for the agent's pipelines across projects, so this should not happen: <b>Permit</b> it and "
         "note which resource, so the bootstrap's authorisations can be corrected."),
        ("You can't approve a prod stage, or the approval doesn't list you", "Approvals go to Entra groups: check which group "
         "the environment names (" + path("Pipelines", "Environments", "the -prod environment", "Approvals and checks")
         + ") and that you are a member (1.9)."),
        ("A pull request can't complete: a required reviewer is missing", "The owning group (or Security, on network and "
         "onboarding paths) must approve, and someone in it must have Azure DevOps access: add the test user to the group (1.9) "
         "and give it Basic access to the project (2.2). In a private window, sign in as that user and approve."),
        ("A stage is skipped with a warning that its environment is down", "Expected while an environment is down: CD skips it "
         "before any approval (" + ad(29) + "). Run <code>lab-up</code> with that environment; it applies the latest "
         "<code>main</code>."),
        ("An apply stage fails with <i>Saved plan is stale</i>", "Another run applied first, so the plan no longer matches the "
         "state (" + ad(33) + "). Rerun the plan and apply stages of that stack."),
        (tl("T9") + " fails: <code>publicNetworkAccess</code> does not match <code>foundry_agents_enabled</code>", "With the "
         "switch off, <code>Enabled</code> means the gateway's apply stopped after pass 1: the next <code>lab-up</code> or "
         "<code>aiplz-platform-cd</code> run closes it, or rerun the failed gateway stage (" + ad(35) + "). With the switch on "
         "(the lab), <code>Disabled</code> means the gateway stack ran with another value: check <code>foundry_agents_enabled</code> "
         "in <code>environments/&lt;env&gt;/gateway.tfvars</code> and rerun the gateway stage (" + ad(50) + ")."),
        ("<code>lab-up</code> fails on the gateway's name after a <code>lab-down</code>", "The deleted gateway is soft-deleted for "
         "48 hours; the gateway stack recovers it (<code>recover_soft_deleted = true</code>), which is not yet confirmed on a "
         "deployment. If recovery fails, purge it, then run <code>lab-up</code> again: <code>az apim deletedservice purge "
         "--service-name apim-aiplz-&lt;env&gt;-eus2-$SFX --location eastus2</code>."),
        ("A full rebuild fails because a Foundry name is taken", tm("Soft delete / purge", "Soft-deleted") + " account (only after "
         "a full teardown: <code>lab-down</code> keeps Foundry): <code>az cognitiveservices account purge --name "
         "aif-aiplz-&lt;env&gt;-eus2-$SFX --resource-group rg-aiplz-ai-&lt;env&gt;-eus2 --location eastus2</code>; or move "
         "off the name with the suffix override (" + ad(32) + ")."),
        ("CI refuses an onboarding file", "The message names the rule: an all-zero placeholder left in; the file name isn't the "
         "<code>app</code> (or <code>landing_zone</code>) value; the folder isn't the <code>env</code>; a model that isn't "
         "deployed in that environment; the same object ID in two files; a monthly quota below the per-minute limit; an agent "
         "file with a <code>network</code> block, or naming a landing zone that has no file yet; an <code>owner_group</code> "
         "that differs from its landing zone's; a data classification on the other side of the landing zone's PHI boundary ("
         + ad(52) + "); a <code>foundry-project</code> file without <code>landing_zone</code>, or with other than one caller "
         "named <code>proj-agent-&lt;landing_zone&gt;-&lt;code&gt;-&lt;env&gt;</code> (" + ad(53) + ")."),
        ("The smoke test's DNS check fails (the gateway name resolves to a public address)", "The landing zone VNet isn't "
         "linked to <code>" + GW_ZONE + "</code>: its landing-zone file wasn't applied (2.8). Run the link and peering checks of 2.8."),
        (tl("T1") + " returns 401 or 403", "401 <code>subscription_key_missing</code>: the call carried no gateway key. 401 <code>subscription_key_invalid</code>: an old key (a rotation just "
         "happened: the agent reads again and retries) or a key of the other entrance. 401 <code>unauthorized</code>: the "
         "token's audience isn't <code>api://app-aigw-&lt;env&gt;</code>. 403 <code>caller_not_onboarded</code>: the object "
         "ID in the file isn't the identity's (the client ID by mistake?). 403 <code>subscription_mismatch</code>: the key "
         "belongs to another agent. 403 <code>model_not_allowed</code>: the model isn't in the file."),
        ("The agent's calls fail with <code>gateway_key_unavailable_404</code> (the app's own code, not the gateway's), "
         "or the smoke job can't read the key", "Key Vault has no secret for the agent yet: its onboarding file hasn't "
         "merged, or its state wasn't applied (2.8). Expected before 2.8."),
        ("The agent's calls fail with <code>gateway_key_unreachable</code>", "The agent can't reach its landing zone's Key Vault. The "
         "landing-zone file (2.8) links the VNet to <code>" + KV_ZONE + "</code> and writes the vault's A record: run the "
         "record check of 2.8."),
        ("After a rotation the agent keeps getting 401 <code>subscription_key_invalid</code>", "The vault still holds the "
         "old key, so the apply didn't write the new one: check the <code>aiplz-gateway-config-cd</code> run of the "
         "rotation. The agent waits 10 seconds between reads, so it recovers by itself once the secret is written."),
        ("The app doesn't start; its log names <code>GATEWAY_KEY</code> or an OpenAI key variable", "A key was put in the "
         "app's environment. Remove it: the app reads its key from Key Vault only, so a copy elsewhere would escape every "
         "rotation."),
        ("Smoke test (prod) fails in 2.10", "Expected until prod is onboarded (2.11)."),
        ("<code>agent-staff-assistant-up</code> did not start after <code>lab-up</code>",
         "<i>Platform only</i> was ticked (no agent is started), or <i>T2 + T9 from outside</i> failed or was skipped. Otherwise "
         "check that <i>" + E(ADO["build_identity"]) + "</i> is a Reader of " + c(ADO["project"]) + " (2.2) and look for a "
         "<i>needs permission</i> banner on the agent's run. Meanwhile run it by hand in " + c(AGENT_PRJ) + " with "
         "<b>Environment</b> dev or prod."),
        ("A direct push to <code>main</code> is refused", "Expected after 2.4: work on a branch and open a pull request."),
        ("<code>lab-down</code> failed half-way", "<code>lab-state</code> stays <code>up</code>, so the next nightly run retries. "
         "Or run <code>lab-down</code> by hand for that environment; tick <b>Tear down even if lab-state says down</b> only if "
         "the tag already says down but resources remain."),
        ("A Python script fails at start-up", "Check <code>python3 --version</code>: the scripts are written for Python 3.12."),
        ("Runs wait in the queue", "One parallel job: another run (perhaps the nightly <code>lab-down</code>) holds it. Wait or cancel."),
        ("Services stopped; the subscription shows as disabled", "The credit is used up or the 30 days ended (1.7). Upgrading is your decision."),
        ("1.8: a check prints a name", "An earlier run of the lab left it. Remove it as <a href='14-operate-and-teardown.html#teardown'>14 · Full teardown</a> shows; a deleted API Management or Foundry account keeps its name for 48 hours until it is purged."),
        ("<code>az</code> asks to install an extension", "Yes: some commands (Container Apps, Application Insights) come as extensions."),
    ]
    return table(["Symptom", "What to do"], rows) + nxt("13", "what each test proves and how to read its result.")


SETUP = [
    ("start", "", "How to use this page", s_start),
    ("before", "1", "Before you start", s_before),
    ("s1-1", "1.1", "Tools on your Mac", s11),
    ("s1-2", "1.2", "Variables and sign-in", s12),
    ("s1-3", "1.3", "Resource providers", s13),
    ("s1-4", "1.4", "Model and account quota", s14),
    ("s1-5", "1.5", "APIM tiers in East US 2", s15),
    ("s1-6", "1.6", "Azure DevOps hosted grant", s16),
    ("s1-7", "1.7", "Trial credit end date", s17),
    ("s1-8", "1.8", "Check the subscription is clean", s18),
    ("s1-9", "1.9", "Persona test users and groups", s19),
    ("build", "2", "Build", s_build),
    ("s2-1", "2.1", "A short-lived PAT", s21),
    ("s2-2", "2.2", "Bootstrap from your laptop", s22),
    ("s2-3", "2.3", "Move the state into Azure", s23),
    ("s2-4", "2.4", "Push, tag, policies, revoke", s24),
    ("s2-5", "2.5", "Dev platform: lab-up, Platform only", s25),
    ("s2-6", "2.6", "Gateway config dev", s26),
    ("s2-7", "2.7", "Agent dev", s27),
    ("s2-8", "2.8", "Onboard the workload (dev)", s28),
    ("s2-9", "2.9", "Dev tests T1–T11, T14", s29),
    ("s2-10", "2.10", "Prod up: lab-up", s210),
    ("s2-11", "2.11", "Prod onboarding, tests, down", s211),
    ("prove", "3", "Prove it", s_prove),
    ("operate", "4", "Operate", s_operate),
    ("extend", "5", "Extend", s_extend),
    ("unconfirmed", "", "What only a deployment can confirm", s_unconfirmed),
    ("values", "", "Values you fill in along the way", s_values),
    ("trouble", "", "If something goes wrong", s_trouble),
]


def p12():
    d = hero_build_map()
    notes = f"""<p>The build in the order its pieces depend on each other: chapter 1 on your Mac and in the portals, four steps
from your laptop with a one-day token, then dev piece by piece and prod in one <code>lab-up</code> run. Hover a step for its
details; each walkthrough step opens its section of the run book below.</p>
<ul><li>Grey dashed arrows: the order. A step needs the ones before it.</li>
<li>Cost starts at 2.5 (≈ $1/hour per environment while up); everything before costs nothing or cents.</li>
<li>Two failures are expected and explained: the first smoke tests of 2.7 and 2.10 (the workload is not onboarded yet).</li></ul>
{talk("The order is the dependency graph of the estate: identity and state first, then the platform, then what workload teams own.",
      "Only the bootstrap runs with a person's rights; every later change is a pipeline run with a saved plan and, for prod, an approval.")}
<p><b>Next:</b> {pg("13")} — what each test proves.</p>"""
    return page(
        "12-setup-guide.html", "Setup guide",
        "The build order as a map, then the run book: before you start, build (bootstrap, dev piece by piece, prod in one run), "
        "prove it, operate, extend — with the commands, what success looks like and what to do when a step fails.",
        d, MAP_STEPS, boxes=(), flows=("mgmt",), notes=notes,
        sections=[(a_, t, fn()) for a_, _, t, fn in SETUP], labels=[lbl for _, lbl, _, _ in SETUP], toc_title="Steps",
        learn=["The whole build in order: where you work, who acts, what each step costs and how long it takes.",
               "What to check before the first step: tools, providers, quota, the APIM tier, the hosted grant, the persona groups.",
               "Each build step with the real commands, file names, pipeline parameters and outputs from the code.",
               "How to tell a step worked (its Check lines), and what to do when it doesn't.",
               "How an agent's gateway key reaches it with no manual step, and how to rotate one."],
        sources="Sources: aiplz-platform/bootstrap/README.md (PAT scopes, run book, “Adding an agent workload”), "
                "pipelines/README.md, pipelines/lab-up.yml and lab-down.yml; docs/adr/ADR-047 and ADR-053, "
                "scripts/t2_public_refused.py; aiplz-gateway-config/README.md, onboarding/schema.json and onboarding/examples/, "
                "modules/app-onboarding/gateway-key.tf; agent-staff-assistant/README.md, "
                "pipelines/agent-staff-assistant-up.yml and -down.yml, infra/agents.tf and outputs.tf; docs/adr/ADR-052; "
                "data.py (EXPECTED, VERSIONS, RES, NET, SHARED, PIPELINES, TESTS).")


# ================================================================================================ page 15 — decisions
# Architecture areas of the decision map: each ADR in exactly one. (anchor, title, icon, ADR numbers, box x, y, w, h, columns)
AREAS = [
    ("scope", "Scope, organisation & docs", "mg", [1, 2, 3, 4, 24, 47], 20, 56, 820, 140, 2),
    ("guardrails", "Guardrails & proof", "policy", [13, 23, 36], 880, 56, 820, 140, 2),
    ("agent", "Agent landing zone & app", "containerapps", [7, 12, 31, 42, 43, 44, 45, 46, 50], 20, 236, 380, 330, 1),
    ("network", "Landing zones, network & DNS", "vnet", [14, 15, 19, 52], 440, 236, 340, 330, 1),
    ("gateway", "Gateway", "apim", [5, 6, 27, 35, 37, 38, 39, 40, 41], 820, 236, 460, 330, 1),
    ("models", "Models, safety & privacy", "foundry", [9, 18, 48], 1320, 236, 380, 330, 1),
    ("identity", "Identity & access", "entra", [8, 53, 22, 26, 30], 20, 606, 380, 262, 1),
    ("delivery", "Delivery", "pipeline", [10, 11, 16, 20, 32, 33, 34, 54], 440, 606, 480, 262, 2),
    ("operate", "Operate on demand", "clock", [25, 28, 29], 960, 606, 340, 262, 1),
    ("observe", "Observability & cost", "appinsights", [17, 21, 49, 51], 1340, 606, 360, 262, 1),
]
AREA_TEXT = {
    "scope": "What the lab is (ADR-001): the AI hub plus one agent landing zone, with the enterprise platform assumed. Three "
             "repositories by persona (ADR-002) in one trial subscription (ADR-003), two environments built the same way "
             "(ADR-004), one Azure DevOps project per agent workload (ADR-047), and the design written down first as this "
             "generated guide (ADR-024).",
    "agent": "The staff assistant is our own container on internal Container Apps, on the private path (ADR-007); Foundry "
             "prompt agents, new Microsoft Foundry, get a project each in the landing zone's one Foundry resource and use the "
             "gateway's public Foundry entrance with their identity and gateway key (ADR-050). Build once and promote the "
             "digest (ADR-012); the landing zone's own Log Analytics workspace and Key Vault (ADR-031); a token provider for "
             "the gateway's audience and one client that adds the gateway key (ADR-042); a guard "
             "before the model (ADR-043); one image per agent for its app and its smoke job (ADR-044); scale to zero "
             "(ADR-045); retrieval in code (ADR-046).",
    "network": "One landing zone per agent workload, holding several agents and never crossing owners or the PHI boundary "
               "(ADR-052); private DNS per environment, privatelink.azure-api.net linked to the hub and every landing zone VNet "
               "(ADR-014); hub and spoke per environment, with a landing zone's peering created once by its landing-zone file "
               "(ADR-015); the address plan 10.60.0.0/16, one /22 per landing zone (ADR-019).",
    "gateway": "APIM Standard v2 in both environments (ADR-005), private by an inbound private endpoint and outbound VNet "
               "integration (ADR-006), closed by a second apply or kept open for the Foundry entrance while /openai refuses "
               "the internet (ADR-035, ADR-050). Token audience and limit answers (ADR-027); "
               "onboarding with one state per agent and one per landing zone, which also creates each agent's product and "
               "gateway key (ADR-037), and the caller registry in the API policy, which binds each caller to its own key "
               "(ADR-038); only chat "
               "completions and embeddings (ADR-039); one error shape, no raw bodies in logs (ADR-040); generated, golden-file "
               "tested policy XML (ADR-041).",
    "models": "gpt-5-mini on Global Standard and text-embedding-3-small on Data Zone Standard, because that is the trial's quota "
              "(ADR-009); content safety through the same Foundry account, with the gateway's managed identity (ADR-018); "
              "personal data masked at the gateway before content safety and the model, restored for the app and logged only "
              "masked (ADR-048).",
    "identity": "Each agent's managed identity token and an allow-list of object IDs (ADR-008), plus its own gateway key, bound "
                "to that token: two credentials of one caller, like a staff badge and a door code (ADR-053); a plan and an "
                "apply identity per repository and environment, federated, no secrets (ADR-022); delegation only through "
                "conditioned RBAC Administrator (ADR-026); the exact rights of the 12 identities (ADR-030).",
    "delivery": "Microsoft-hosted agents (ADR-010); state in one Entra-only storage account (ADR-011); trunk-based promotion "
                "(ADR-016); the naming convention (ADR-020) and a suffix derived from the subscription ID (ADR-032); a saved "
                "plan is what gets applied (ADR-033); six platform stacks, each with its own state (ADR-034).",
    "operate": "Both environments on demand, and what goes down in which order (ADR-025); teardown never waits for an "
               "approval (ADR-028); the lab-state tag tells every pipeline whether an environment is up (ADR-029).",
    "observe": "Token metrics per app, model and environment with llm-emit-token-metric, the showback (ADR-017); a $150 budget "
               "with alerts and the nightly teardown as the cost guardrails (ADR-021); every agent traced by default, with the "
               "gateway's masked copy as the only message text in the central workspace (ADR-049); an optional per-call usage "
               "ledger through Event Hub for chargeback, off in the lab (ADR-051).",
    "guardrails": "Every lab compromise is written down with its production alternative (ADR-013); privacy is proven by "
                  "tests, not by diagrams (ADR-023); Azure Policy denies public AI Services and keys, allows one region, and "
                  "keeps models behind the gateway: no model deployment or other AI account outside the platform, no Azure "
                  "Machine Learning workspace (ADR-036).",
}


def _short(title, width):
    """Cut an ADR title to what fits a row of the decision map: the row's label starts 30 px in, "ADR-000 · " takes 10
    characters, and an 11 px label runs at about 6 px per character."""
    room = int((width - 36) / 6.0) - 10
    if len(title) <= room:
        return title
    words = title[:room - 2].rsplit(" ", 1)[0].split()
    while words and ((words[-1].startswith("(") and not words[-1].endswith(")"))
                     or words[-1] in {"+", "–", "and", "the", "a", "per", "of", "for", "in", "on", "with", "to"}):
        words.pop()
    return " ".join(words).rstrip(":,;") + " …"


def hero_decision_map():
    by_n = {a[0]: a for a in ADRS}
    d = D(1720, 890)
    d.text(20, 28, f"Decision map · {len(ADRS)} ADRs, each in the part of the architecture it shapes · hover one for its "
                   "decision, click to pin it", "t-cap")
    for aid, title, icon, ns, x, y, w, h, cols in AREAS:
        d.container(f"ar-{aid}", x, y, w, h, "plain", title, icon=icon, val=f"{len(ns)} decisions · " +
                    ", ".join(f"{n:03d}" for n in ns[:6]) + (" …" if len(ns) > 6 else ""),
                    props=[(f"ADR-{n:03d}", by_n[n][1]) for n in ns])
        cw = (w - 24 - (cols - 1) * 10) / cols
        per = -(-len(ns) // cols)
        for k, n in enumerate(ns):
            col, row = divmod(k, per)
            _, t, status, line = by_n[n]
            d.row(f"a{n:03d}", x + 12 + col * (cw + 10), y + 50 + row * 30, "doc", f"ADR-{n:03d} · {_short(t, cw)}", w=cw,
                  kind="Decision", props=[("Decision", f"ADR-{n:03d} · {t}"), ("Status", status), ("In one line", line),
                                          ("Area", title), ("Card", f"below, under {title}")])
    # the request path through the areas, left to right, and what the other areas feed into it
    d.flow("p-agent-net", [(400, 300), (440, 300)], "data", speed=40,
           props=[("Path", "the landing zone's VNet is peered to the hub once; the gateway name resolves to its private endpoint")])
    d.flow("p-net-gw", [(780, 300), (820, 300)], "data", speed=40,
           props=[("Path", "into APIM through its private endpoint in the hub's snet-pe")])
    d.flow("p-gw-model", [(1280, 300), (1320, 300)], "data", speed=40,
           props=[("Path", "out through VNet integration to the Foundry private endpoint, with APIM's own identity")])
    d.flow("p-id-agent", [(210, 606), (210, 566)], "id", speed=30,
           props=[("What", "each agent's managed identity token for api://app-aigw-<env> and its own gateway key from its "
                           "landing zone's Key Vault (ADR-008, ADR-042, ADR-053)")])
    d.flow("p-id-gw", [(300, 606), (300, 586), (860, 586), (860, 566)], "id", speed=40,
           props=[("What", "the gateway checks the key, the token's audience, the caller's object ID and that key and token "
                           "belong to the same caller (ADR-008, ADR-027, ADR-053)")])
    d.flow("p-deliver", [(880, 606), (880, 566)], "mgmt", speed=30,
           props=[("What", "pipelines apply every stack from a saved plan (ADR-033), dev first, prod after approval (ADR-016)")])
    d.flow("p-metrics", [(1250, 566), (1250, 590), (1540, 590), (1540, 606)], "log", speed=40,
           props=[("What", "llm-emit-token-metric: tokens per app, model and environment to App Insights (ADR-017)")])
    d.flow("p-onoff", [(1190, 606), (1190, 566)], "mgmt", speed=30,
           props=[("What", "lab-up / lab-down: only the gateway and the agents' runtimes go up and down (ADR-025)")])
    return d


def _area_steps():
    steps = []
    order = ["scope", "agent", "network", "gateway", "models", "identity", "delivery", "operate", "observe", "guardrails"]
    flows = {"agent": ["p-agent-net", "p-id-agent"], "network": ["p-agent-net", "p-net-gw"], "gateway": ["p-net-gw", "p-gw-model"],
             "models": ["p-gw-model"], "identity": ["p-id-agent", "p-id-gw"], "delivery": ["p-deliver"],
             "operate": ["p-onoff"], "observe": ["p-metrics"]}
    area = {a[0]: a for a in AREAS}
    for aid in order:
        _, title, _, ns, *_ = area[aid]
        steps.append({"title": title, "text": AREA_TEXT[aid], "focus": [f"ar-{aid}"] + [f"a{n:03d}" for n in ns],
                      "flows": flows.get(aid, []), "link": f"#{aid}", "linkText": f"Open the {len(ns)} cards below ↓"})
    return steps


def _adr_text():
    """Context, decision detail, consequences, production alternative and related links for every ADR."""
    d, p = RES["dev"], RES["prod"]
    return {
        1: dict(
            c="The hospital role is AI platform engineer: owning the AI gateway, model access and the landing zones workload teams build "
              "agents in. The earlier Zava estate modelled the whole enterprise (management groups, a firewalled hub, "
              "subscription vending, five repositories); its hub alone was about $19 a day before any AI. A smaller lab rehearses the role's own work faster and fits the trial credit.",
            d="The enterprise platform landing zone (management groups, connectivity hub, firewall, subscription vending) is assumed "
              "to exist and is not built. Everything here belongs to the AI platform team or one workload team.",
            g="Small enough to build, prove and tear down in days; every hour goes into the role's own skills; cost stays inside the credit.",
            b="No firewall, management group hierarchy or vending to practise; those are stood in for (" + ad(3) + ", " + ad(13) + ") and "
              "the link to an enterprise hub is described, not built.",
            p="The AI platform landing zone is a set of application landing zones under the enterprise's ALZ management groups, peered "
              "to the connectivity hub with egress through its firewall; agent landing zones are vended subscriptions.",
            r=[pg("01"), pg("03"), ad(3), ad(13), tm("AI platform landing zone"), tm("Agent landing zone")]),
        2: dict(
            c="Three groups change different things at different speeds: platform engineers change the hub rarely and every app "
              "feels it; gateway operators change APIs, policies and onboarding weekly and one app feels it; the workload team "
              "changes its agents daily. In a hospital they are different teams with different reviewers (Security on network and onboarding).",
            d="Each repository has its own state container, pipelines and plan/apply identities; an agent asks for gateway access by "
              "pull request into <code>aiplz-gateway-config/onboarding</code>, never by changing the gateway itself.",
            g="Repository permissions and branch policies map one-to-one to personas; each change has a small, known blast radius; "
              "the workload team can't change the gateway.",
            b="Order across repositories has to be orchestrated (platform → gateway-config in " + c("lab-up") + ", which "
              "checks out both; the agent follows from its own project, " + ad(47) + "); the template module needs version "
              "tags; more pipelines share one parallel job.",
            p="The same split, usually with one repository per agent workload and template modules published to a private registry.",
            r=[pg("02"), pg("09"), ad(16), ad(22)]),
        3: dict(
            c=f"The trial subscription {c(SUB['name'])} ({E(SUB['offer'])}) has the quota the lab needs (setup step 1.4). "
              "CAF puts each landing zone in its own subscription; more subscriptions would mean billing setup and more to watch.",
            d="Resource groups, VNets, separate state files and scoped pipeline identities stand in for landing-zone subscriptions.",
            g="One place to watch cost; the spending limit means no bill; no billing setup.",
            b="Subscription-level boundaries (policy scope, quota, RBAC at subscription scope, budgets) are only simulated; dev and prod "
              "share one region's quota; when the credit or the 30 days run out, services stop.",
            p="One subscription per landing zone and environment, under management groups, created by subscription vending.",
            r=[pg("03"), ad(1), ad(13), ad(21)]),
        4: dict(
            c="Promotion (dev → approval → prod) is central to the role. A dev that differs from prod (another tier, another network "
              "model) rehearses something prod never runs, and every v2 gateway costs " + E(d["apim_cost"]) + ".",
            d=f"Dev and prod are built the same way, from the same Terraform code: {E(d['apim_sku'])} with an inbound private "
              f"endpoint and outbound VNet integration ({ad(5)}, {ad(6)}). Both run {E(d['uptime'][0].lower() + d['uptime'][1:])}, "
              f"{E(d['cost_day'])} ({ad(25)}). "
              f"Only the values differ: address ranges ({c(NET['dev']['block'])}, {c(NET['prod']['block'])}), model capacity "
              f"(dev {d['models'][0][2]}K, prod {p['models'][0][2]}K TPM), approvals (prod stages wait for approvers) and the Entra "
              f"resource app ({c(d['entra_app'])}, {c(p['entra_app'])}).",
            g="Real promotion with approvals and the same image digest; dev is an exact rehearsal of prod's network, DNS and two-pass "
              "deploy; each environment costs only while it is up.",
            b="Dev pays the v2 rate too; both environments are rebuilt each session (" + E(LABUP_TIME) + " each with "
              "<code>lab-up</code>); while an environment is down its CD stages skip with a warning, so a merge reaches it only at "
              "the next <code>lab-up</code>.",
            p="Dev, test and prod (often a pre-production too) running all the time, in separate subscriptions; pre-production on "
              "the prod tier and size.",
            r=[pg("09"), pg("14"), ad(5), ad(6), ad(21), ad(25)]),
        5: dict(
            c="The gateway must be private in both directions: apps reach it on a private address, and it reaches Foundry privately. "
              "Standard v2 does both with an inbound private endpoint and outbound VNet integration (" + ad(6) + "), is created in "
              "minutes and has an SLA. Prod was always going to run it; the question was dev. The AI Citadel reference module's "
              "private greenfield example uses exactly this: Standard v2, VNet integration, a private endpoint, public access closed "
              "on the next apply.",
            d=f"Dev ({c(d['apim'])}) and prod ({c(p['apim'])}): {E(d['apim_sku'])}, {E(d['apim_mode'])}; {E(d['apim_cost'])} each, "
              f"so both run on demand ({ad(25)})."
              "<br><b>Not chosen for dev:</b> APIM Developer in internal VNet mode (injected into a subnet, ≈ $1.60/day, left "
              "running) next to Standard v2 in prod. Standard v2 in both lets dev rehearse prod exactly.",
            g="The same network pattern, the same DNS zone (" + c(DNS["dev"][0][0]) + ", " + ad(14) + "), the same two-pass deploy "
              "and the same token-limit counting (token bucket) in both environments: what passes in dev is what prod runs (" + tl("T3") + "–"
              + tl("T7") + "); created in " + E(d["apim_create"]) + ", so <code>lab-up</code> and the nightly <code>lab-down</code> "
              "are practical for both; an SLA (99.95%).",
            b="≈ $0.96/hour per gateway, so neither can be left running (both on demand); no hands-on practice with VNet injection "
              "(an Extend idea on " + pg("12", "12 · Setup guide", "extend") + " covers it); no self-hosted gateway option on Standard "
              "v2; one unit, no zone redundancy.",
            p="Standard v2 with 2+ units across zones, or Premium (classic or v2) with VNet injection for full network control; "
              "keeping dev and prod on the same pattern is standard practice.",
            r=[pg("05"), pg("04"), ad(4), ad(6), ad(14), ad(25), tm("APIM Standard v2"), tm("APIM Developer tier"),
               tm("Internal VNet mode")]),
        6: dict(
            c="Both gateways should look like what a hospital would deploy today: a v2 tier, created in minutes (so a nightly "
              "teardown is practical), with an SLA, an inbound private endpoint and outbound VNet integration. Azure rejects creating "
              "a v2 APIM with public network access disabled: it can only be closed once the instance exists. The AI Citadel "
              "reference module solves this with two applies.",
            d="In each environment: private endpoint " + c("pe-apim-aiplz-<env>") + " in the hub's snet-pe (dev "
              + c(NET["dev"]["hub"]["subnets"][1][1]) + ", prod " + c(NET["prod"]["hub"]["subnets"][1][1]) + "); outbound "
              "integration in snet-apim-out (dev " + c(NET["dev"]["hub"]["subnets"][0][1]) + ", prod "
              + c(NET["prod"]["hub"]["subnets"][0][1]) + "), delegated to Microsoft.Web/serverFarms, with "
              + c(NSG[0][0]) + ": 443 to the Foundry private endpoint and to the service tags AzureKeyVault (Microsoft requires "
              "it), AzureActiveDirectory and AzureMonitor; everything else to the internet is denied. The gateway stack's apply "
              "job applies, plans again and applies again while changes remain: pass 1 creates it with public access on, pass 2 "
              "sets <code>publicNetworkAccess = Disabled</code> (or keeps it for the Foundry entrance, " + ad(50) + "), before "
              "gateway-config publishes any API. A lookup of the existing "
              "service tells the passes apart (" + ad(35) + "). Apps reach the gateway at its private endpoint's address "
              f"(dev ≈ {pe_net('dev')}, prod ≈ {pe_net('prod')}, assigned at deploy).",
            g="The tier a new deployment would choose; minutes to create; private both ways; dev and prod identical; "
              + tl("T2") + " and " + tl("T9") + " check the result in both.",
            b=f"{E(p['apim_cost'])} per environment, so both come down every night; between the two passes the new, empty gateway "
              "briefly has a public endpoint; the private endpoint covers the gateway endpoint only; the integration subnet needs "
              "at least a /27, a delegation and an NSG, and snet-pe needs private endpoint network policies on for nsg-pe to apply.",
            p="Premium v2 or Premium (classic) with VNet injection for full isolation, zones and several regions; or Standard v2 as "
              "here, with 2+ units.",
            r=[pg("05"), pg("04"), pg("14"), ad(5), ad(14), ad(35), tl("T2"), tl("T9"), tm("Two-pass apply"),
               tm("APIM Standard v2"), tm("VNet integration"), tm("Private endpoint")]),
        7: dict(
            c="Foundry Agent Service can send its model calls through a bring-your-own gateway (APIM). Those calls originate from "
              "Microsoft's managed inference plane, not from your VNet, so the gateway must be reachable from there: a private APIM "
              "(public access disabled, in dev and prod) would be unreachable. The lab's one rule is that app → "
              "gateway → model never crosses the internet (read in the foundry-samples repository).",
            d=f"The staff assistant is our own Python container (Microsoft Agent Framework) on an internal Container Apps environment "
              f"({c(d['aca_env'])}) in the landing zone VNet. It calls the gateway privately with its managed identity token "
              "and, since " + ad(53) + ", its own gateway key.",
            g="The private path holds and is provable (" + tl("T1") + ", " + tl("T2") + ", " + tl("T8") + "); the workload team owns the "
              "whole runtime; the pattern works for any language.",
            b="We run our own agent loop, without Agent Service's managed threads, tools and evaluations; the Container Apps "
              "environment needs a delegated subnet; one more image to patch.",
            p="Custom agents stay on Container Apps or App Service in the spoke; Foundry prompt agents come through the gateway's "
              "separate Foundry entrance, with their identity and gateway key (" + ad(50) + ", " + ad(53) + "), with a WAF in "
              "front of it in production.",
            r=[pg("07"), pg("05"), ad(1), ad(8), ad(23), ad(50)]
              + [f'<a href="{u}">{E(n)}</a>' for n, u in DOCS if n.startswith("Foundry: bring")]),
        8: dict(
            c="APIM subscription keys are shared secrets: they must be stored, rotated and kept out of code, and they name a "
              "subscription, not a workload. Managed identities get Entra tokens with no secret at all.",
            d="Each app's user-assigned identity asks for a token for <code>api://app-aigw-&lt;env&gt;</code>; "
              "<code>validate-azure-ad-token</code> checks tenant and " + tm("audience") + "; the caller allow-list (object IDs from "
              "<code>onboarding/&lt;env&gt;/&lt;app&gt;.yaml</code>) authorises and names the app. APIM calls Foundry with its own "
              "managed identity. <b>Amended by " + ad(53) + ":</b> each caller also sends its own " + tm("gateway key")
              + " (an APIM subscription key), and the gateway checks that key and token belong to the same caller. The token "
              "stays the real test; the identities stay keyless towards Azure.",
            g="Every call is attributable to one identity; access is a reviewed pull request; the identities hold no secret "
              "(the gateway key is stored and rotated by onboarding, " + ad(53) + ").",
            b="The allow-list lives in the gateway configuration, so each change is a gateway-config run; a recreated identity gets "
              "a new object ID and must be re-onboarded; Entra app roles would be the more standard pattern.",
            p="Entra app roles on the gateway's app registration, assigned through access packages or PIM (premium Entra licences), "
              "with the gateway checking the roles claim; keys only for callers that can't use Entra.",
            r=[pg("06"), pg("08"), pg("05"), ad(22), ad(37), ad(42), ad(53), tl("T3"), tl("T4"), tl("T14"), tm("Managed identity"),
               tm("Object ID (oid)")]),
        9: dict(
            c="The trial's quota in East US 2: gpt-5-mini Global Standard 500K TPM; text-embedding-3-small Data Zone Standard "
              "1,000K TPM; gpt-5-nano 0; every Data Zone chat model 0. Account quota: AIServices 100, OpenAI 1.",
            d="Chat: gpt-5-mini, Global Standard (dev 100K, prod 300K TPM). Embeddings: text-embedding-3-small, Data Zone Standard (US) "
              "(dev 100K, prod 300K). One Foundry (AIServices) account per environment.",
            g="Fits the quota with 100K to spare; cents per day at lab volumes; embeddings stay in the US data zone.",
            b="Global Standard may process a prompt in any Azure region (data at rest stays in the geography): fine for synthetic "
              "data, not for patient data.",
            p="Data Zone Standard (US), regional Standard or provisioned throughput for chat, with a quota request; a second region for resilience.",
            r=[pg("05"), pg("16", "16 · Quota", "quota"), ad(17), tm("Global Standard"), tm("Data Zone Standard"), tm("Tokens per minute (TPM)")]),
        10: dict(
            c=f"The organisation {c(ADO['org'])} has the free grant ({E(ADO['grant'])}). The Zava estate planned a Managed "
              "DevOps Pool inside the network, but the trial has 0 quota for it and can't ask for more.",
            d=f"{E(ADO['agents'])} agents deploy through the public Azure Resource Manager API; the workload stays private; anything "
              "that must run inside the network (the tests) runs as a Container Apps job started through ARM.",
            g="$0; nothing to patch; works today.",
            b="State and registry need public endpoints (Entra-only, " + ad(11) + ", " + ad(12) + "); every stage must fit the "
              "60-minute job limit (a whole <code>lab-up</code> for one environment takes " + E(LABUP_TIME) + "); one parallel "
              "job, so runs queue.",
            p="A Managed DevOps Pool or self-hosted agents inside the VNet, with private endpoints for state, registry and Key Vault.",
            r=[pg("09"), ad(11), ad(12), ad(13), ad(23), tm("Parallel job")]),
        11: dict(
            c="Hosted agents reach storage over the internet. Common practice (CAF, Azure Verified Modules): Entra authentication, "
              "shared keys off, versioning and soft delete.",
            d=f"{c(SHARED['state_sa'])} in {c(SHARED['rg_state'])}: Entra only (shared keys off), versioning and 30-day soft "
              "delete, protected from destroy in Terraform. One container per repository, "
              + ", ".join(c(x) for x in SHARED["state_containers"][1:]) + ", plus " + c(SHARED["state_containers"][0])
              + f" for the bootstrap's own state; keys {c(SHARED['state_key'])}. Plan identities read, apply identities write, "
              "each only on its own repository's container; only the person who runs bootstrap has data rights on "
              + c(SHARED["state_containers"][0]) + " (" + ad(30) + "). Bootstrap starts with local state, then moves its own "
              "state into its container (setup step 2.3).",
            g="No storage keys anywhere; isolation per repository through RBAC on the container; the bootstrap's state is out of every "
              "pipeline's reach; cheap.",
            b="A public endpoint protected by Entra only; one account is a shared dependency for all three repositories.",
            p="A private endpoint reached from in-network agents; one state account per landing zone; a delete lock.",
            r=[pg("09"), pg("11"), pg("12", "12 · Setup guide 2.3", "s2-3"), ad(10), ad(22), ad(30), tm("Terraform state")]),
        12: dict(
            c="Prod should run exactly the bits dev tested. Basic is the cheapest registry tier; private endpoints for a registry "
              "need Premium.",
            d=f"{c(SHARED['acr'])} in {c(SHARED['rg_app_shared'])}: {E(SHARED['acr_sku'])}. <code>agent-staff-assistant-cd</code> "
              "builds once, pushes, deploys dev by digest, runs the smoke test and, after approval, deploys the same digest to prod. "
              "The app pulls with its own identity (AcrPull).",
            g="What was tested is what runs in prod; no registry passwords.",
            b="A public registry endpoint (Entra-protected), reached through the AzureContainerRegistry service tag; one registry shared by dev and prod.",
            p="ACR Premium with a private endpoint, in-network builds, image signing, vulnerability scanning and a separate prod registry.",
            r=[pg("07"), pg("09"), ad(10), ad(13), ad(44)]),
        13: dict(
            c="A lab may take shortcuts for cost and simplicity, as long as app → gateway → model stays private. A "
              "shortcut nobody wrote down becomes a habit, or gets copied into production.",
            d="Every compromise is listed with its production alternative (" + str(len(COMPROMISES)) + " today, on " + pg("11")
              + "); the data path is the one thing that is never compromised.",
            g="Honest about what the lab is; each line doubles as an interview answer on the production design.",
            b="The lab is not a complete production reference.",
            p="No compromise list; instead a risk register with exceptions signed off by Security, each with an expiry.",
            r=[pg("11"), pg("01"), ad(10), ad(11), ad(12), tm("Lab compromise")]),
        14: dict(
            c="Apps must find the gateway by its normal name and get a private address, and must not be able to find Foundry at "
              "all. Both gateways have a private endpoint (" + ad(6) + "), which uses the standard " + c(GW_ZONE) + " zone: Azure "
              "DNS (168.63.129.16, inside the VNet) reads the gateway name's public record, a redirect (" + tm("CNAME") + ") to "
              "….privatelink.azure-api.net, then answers from the linked private zone.",
            d=f"In each environment: {c(GW_ZONE)} with an A record for the gateway → its private endpoint, linked to the hub and "
              "every landing zone VNet of that environment (gateway-config adds the link once per landing zone, from its "
              "landing-zone file, " + ad(52) + "). The three Foundry zones ("
              + ", ".join(c(z) for z, _, _, _ in DNS["dev"][1:]) + ") are linked to the hub VNet only. Only the gateway hostname is "
              "needed: Terraform configures APIM through ARM."
              "<br><b>Not needed (rejected option):</b> a zone named after the gateway's own hostname (for example "
              + c(d["apim_host"]) + "), the per-hostname zone that internal-mode APIM (Developer or Premium) would need, because it "
              "has no private endpoint and so no redirect. Its reason is the DNS trap: a private zone answers for every name that "
              "ends in its name, so the obvious zone, <code>azure-api.net</code>, would answer \"not found\" for every other APIM "
              "name in the linked VNets. With private endpoints in both environments the question doesn't arise.",
            g="Each name resolves privately exactly where it should, the same way in dev and prod; other teams' and vendors' "
              "<code>*.azure-api.net</code> names resolve as normal; apps can't resolve Foundry (" + tl("T8") + ").",
            b="Each landing zone VNet must be linked to the gateway zone when it is attached (gateway-config does it, once for all "
              "its agents); zones are repeated per "
              "environment (two zones with the same name, one per environment).",
            p="Central private DNS zones in the connectivity subscription, a DNS Private Resolver in the hub, records created by Azure Policy.",
            r=[pg("04"), ad(5), ad(6), ad(15), tl("T2"), tl("T8"), tm("Private DNS zone"), tm("Private endpoint"), tm("CNAME")]),
        15: dict(
            c="CAF's hub and spoke: shared services in a hub, workloads in spokes. Peering is non-transitive, so spokes can't see each other.",
            d=f"Per environment an AI hub VNet ({c(NET['dev']['hub']['vnet'])}, {c(NET['prod']['hub']['vnet'])}) holds the gateway's "
              "outbound integration subnet (snet-apim-out) and the private endpoints of the gateway and Foundry (snet-pe). A "
              "landing zone VNet peers to it once, when its landing-zone file merges, whatever the number of agents in it ("
              + ad(52) + "); the gateway-config apply identity has Network Contributor on the hub VNet and, granted by the "
              "template, on each landing zone VNet. The Container Apps subnet's NSG allows 443 to the hub's private "
              "endpoint subnet (the template input <code>gateway_subnet_cidr</code>: the gateway's own address changes at every "
              "<code>lab-up</code>) and only the Microsoft service tags Container Apps needs; on the hub side, nsg-pe lets only "
              "the environment's landing zone range reach the gateway's endpoint, through an " + tm("application security group") + ".",
            g="Attaching a landing zone and onboarding its agents are reviewed pull requests in one repository; landing zones are "
              "isolated from each other.",
            b="A different repository creates the peering than owns the VNet (cross-repository rights); no firewall to inspect traffic.",
            p="The enterprise hub with Azure Firewall; the AI hub as a spoke or second hub; routes through the firewall; Virtual WAN or AVNM at scale.",
            r=[pg("04"), pg("08"), ad(14), ad(19), ad(52), tm("Hub and spoke"), tm("VNet peering"), tm("NSG")]),
        16: dict(
            c="The Zava estate used <code>develop</code> → canary and <code>main</code> → prod: twice the branches, and "
              "canary applied without approval. Trunk-based delivery with environment approvals is simpler and common.",
            d="One <code>main</code> per repository; short-lived branches; a pull request runs CI (plan dev and prod); a merge applies "
              "dev, and prod waits for an Azure DevOps environment approval. A stage whose environment is down skips with a "
              "warning; the next <code>lab-up</code> applies the latest <code>main</code> (" + ad(25) + "). No <code>develop</code> branch.",
            g="One path to prod; every prod change ran in dev first; fewer branches to keep in step.",
            b="<code>main</code> must always be deployable; a failed dev apply blocks the queue until fixed; a merge reaches an "
              "environment that is down only at its next <code>lab-up</code>.",
            p="The same, with release tags and the hospital's change records linked to each prod approval.",
            r=[pg("09"), ad(2), ad(22), ad(25), ad(29), ad(33), tm("Trunk-based development"), tm("Environment approval"), tm("Branch policy")]),
        17: dict(
            c="FinOps needs tokens per app. Logging every request to Event Hub and a data pipeline costs money and work, and risks "
              "logging prompts.",
            d=f"<code>llm-emit-token-metric</code> sends prompt, completion and total tokens with dimensions app, model, env and entrance to "
              f"{c(d['appi'])} / {c(p['appi'])}; a workbook shows them to FinOps. Amended by " + ad(51) + ": where a hospital "
              "charges departments, an optional per-call ledger through Event Hub adds one row per call next to the metrics "
              "(off in the lab); the metrics stay the showback.",
            g="Cheap; visible within about 5 minutes (" + tl("T7") + "); no raw prompt or completion bodies anywhere.",
            b="Pre-aggregated metrics with a small number of dimensions (Application Insights drops them unless custom metrics "
              "“with dimensions” is switched on: the monitoring stack does it; not yet confirmed on a deployment); no per-user detail; tokens "
              "aren't turned into money automatically.",
            p="The same metrics plus chargeback through cost allocation fed by the per-call ledger (" + ad(51) + "), and a "
              "governed export to the data platform for long-term reporting.",
            r=[pg("10"), pg("05"), tl("T7"), ad(51), tm("Showback")]),
        18: dict(
            c="The <code>llm-content-safety</code> policy needs a Content Safety endpoint. The Foundry (AIServices) account already "
              "includes Content Safety; a separate resource would add cost and another private endpoint.",
            d="The gateway's content-safety backend is the same Foundry account, called with APIM's managed identity (Cognitive "
              "Services User); " + tm("Prompt Shields") + " on; a blocked prompt returns 403.",
            g="No extra resource; private path; keyless.",
            b="Every call pays the extra latency; shares the account's limits; failure behaviour must be tested (" + tl("T6") + ").",
            p="The same, or a dedicated Content Safety resource with its own capacity, custom blocklists and review by the clinical safety team.",
            r=[pg("05"), pg("11"), tl("T6"), ad(43), tm("Prompt Shields")]),
        19: dict(
            c="Zava uses 10.100.0.0/16; the two labs must never overlap in case they are ever connected. A hospital will hand "
              "out addresses from its own IP plan.",
            d=f"Supernet {c(SUPERNET)}: dev {c(NET['dev']['block'])}, prod {c(NET['prod']['block'])}; in each, a /22 hub "
              f"({c(NET['dev']['hub']['cidr'])}, {c(NET['prod']['hub']['cidr'])}) and one /22 per landing zone "
              f"({c(NET['dev']['app']['cidr'])}, {c(NET['prod']['app']['cidr'])}; next {c(NET['dev']['next_app'])}, "
              f"{c(NET['prod']['next_app'])}).",
            g="Easy to read; a /20 per environment holds the hub and three landing zones, each with as many agents as its "
              "workload needs (" + ad(52) + ").",
            b="A fourth workload per environment needs a re-plan or a second block; a further agent of a workload needs no addresses.",
            p="Ranges from the hospital's IP address management, allocated by subscription vending.",
            r=[pg("04"), ad(15), ad(52)]),
        20: dict(
            c="Names should say what, which workload, which environment and where, and sort together by type.",
            d=f"<code>&lt;type&gt;-&lt;workload&gt;-&lt;env&gt;-&lt;region&gt;[-&lt;suffix&gt;]</code> with CAF abbreviations (rg, vnet, "
              f"snet, nsg, asg, pe, apim, log, appi, cae, ca, caj, id …); the suffix {c(data.SFX)} only for globally unique names "
              f"(APIM, Foundry, registry, storage): {E(SHARED['suffix'])}. Storage and registry names allow no hyphens "
              f"({c(SHARED['state_sa'])}, {c(SHARED['acr'])}). One module, <code>modules/naming</code> in aiplz-platform, computes "
              f"every name; the other two repositories use it at the tag {c(RELEASE_TAG)}.",
            g="Predictable; a name tells you its environment at a glance; every stack in every repository computes the same names "
              "without reading another stack's state.",
            b="Long names; hyphen-less storage and registry names are hard to read.",
            p="The hospital's naming standard, enforced by Azure Policy.",
            r=[pg("16", "16 · Values", "values"), ad(11), ad(12), ad(32)]),
        21: dict(
            c=f"$200 of credit with the spending limit on; both environments run APIM Standard v2 and each gateway is "
              f"{E(p['apim_cost'])}.",
            d=f"{E(SHARED['budget'])}; <code>lab-down</code> every night at 02:00 UTC for both environments, and by hand when you "
              f"finish ({ad(25)}). The credit plan ({pg('10')}) uses {E(CREDIT_PLAN[-1][1])} of "
              "the $200: " + "; ".join(f"{E(a[0].lower() + a[1:])} {E(b)}" for a, b in CREDIT_PLAN[:-1]) + ".",
            g="A forgotten environment runs at most until 02:00 UTC; alerts arrive long before the credit runs out; the plan leaves "
              "room for extra sessions.",
            b="Budgets alert, they don't stop anything; both environments are rebuilt each session (" + E(LABUP_TIME) + " each); a "
              "session that runs past 02:00 UTC is cut short by the nightly <code>lab-down</code>.",
            p="Budgets per subscription and app, cost-allocation tags, anomaly alerts, reservations; prod never torn down.",
            r=[pg("10"), pg("14"), ad(4), ad(5), ad(25)]),
        22: dict(
            c="One all-powerful service connection is one credential away from changing everything; a plan on a pull request "
              "should not be able to change anything at all.",
            d="12 user-assigned managed identities (plan and apply × three repositories × two environments), each federated "
              "with its own service connection; plan identities only read (Reader, Blob Data Reader and the custom plan-reader "
              "role of " + ad(30) + "); apply identities have only the rights on " + pg("06") + ". Created by bootstrap.",
            g="Least privilege; no secrets; a pull request plan can't change resources.",
            b="12 identities and 12 service connections to keep; bootstrap needs a Graph grant for the platform apply identity "
              "(<code>Application.ReadWrite.OwnedBy</code>).",
            p="The same pattern, with identities in each landing-zone subscription and PIM for the people who can change them.",
            r=[pg("06"), pg("09"), ad(11), ad(16), ad(30), tm("Workload identity federation"), tm("Service connection")]),
        23: dict(
            c="A diagram that says “private” proves nothing, and the hosted agents are outside the network, so they can't test "
              "the private path from inside.",
            d=f"A Container Apps job per agent ({c(d['test_job'])}, {c(p['test_job'])}) in the landing zone VNet, started through ARM by the pipeline, "
              "runs the in-network tests; " + tl("T2") + " runs from the hosted agent; " + tl("T9") + " and " + tl("T10")
              + " ask Azure Resource Manager; " + tl("T11") + "'s log check reads the gateway's traces in App Insights.",
            g="Evidence, repeatable, run on every deployment.",
            b="The test job's identity must be onboarded, and a second identity deliberately not (" + tl("T4") + "); the tests need maintenance.",
            p="The same tests in the release pipeline, plus continuous checks: policy compliance, Defender for Cloud, connection monitors.",
            r=[pg("13"), ad(7), ad(10), ad(44), tm("Container Apps job"), tm("Smoke test")]),
        24: dict(
            c="A design written down and reviewed before any code catches mistakes while they cost a sentence, not a rebuild; "
              "pages generated from one data file stay consistent with each other.",
            d=f"{len(NAV)} pages generated by Python (standard library only) from <code>data.py</code>: self-contained HTML that "
              "works offline; the code follows the design and links back to its pages.",
            g="One source of values, so diagrams and tables agree; works without a network or a server.",
            b="Values change only by regenerating; a correction goes into the generator's source, not the page.",
            p="Docs as code in each repository (Markdown, diagrams, ADRs), published to the hospital wiki.",
            r=[pg("01"), pg("16", "16 · How this guide is built", "build"), ad(1)]),
        25: dict(
            c="Each environment costs ≈ $1 an hour while up (APIM Standard v2 plus its private endpoint), both run the same tier, "
              "and the trial credit is $200, so each environment exists only for a working session. Two ordering facts shape the "
              "pipelines: an app can only be onboarded once its VNet and managed identity exist, and the gateway's allow-list holds "
              "that identity's object ID, which changes if the identity is recreated.",
            d="<code>lab-up</code> takes the parameters <b>environment: dev | prod</b> and <b>Platform only</b> (the first "
              "build). It sets <code>lab-state = up</code> first (" + ad(29) + "), applies that environment's platform stacks "
              "(the gateway: pass 1, then pass 2 sets public access as the switch says), then gateway-config (onboarding states, "
              "then the APIs), "
              "then runs T2 + T9 from outside, always from the latest <code>main</code>. The agent comes up from its own "
              "project (" + ad(47) + "): that last stage starts <code>agent-staff-assistant-up</code>, which applies the "
              "agent's landing zone and runtime (prod runs the image digest dev tested) and runs the smoke test. "
              "<code>lab-down</code> runs nightly at 02:00 UTC for both environments, and by hand for <b>both | dev | "
              "prod</b>, in reverse order: it destroys that environment's gateway-config states (APIs first, then each "
              "onboarding state), destroys the platform's gateway stack (APIM Standard v2 and its private endpoint) and sets "
              "<code>lab-state = down</code> last; half an hour earlier, at 01:30 UTC, <code>agent-staff-assistant-down</code> "
              "switches the app's runtime off (an apply with <code>runtime_enabled = false</code> removes the Container Apps "
              "app, job and environment). They keep VNets, DNS zones, managed identities, the Foundry account and its private "
              "endpoint, and all Terraform state, and exit in a minute if the environment is already down (unless "
              "<b>force</b>). <code>lab-up</code> and <code>lab-down</code> are one pipeline each with the platform project's "
              "two repositories checked out, so they fit the single parallel job; the agent's run queues behind. While an "
              "environment is down, its CD stages skip with a warning.",
            g="An environment costs ≈ $0 for its gateway while down (the Foundry private endpoints and the shared registry stay, "
              "cents a day); a <code>lab-up</code> takes " + E(LABUP_TIME) + "; the onboarding file stays valid because identities "
              "survive; the cheap, slow-to-create parts are never rebuilt; dev and prod go up and down the same way.",
            b="The code must be split along what goes down: the gateway is its own stack so it can be destroyed alone ("
              + ad(34) + "), and the agent carries an on/off variable for its runtime; each environment's gateway-config states "
              "are recreated every session; merges made while an environment is down reach it only at the next "
              "<code>lab-up</code>; the nightly run ends any session still going at 02:00 UTC.",
            p="Prod runs all the time, with several units across zones; non-production may scale down out of hours; cost is managed "
              "with reservations and budgets.",
            r=[pg("14"), pg("09"), ad(4), ad(5), ad(6), ad(16), ad(21), ad(28), ad(29), ad(34), ad(47)]),
        26: dict(
            c="The agent landing zone template must grant two roles: AcrPull for each agent's identity on the shared registry, and "
              "Network Contributor for the gateway-config pipeline on the landing zone's VNet (so its attachment can create the "
              "peering from both sides). Contributor alone cannot create role assignments, and Owner would let the workload's "
              "pipeline grant anything.",
            d="The agent's apply identity gets Role Based Access Control Administrator on its own resource groups and on the registry, "
              "with an Azure ABAC condition that allows assigning only AcrPull and Network Contributor. Bootstrap creates the workload's "
              "resource groups (a small form of subscription vending) and scopes the identity to them.",
            g="The workload team's pipeline stays self-service without being able to escalate its own rights; this is the pattern "
              "Microsoft recommends for delegating role assignments.",
            b="Conditions are harder to read and test than plain roles; a new role the template needs means a bootstrap change.",
            p="Subscription vending creates each landing zone subscription with the same constrained delegation, managed by the "
              "platform team.",
            r=[pg("06"), pg("07"), pg("08"), ad(22), ad(30), tm("ABAC condition")]),
        27: dict(
            c="Apps call the gateway with their managed identity's token for app-aigw-&lt;env&gt;. Entra v2 access tokens carry the "
              "resource app's client ID as the audience (v1 tokens carry its App ID URI). The token-limit policy answers differently "
              "for its two limits.",
            d="<code>validate-azure-ad-token</code> accepts both the client ID and the App ID URI of app-aigw-&lt;env&gt; as audience. "
              "Over the per-minute token limit the gateway returns 429 with Retry-After; when an app's monthly quota is used up it returns 403.",
            g="Callers work whichever token version they receive; apps can tell a short back-off (429) from an exhausted quota (403).",
            b="Two audience values to keep in step; tests cover both response codes.",
            p="The same, with the token version pinned in the app registration manifest and alerts on 403s from quota exhaustion.",
            r=[pg("05"), pg("06"), test_link("T5"), ad(8), ad(40), ad(42)]),
        # ------------------------------------------------------------------ ADR-028–049 (from each repository's docs/adr/)
        28: dict(
            c="<code>lab-down</code> runs every night at 02:00 UTC for both environments to stop the cost of the two gateways "
              "(" + E(p["apim_cost"]) + " each). In Azure DevOps an approval belongs to an <i>environment</i>, and only a "
              "<i>deployment job</i> that targets that environment waits for it. If teardown used deployment jobs on the prod "
              "environments, the nightly run would stop at 02:00 waiting for a person, and the prod gateway would keep costing "
              "until someone signed off its removal; an approval timeout would fail the run.",
            d="Teardown jobs (<code>templates/jobs/terraform-destroy.yml</code>) are plain jobs with the repository's apply "
              "connection: they never target an environment, so they never wait. The prod apply connections are protected another "
              "way: <b>branch control</b> on <code>sc-&lt;repo&gt;-prod-apply</code> (only runs of <code>main</code> may use them, "
              "and every branch the run uses must be protected once branch policies are on, the templates' " + c("release/v1")
              + " included, " + ad(54) + "); <b>pipeline authorisation</b> (only the "
              "pipelines that need a connection may use it; lab-down holds exactly the four apply connections of the platform "
              "and gateway-config, <code>agent-staff-assistant-down</code> the agent's two, and neither an environment); "
              "and what teardown removes is fixed in reviewed code: the agent runtime, the gateway-config states and the "
              "gateway stack. VNets, DNS zones, identities, Foundry and state stay (" + ad(25) + ", " + ad(47) + ").",
            g="The nightly run always finishes: nothing expensive is left running because nobody was awake to approve; about a "
              "minute when both environments are already down (" + ad(29) + ").",
            b="One person can remove prod's gateway without a second person agreeing. Accepted: that is the lab's normal nightly "
              "state, nothing is lost (<code>lab-up</code> rebuilds it from <code>main</code>) and only <code>main</code> can do "
              "it. These runs show under the pipeline, not in the environments' deployment history.",
            p="Production is not torn down nightly. Decommissioning goes through a change record and a destroy plan signed off by the change board; "
              "scheduled jobs that change production run under a dedicated identity with its own controls.",
            r=[pg("09"), pg("14"), ad(21), ad(25), ad(29), ad(30), tm("Environment approval"), tm("Service connection")]),
        29: dict(
            c="Both environments run on demand (" + ad(25) + "), and merges keep arriving while one is down. A CD run into a down "
              "environment would rebuild parts of it (a gateway nobody asked for) or fail on missing resources (gateway-config "
              "needs the APIM), and would ask for a prod approval for an environment nobody uses. A pipeline needs a way to know whether "
              "an environment is up.",
            d="The single source of truth is the tag " + c("lab-state") + " (<code>up</code> | <code>down</code>) on "
              + c(d["rg_net"].replace("-dev-", "-<env>-")) + ", a resource group that exists in both states; bootstrap creates "
              "it <code>down</code>. Only the platform apply identity writes it: <code>lab-up</code> sets <code>up</code> first, "
              "<code>lab-down</code> sets <code>down</code> last, so a failed teardown stays <code>up</code> and the next nightly "
              "run retries. All 12 pipeline identities can read it. Every CD and every CI pipeline "
              "starts each environment with a gate stage (<code>scripts/lab_state.py gate</code>) that sets the output "
              "<code>isUp</code> and writes a warning when the environment is down; the plan stages run only when it is "
              "<code>true</code>, so a down environment is skipped <b>before</b> any approval is requested. Anything other than "
              "<code>up</code> counts as down. <code>lab-down</code> uses the same gate with <b>force</b>; only the shared "
              "governance stack is planned and applied without a gate.",
            g="Merges while an environment is down cost nothing and ask nothing; the next <code>lab-up</code> applies the latest "
              "<code>main</code>. The state is visible in the portal and in <code>az group show</code>: no extra resource, file "
              "or pipeline variable. The nightly run over two down environments takes about a minute.",
            b="The tag can disagree with reality if someone changes resources by hand (<code>lab-down</code> with force and "
              "<code>lab-up</code> converge it again). On the first build dev is down until a <code>lab-up</code> sets it: hence "
              "setup step 2.5 is <code>lab-up</code> with <b>Platform only</b>.",
            p="Production is always on. Environment metadata (owner, cost centre, criticality, maintenance window) lives in tags "
              "and a CMDB, and pipelines read deployment freezes from a change calendar.",
            r=[pg("09"), pg("12", "12 · Setup guide 2.5", "s2-5"), pg("14"), ad(25), ad(28), ad(33), tm("Environment approval")]),
        30: dict(
            c=ad(22) + " gives each of the 12 pipeline identities its rights; the code needs more than that first list: every identity must read "
              "the environment's state tag (" + ad(29) + "); the governance stack writes at subscription scope; the gateway stack "
              "needs the gateway's Entra app; the app identity must send telemetry to the platform's App Insights, which keeps "
              "local authentication off; plain Reader can't refresh every resource; and the bootstrap's own state needs a home "
              "no pipeline can touch.",
            d="Additions: <b>Reader</b> on " + c(d["rg_net"].replace("-dev-", "-<env>-")) + " for all 12; Graph "
              "<code>Application.Read.All</code> for the platform plan and apply identities; <b>Resource Policy Contributor</b> "
              "and <b>Cost Management Contributor</b> on the subscription for the prod platform apply identity (governance); "
              "Reader on the subscription for the gateway-config apply identity; Reader on the monitoring and shared registry "
              "resource groups for the agent's identities; a custom role, <b>aiplz Terraform Plan Reader</b> (read plus the list "
              "actions Terraform calls while refreshing, as in AI Citadel), for each plan identity on the groups it plans; and "
              "Storage Blob Data Contributor on " + c(SHARED["state_containers"][0]) + " for the person who runs bootstrap only. "
              "<b>Amended by " + ad(53) + ":</b> two more custom roles, <b>aiplz Gateway Key Writer</b> (Key Vault secrets and "
              "Foundry project connections, written, never read) for the gateway-config apply identity on each workload's "
              "resource group, with RBAC Administrator there limited to Key Vault Secrets User, and <b>aiplz Deleted Key "
              "Vault Reader</b> on the subscription for each workload's apply identity, so a rebuild recovers its soft-deleted "
              "vault. "
              "RBAC Administrator is always <b>conditioned</b> to an allow-list: for the platform apply identity, the ten roles "
              "the network, monitoring and gateway stacks assign (three of them only for the optional usage pipeline, " + ad(51) + "); for the agent's, AcrPull and Network Contributor (" + ad(26) + "), plus "
              "Monitoring Metrics Publisher on the platform monitoring group. Every identity and its rights: " + pg("16", "16 · Values", "values") + ".",
            g="No identity can grant Owner, User Access Administrator, RBAC Administrator, Contributor or any role outside its "
              "list; the bootstrap's tests check the lists and that plan identities only read.",
            b="The plan role can read a few secrets while refreshing (APIM named-value secrets and subscription keys, workspace "
              "shared keys, Cognitive Services keys): accepted, as AI Citadel accepts it; a gateway key alone opens nothing "
              "without its caller's token (" + ad(53) + "). The condition "
              "lists must change with the code: a new role assignment in a stack needs a bootstrap change. A read-only plan "
              "identity can't create (or lock) a state file that doesn't exist yet, so a new state is planned from an empty "
              "local state and the apply identity creates it, applying only the reviewed changes "
              "(<code>scripts/terraform_stack.py</code>).",
            p="One plan/apply pair per landing-zone subscription, conditions maintained centrally as policy-as-code, privileged "
              "role changes through PIM with approval, and an access review of every pipeline identity.",
            r=[pg("06"), pg("16", "16 · Values", "values"), ad(22), ad(26), ad(29), ad(31), ad(35), ad(53), tm("ABAC condition"),
               tm("Workload identity federation")]),
        31: dict(
            c="The internal Container Apps environment of an agent landing zone sends its console and system logs to a Log "
              "Analytics workspace, and authenticates to it with the workspace's shared key. The platform workspace "
              + c(d["law"].replace("-dev-", "-<env>-")) + " has shared-key access off and lives in the platform's monitoring "
              "group: using it would mean the agent's pipeline reading a key on a resource it doesn't own, and turning local "
              "authentication back on for the platform.",
            d="The template creates a workspace per landing zone, " + c("log-agent-<code>-<env>-eus2") + " (here "
              + c(d["app_law"]) + ", 30 days, shared by the workload's agents, " + ad(52) + "), in the landing zone's own "
              "resource group, and points the Container Apps environment at it. Application telemetry (traces, exceptions, "
              "dependency calls) still goes to the platform's " + c(d["appi"].replace("-dev-", "-<env>-")) + ", sent with each "
              "agent identity's Entra token. The template owns that telemetry contract (" + ad(49) + "): it takes the platform "
              "App Insights as an input, grants every container agent's identity Monitoring Metrics Publisher on it and outputs "
              "<code>telemetry_env</code>, the environment every container sets. <b>Amended by " + ad(53) + ":</b> the "
              "template also creates one " + tm("Key Vault") + " per landing zone for its agents' gateway keys ("
              + c("kvagent<code><env><sfx>") + ": RBAC, public access off, purge protection, a private endpoint in "
              "<code>snet-pe</code> whose DNS record gateway-config writes) and outputs each container agent's versionless "
              "secret URI; the Foundry project's gateway connection moved to its onboarding.",
            g="The workload's apply identity needs no rights outside its resource groups for logs; the platform workspace keeps shared "
              "keys off; a team's console logs stay in its own scope. The platform still sees what matters across apps: gateway "
              "logs and token metrics come from APIM.",
            b="Two places to look (gateway and agent telemetry in the platform, container logs in the landing zone's workspace); the landing "
              "zone's workspace keeps shared-key access on, because Container Apps uses the key for the console logs.",
            p="A central workspace per landing-zone subscription or region, fed by diagnostic settings that Azure Policy deploys, "
              "behind an Azure Monitor Private Link Scope, with resource-context access control.",
            r=[pg("07"), pg("10"), ad(13), ad(30), ad(49), ad(52), ad(53), tm("Agent landing zone"), tm("Telemetry contract")]),
        32: dict(
            c="Globally unique names (APIM, Foundry, the state account, the registry) need a suffix. The obvious choice is a "
              "random one chosen at bootstrap. A random value must be stored and handed to every stack of three repositories, "
              "and a stack run without it computes different names. Stacks find each other's resources by name and never read "
              "each other's state.",
            d="<code>modules/naming</code> derives it: the first five hex characters of the SHA-256 of "
              "<code>&lt;subscription id&gt;/aiplz</code>, the way AI Citadel's naming module derives its seed. Every stack in "
              "every repository computes the same names from the subscription ID alone. The variable <code>name_suffix</code> "
              "(<code>NAME_SUFFIX</code> in the variable groups) overrides it only to move off a name still held by a "
              "soft-deleted resource. Bootstrap prints the value as <code>name_suffix</code> (setup step 2.2).",
            g="Nothing secret-like to store and no ordering dependency: a fresh clone, a pipeline and your laptop compute the same "
              "names, and names stay the same across a full teardown and rebuild. The naming module's tests pin them.",
            b="The suffix is guessable from the subscription ID; names aren't secrets (every control is identity- and "
              "network-based), so this costs nothing real. Rebuilding while a soft-deleted APIM or Foundry still holds a name "
              "needs a purge or the override.",
            p="The same derivation, or names allocated by subscription vending and published as variables, with an explicit "
              "override for soft-delete collisions.",
            r=[pg("16", "16 · Values", "values"), pg("12", "12 · Setup guide 2.2", "s2-2"), ad(20), ad(11), ad(12),
               tm("Soft delete / purge")]),
        33: dict(
            c="Every Terraform root is applied by a pipeline, prod after an approval (" + ad(16) + "). An approver should approve "
              "exactly what will happen, the identity that only reads should do the planning, and a root with nothing to change "
              "should not ask anyone for anything. Azure DevOps asks for an approval when a stage starts, before its jobs' "
              "conditions are evaluated.",
            d="Each root in each environment is a pair of stages (<code>templates/stages/terraform-stack.yml</code>): "
              "<b>plan</b>, a plain job signed in as the plan identity, writes a " + tm("saved plan") + " per instance (one per "
              "onboarded app, " + ad(37) + "), publishes it with a summary (create, update, replace, delete) and sets the output "
              "<code>hasChanges</code>; <b>apply</b> runs only when <code>hasChanges</code> is true (a stage condition, so no "
              "approval is asked otherwise): a deployment job on <code>&lt;repository&gt;-&lt;env&gt;</code> (approvals on the "
              "prod ones), signed in as the apply identity, applies exactly the saved plan. For the gateway it then plans again "
              "and applies while changes remain (pass 2, " + ad(35) + "). A plan that deletes or replaces something writes a "
              "warning next to the approval. CI runs the plan stages only.",
            g="The approver sees the plan that is applied, and Terraform refuses a saved plan whose state changed since (a stale "
              "plan), so nothing slips in between. An unchanged root costs one plan job and no approval; the plan identity can "
              "never change anything.",
            b="Two jobs per root (about 1–2 minutes each, more agent minutes); a stale plan fails the apply, and the stage pair "
              "is run again; the gateway's second pass is applied without a second approval (the approval covers the stack "
              "converging).",
            p="The same, plus policy checks on the saved plan (for example Checkov or OPA on <code>terraform show -json</code>), "
              "drift detection, and plan artifacts kept as change-record evidence.",
            r=[pg("09"), ad(16), ad(29), ad(35), ad(37), tm("Saved plan"), tm("Plan / apply"), tm("Environment approval")]),
        34: dict(
            c="Part of the platform must be destroyed every night (only the gateway, " + ad(25) + ") and rebuilt in minutes, by "
              "pipelines with saved plans and approvals, and the other repositories must find it by name. One big root would "
              "make <code>lab-down</code> a targeted destroy (fragile) and every change a plan of everything. AI Citadel splits "
              "its platform into ordered stacks with one state each and no remote state.",
            d="Six root configurations, each with its own state in " + c(SHARED["state_containers"][1]) + ": "
              "<b>governance</b> (<code>shared/governance.tfstate</code>: policy assignments and the budget), and per "
              "environment <b>network</b> (hub VNet, subnets, NSGs, ASGs, private DNS zones), <b>monitoring</b> (Log Analytics, "
              "App Insights, the showback workbook), <b>identity</b> (the gateway's Entra app " + c("app-aigw-<env>") + ", a stack "
              "of its own), <b>ai-services</b> (Foundry, its deployments and private endpoint) and <b>gateway</b> (APIM, its "
              "private endpoint, telemetry, roles, named values). Order: network → monitoring → identity → ai-services → "
              "gateway, governance first. Only <b>gateway</b> goes up and down with <code>lab-up</code> / <code>lab-down</code>. "
              "The identity stack is separate because the Entra app must outlive <code>lab-down</code>: its client ID is the "
              "audience in every app's token, so onboarding files never change when the gateway is rebuilt; it is also the only "
              "stack that writes to Microsoft Graph.",
            g="<code>lab-down</code> is a plain destroy of one state, quick and safe; plans are small and each change has a small "
              "blast radius; Graph rights are needed by one stack (plus a read for the gateway's lookup).",
            b="Six pipeline stages per environment, in a fixed order; a missing upstream resource fails the next stack's plan (by "
              "design: the lookup by name is the ordering check).",
            p="The same split, with the network moving into the connectivity subscription's vending process and governance into "
              "the management-group hierarchy (ALZ policies), each with its own pipeline and approvers.",
            r=[pg("03"), pg("09"), pg("14"), ad(25), ad(29), ad(35), tm("Terraform state")]),
        35: dict(
            c="Azure refuses to create an APIM v2 service with public network access disabled, and disabling it later needs a "
              "private endpoint whose connection is accepted. " + ad(6) + " decided to close it in a second apply, but not how the second apply "
              "knows it is the second. The options were a pipeline variable (the pass number), a separate resource that closes "
              "it, or AI Citadel's existence check.",
            d="This is the pattern of AI Citadel's APIM module. <b>Absent</b> (pass 1): "
              "Terraform creates APIM open, with its private endpoint, roles, telemetry and named values, and a check prints that "
              "a second apply is needed. <b>Present</b> (pass 2): the same stack and values plan "
              "<code>publicNetworkAccess = Disabled</code>. The pipeline's apply job applies the saved plan, plans again with the "
              "apply identity and applies while changes remain (two passes at most, " + ad(33) + "). Nothing reopens it; an "
              "override exists for troubleshooting only. <code>lab-down</code> destroys the stack and the service stays "
              + tm("Soft delete / purge", "soft-deleted") + " for 48 hours; the stack sets <code>recover_soft_deleted = "
              "true</code>, so the next <code>lab-up</code> recovers it (pass 1 opens it, pass 2 sets it as the switch says: closed, or open for the Foundry entrance). Purging on "
              "destroy stays off: it needs a subscription-wide right the pipeline identities don't hold. With "
              "<code>foundry_agents_enabled</code> (dev and prod) pass 2 keeps public access on for the Foundry entrance and "
              "<code>/openai</code> refuses every public source in its policy (" + ad(50) + "); " + tl("T9") + " checks that "
              "the gateway matches the switch.",
            g="Idempotent and self-healing: a run that stopped after pass 1 is closed by the next run of any kind. One code path "
              "for create and update; tests cover both passes.",
            b="For a few minutes between the passes the new gateway accepts public traffic; its policies still demand an Entra "
              "token from an onboarded identity, and nothing is published yet. The plan identity must read the service, one more "
              "call per plan. Not yet confirmed on a deployment: recovering a soft-deleted Standard v2 service at <code>lab-up</code> works with "
              "this sequence, and " + tl("T9") + " shows <code>Disabled</code> after pass 2.",
            p="The same check, or Premium (classic or v2) with VNet injection, which is private by construction (" + ad(5) + ").",
            r=[pg("05"), pg("14"), ad(6), ad(25), ad(33), ad(36), tl("T9"), tm("Two-pass apply"), tm("Soft delete / purge")]),
        36: dict(
            c="Page 11 names built-in Azure Policy definitions; the exact ones had to be checked against today's catalogue. "
              "The check found the Cognitive Services “disable public network access” definition deprecated in favour of a "
              "newer one, and <b>no</b> built-in definition that denies public access on an APIM gateway (the closest only "
              "audits private link).",
            d="Seven assignments at subscription scope, each with a message naming its decision, applied by the shared governance "
              "stack with the prod platform apply identity (" + ad(30) + "): <code>aiplz-deny-ai-public-access</code> (AI "
              "Services must restrict network access: Deny, which makes " + tl("T10") + " real), "
              "<code>aiplz-deny-ai-key-access</code> (AI Services key access disabled: Deny), "
              "<code>aiplz-allowed-locations</code> (East US 2 only: Deny) and <code>aiplz-audit-apim-private-link</code> (APIM "
              "should use private link: Audit). The gateway's privacy is carried by the two-pass close (" + ad(35) + ") and "
              "checked by " + tl("T9") + ". The same stack holds the budget (" + ad(21) + "). Left out: a policy that Container "
              "Apps environments must be internal (the template only creates internal ones) and a tag policy with Modify (it "
              "would need a managed identity with write rights on the subscription). <b>Models only through the gateway</b> ("
              + ad(50) + "): <code>aiplz-deny-model-deployments</code> (Not allowed resource types: "
              "<code>Microsoft.CognitiveServices/accounts/deployments</code>, everywhere but the platform's AI services resource "
              "groups), <code>aiplz-deny-ai-accounts-outside-platform</code> (a custom definition: outside those resource groups "
              "only Foundry resources, kind AIServices) and <code>aiplz-deny-ml-workspaces</code> (no Azure Machine Learning "
              "workspace: classic Foundry hubs and projects, new Foundry only); built-in where one fits exactly, custom where "
              "none does. " + tl("T10") + " also tries a model deployment in an agent resource group.",
            g="A mistake that would expose Foundry or turn its keys back on is denied even when a pipeline has the rights; no "
              "assignment has a managed identity, so nothing writes behind Terraform's back.",
            b="The gateway's privacy depends on code and a test, not on a deny policy; Allowed locations also governs the "
              "bootstrap's resources, so anything outside East US 2 needs an exemption. Residual risk: a team's Foundry "
              "resource still offers its non-model AI APIs (Language, Vision) to identities with a data role on it; only the "
              "project's own identity gets one, and the team's apply identity cannot grant any Cognitive Services role.",
            p="ALZ policy initiatives at management-group level (including private DNS with DeployIfNotExists), a custom deny "
              "for APIM public access with an exemption process for creation, and Defender for Cloud regulatory compliance "
              "(HIPAA/HITRUST).",
            r=[pg("11"), ad(13), ad(21), ad(35), ad(50), tl("T9"), tl("T10")]),
        37: dict(
            c="An agent gets gateway access from reviewed files: its own <code>onboarding/&lt;env&gt;/&lt;app&gt;.yaml</code> and, "
              "once for its landing zone, <code>onboarding/&lt;env&gt;/landing-zones/&lt;workload&gt;.yaml</code> ("
              + pg("08") + "). AI Citadel turns its equivalent into an APIM product with a subscription key. This lab first "
              "had no keys: callers send their managed identity's token and the gateway checks the token's object ID. APIM policies are "
              "static XML, so the allow-list and limits must be written into a policy somewhere, and changing one agent must not "
              "risk the others.",
            d="<b>One Terraform state per agent per environment</b> (" + c("<env>/onboarding/<app>.tfstate") + ") owns the "
              + tm("policy fragment") + " <code>app-&lt;app&gt;</code>: it checks the token's object ID against the agent's "
              "callers, names it, refuses models outside its list, applies <code>llm-token-limit</code> with the agent as "
              "counter key and switches content safety per the file. <b>One state per landing zone per environment</b> ("
              + c("<env>/landing-zones/<workload>.tfstate") + ", " + ad(52) + ") owns both peering sides "
              "(<code>peer-hub-to-agent-&lt;workload&gt;</code>, <code>peer-agent-&lt;workload&gt;-to-hub</code>) and the DNS "
              "link (<code>link-agent-&lt;workload&gt;</code>), once whatever the number of agents; an agent's file names its "
              "<code>landing_zone</code>, never a network, and shares its landing zone's owner and " + tm("PHI boundary")
              + ". <b>One state per environment</b> for <code>stacks/apis</code> owns the API, backends, shared fragments, the "
              "diagnostic and the caller registry (" + ad(38) + "). Order: landing-zone states, agent states, <code>apis</code>, "
              "then destroy the agent states whose file is gone, then the landing-zone states whose file is gone (one still "
              "named by an agent is refused). The same rules are checked three times: the JSON schemas, the CI script "
              "<code>check_onboarding.py</code> and Terraform preconditions. <b>Amended by " + ad(53) + ":</b> the agent's "
              "state also creates its " + tm("APIM product") + " and subscription <code>aiplz-&lt;app&gt;</code> (its "
              + tm("gateway key") + "), regenerates the key every 60 days or when the file raises <code>key_generation</code>, "
              "and delivers it without putting it in state: to the secret <code>aiplz-gateway-key-&lt;app&gt;</code> in its "
              "landing zone's Key Vault, or to a Foundry project's connection. “Keyless” now means no key towards Azure, not "
              "no key for the gateway. Offboarding deletes the product and subscription; the secret is left to expire.",
            g="An onboarding change touches one agent, or one landing zone's network; Security reviews exactly "
              "<code>onboarding/</code> for access changes, operators review <code>policies/</code> and <code>stacks/</code>; "
              "offboarding is a pull request that deletes the file.",
            b="Each agent and each landing zone costs one more state file and one more pipeline step per environment (seconds).",
            p="Entra app roles assigned through access packages (" + ad(8) + "), or Citadel-style products where keys are "
              "acceptable; the same one-state-per-consumer layout keeps the blast radius small.",
            r=[pg("08"), pg("05"), pg("12", "12 · Rotate a gateway key", "rotate-key"), ad(8), ad(15), ad(27), ad(38), ad(52),
               ad(53), tl("T4"), tm("Policy fragment"), tm("Landing-zone attachment"), tm("Object ID (oid)")]),
        38: dict(
            c="The design drew the registry of onboarded apps as a fragment containing one include per app fragment. AI Citadel "
              "records twice that a policy fragment cannot include another fragment, so such a registry fragment would be "
              "rejected when saved.",
            d="<code>stacks/apis</code> renders the registry straight into the API policy, at the place the design put the "
              "registry fragment: one <code>&lt;include-fragment fragment-id=\"app-&lt;app&gt;\"/&gt;</code> per onboarding file "
              "present. The same stack owns it, it lists exactly the files present, and the order of " + ad(37) + " holds. A "
              "comment in the policy names the registry so the portal view still explains it. <b>Amended by " + ad(53)
              + ":</b> the registry also binds each caller to its gateway key. The API policy records the subscription and "
              "product of the key APIM accepted; the app's fragment, after its caller match, refuses any other subscription "
              "with 403 <code>subscription_mismatch</code> (the " + tm("key binding") + "). The policy removes the "
              "<code>api-key</code> header and query parameter before the backend call.",
            g="Works whether or not APIM allows nested includes (not yet confirmed on a deployment; nothing to undo either way).",
            b="Adding or removing an app re-saves the API policy (one small update), as it would have re-saved the fragment.",
            p="The same, or per-app policies on products where keys are used; a policy-as-code pipeline renders it either way.",
            r=[pg("05"), ad(37), ad(41), ad(53), tm("Policy fragment"), tm("Key binding")]),
        39: dict(
            c="The Azure OpenAI contract has dozens of operations (assistants, files, batches, images, audio …), and whatever "
              "the gateway publishes an onboarded identity can call. The staff assistant needs two: chat completions and "
              "embeddings.",
            d="<code>apis/azure-openai/openapi-2024-10-21-minimal.json</code> holds only the two POST operations of the GA "
              "contract 2024-10-21, on the classic <code>deployments/{id}</code> paths. It is vendored (no download at plan "
              "time). The API is <code>azure-openai</code> at <code>/openai</code>, HTTPS only; since " + ad(53) + " it "
              "requires a subscription key (the caller's gateway key). A test asserts exactly these two operations.",
            g="Least exposure: everything else answers 404 at the gateway before any policy runs; adding an operation is a "
              "reviewed change with its test.",
            b="Callers may pass any <code>api-version</code> (the app uses 2024-10-21); the backend validates the full request; "
              "the newer <code>/openai/v1</code> surface isn't published.",
            p="The same allow-list approach, with the published surface reviewed by the API governance board and versioned per "
              "consumer.",
            r=[pg("05"), ad(37), ad(42), ad(53)]),
        40: dict(
            c="Page 05 promises the same JSON body for every refusal, and that no raw prompt or completion is logged (in a "
              "hospital they may hold patient data). Policies refuse in two ways: our own responses (not onboarded, model not allowed) "
              "answer at once, while a failing built-in policy (token, token limit, content safety) jumps to the error section "
              "with wording we don't control.",
            d="Every refusal answers <code>{\"error\": {\"code\", \"message\"}}</code> as JSON. Codes: 401 "
              "<code>subscription_key_missing</code> and 401 <code>subscription_key_invalid</code> (APIM's own key check, "
              "reshaped in the error section), 401 <code>unauthorized</code>, 403 <code>caller_not_onboarded</code>, 403 "
              "<code>subscription_mismatch</code> (" + ad(53) + "), 403 <code>model_not_allowed</code>, 429 "
              "<code>token_limit</code> (with <code>Retry-After</code>), 403 <code>token_quota</code>, 403 "
              "<code>content_blocked</code>, 503 <code>content_safety_unavailable</code>, 5xx <code>gateway_error</code>, and "
              "the PII step's 400 <code>streaming_not_supported</code>, 403 <code>pii_blocked</code>, 413 "
              "<code>pii_check_too_large</code> and 503 <code>pii_check_unavailable</code> (" + ad(48) + "). Each "
              "policy that can fail first records its stage, so the errors fragment classifies by status and stage, not by "
              "message text. Backend headers that reveal region, deployment or capacity are stripped. Raw bodies are never "
              "logged: the API's diagnostic logs headers only (no bodies in any direction, never <code>Authorization</code>); "
              "token metrics carry counts only. Only masked text is logged, and only through the <code>trace</code> policy "
              "(source <code>aiplz-content</code>). APIM's LLM message logging stays off: the diagnostic setting sends "
              "<code>GatewayLogs</code> only, because Microsoft does not document whether <code>GatewayLlmLogs</code> records "
              "the body before or after the policies run. Amended by " + ad(51) + ": with the optional usage pipeline each "
              "authenticated call also leaves one " + tm("Usage event", "usage event") + " in <code>AiplzUsage_CL</code> "
              "(365 days) with the same error codes: counts and metadata, never message text; calls without a valid token "
              "stay in <code>GatewayLogs</code> only. Amended by " + ad(53) + ": the diagnostics hide the <code>api-key</code> "
              "header and query parameter, and usage events name the key's subscription and product, never the key.",
            g="Apps and tests (" + tl("T3") + "–" + tl("T6") + ", " + tl("T14") + ") match on <code>error.code</code>, not on prose; troubleshooting "
              "uses status, stage, app and model, and content only in its masked form (Security and platform engineers, "
              + ad(49) + ").",
            b="No raw message content to debug with. Not yet confirmed on a deployment: the content-safety refusal reaches the error section "
              "with 403 (" + tl("T6") + "); if it answers directly, the status is still right and only the body differs.",
            p="The same rules, written into the hospital's logging standard and checked by Security; if content must ever be kept, "
              "a separate, access-controlled store authorised by the privacy office, never the gateway logs.",
            r=[pg("05"), pg("13"), ad(27), ad(41), ad(48), ad(49), ad(51), ad(53), tl("T5"), tl("T6"), tl("T14")]),
        41: dict(
            c="Policy XML is the gateway's behaviour, and nothing can run it offline. APIM also rewrites the XML it stores, so a "
              "resource that compares its body with Azure shows a change on every plan; and the azurerm fragment resource "
              "sometimes fails while waiting for its creation.",
            d="All XML lives in <code>policies/</code> (static files and templates) and Terraform renders it; nothing is typed in "
              "the portal. <code>terraform test</code> compares the rendered XML with reviewed " + tm("golden file", "golden files")
              + " (an app fragment, an app with two callers and content safety off, the API policy with two apps and with none, "
              "the content safety fragment): a failing golden test means the gateway's behaviour changed. Fragments are "
              "<code>azapi_resource</code> objects that ignore their body; a change goes out as an update triggered by the "
              "SHA-256 of the XML (AI Citadel's pattern), and a fragment in use is never deleted to be recreated.",
            g="Plans are quiet when nothing changed and exact when something did; behaviour changes are visible in review.",
            b="Changes made in the portal aren't detected for fragments (the next content change overwrites them), so operators "
              "change policy only by pull request; golden files must be updated together with intended template changes.",
            p="The same, plus a non-production gateway where every policy change meets the test suite before it reaches prod "
              "(here: dev and its smoke test).",
            r=[pg("05"), ad(38), ad(40), tm("Golden file"), tm("Mocked test"), tm("Policy fragment")]),
        42: dict(
            c="The app calls the models only through the gateway, and the gateway accepts a token only when it is for <b>its "
              "own</b> Entra app (" + c("api://app-aigw-<env>") + "). A token for the usual Azure OpenAI scope is refused with "
              "401: the token must be addressed to the gateway, not to the model behind it. The open question was whether "
              "Microsoft Agent Framework keeps a custom scope.",
            d="Checked in the source of the pinned packages: a <b>callable</b> token provider passed as "
              "<code>credential=</code> is used unchanged, while a credential <i>object</i> is wrapped with the hard-coded "
              "Cognitive Services scope. So the app builds <code>OpenAIChatCompletionClient</code> (chat completions, which the "
              "gateway publishes) with a callable that asks <code>ManagedIdentityCredential</code> for "
              + c("api://app-aigw-<env>/.default") + ", the gateway's host as endpoint and API version 2024-10-21. Embeddings use "
              "the OpenAI client with the same provider. <b>Amended by " + ad(53) + ":</b> the gateway also asks for the "
              "agent's own " + tm("gateway key") + ". The app builds one <code>AsyncAzureOpenAI</code> client with the token "
              "provider and an HTTP transport that adds the key as the <code>api-key</code> header, and hands it to Agent "
              "Framework (<code>async_client=</code>), so chat and embeddings share it. The key is read at run time from the "
              "landing zone's Key Vault (<code>GATEWAY_KEY_SECRET_URI</code>, versionless) with the agent's identity, kept in "
              "memory, and read again once after a 401 <code>subscription_key_invalid</code> (a rotation). A unit test runs "
              "this exact construction against a mock transport and checks the URL, API version, token scope, the "
              "<code>api-key</code> header, the rotation retry and <code>max_completion_tokens</code>.",
            g="No key for Azure and none in the environment: the app refuses to start if <code>GATEWAY_KEY</code> or an OpenAI "
              "key variable is set; a rotation needs no restart or new revision; the call pattern is pinned by a test.",
            b="One more moving part at run time: an agent that can't read Key Vault fails with its own "
              "<code>gateway_key_unavailable_&lt;status&gt;</code> or <code>gateway_key_unreachable</code> instead of calling "
              "without a key; a rotation costs one refused call and a retry. The SDK retries a 429 twice; one that outlasts the retries reaches the caller with the gateway's <code>Retry-After</code>.",
            p="The same, or the Responses API once the gateway publishes <code>/openai/v1</code>; token audiences agreed with "
              "the identity team.",
            r=[pg("06"), pg("07"), ad(8), ad(27), ad(39), ad(53), tl("T1"), tl("T3"), tl("T14"), tm("Audience"),
               tm("Managed identity"), tm("Gateway key")]),
        43: dict(
            c="The assistant answers admin questions. In a hospital the riskiest wrong answer is a clinical one, and the riskiest "
              "data to send anywhere is patient data. Instructions to a model are advice, not a control, and the question has "
              "already left the app by the time the model decides.",
            d="<code>staff_assistant/guard.py</code> checks every question <b>before</b> retrieval and before the gateway. "
              "Patient references (patient, MRN, health record, bed numbers …) and clinical requests (diagnosis, symptoms, "
              "treatment, dosing, medication names, triage …) get a fixed refusal pointing to the hospital's sanctioned clinical resources, "
              "with <code>refused: true</code> and the reason. A refused question causes no model call and no log of its text. "
              "The agent's instructions repeat the rule, and the gateway's " + tm("Prompt Shields") + " are the third line. "
              "Admin phrasings with clinical-sounding words (“sick leave”) are allowed on purpose and tested.",
            g="Deterministic, testable behaviour; the smoke job checks a refusal end to end in Azure.",
            b="Keyword rules miss paraphrases a model would catch (so the other two lines stay); a clinician's admin question that "
              "mentions a patient is refused, which is acceptable for an admin tool.",
            p="A clinical-safety review of the rules, custom categories in Azure AI Content Safety at the gateway, and monitoring "
              "of refusals by the clinical safety officer.",
            r=[pg("07"), ad(18), ad(46), tl("T6"), tm("Prompt Shields")]),
        44: dict(
            c="The smoke test (" + tl("T1") + ", " + tl("T3") + "–" + tl("T6") + ", " + tl("T8") + ", " + tl("T11") + ") must "
              "run inside the landing zone's VNet, as a Container Apps job in the same environment as the app. It could ship as its own image or inside the "
              "app's: the digest that passed the test should be the digest that serves.",
            d="<code>agents/staff-assistant/Dockerfile</code> is built from the agent's own folder and holds two packages: "
              "<code>staff_assistant</code> (the app) and <code>smoke</code> (<code>agents/staff-assistant/smoke</code>; the "
              "job's command is <code>python -m smoke</code>); every container agent of the workload follows the same rule with "
              "its own image and smoke package (" + ad(52) + "). CD builds each image once, pushes, deploys the agent's app and "
              "job on the same digest, runs the job, and only then moves that agent's <code>env-&lt;env&gt;</code>. The smoke package doesn't import the app, so an app bug "
              "can't hide a gateway failure; it calls the app once to prove the whole chain. The image is multi-stage, from a "
              "hash-locked requirements file, running as a non-root user.",
            g="One build, one scan, one digest to promote: prod runs exactly what dev tested.",
            b="The test code ships in the production image (about 30 KB of Python, no extra dependencies, no listener).",
            p="The same, or a signed test image built from the same commit and recorded with the release; a hospital's image "
              "policy may forbid test code in production images.",
            r=[pg("07"), pg("13"), ad(12), ad(23), ad(52), tm("Smoke test"), tm("Container Apps job")]),
        45: dict(
            c="The app is used only during study sessions and by the smoke job, and Container Apps (Consumption) charges nothing "
              "at zero replicas. The app also starts before it can reach the gateway: a new landing zone is deployed by its "
              "CD before its onboarding file can merge, so peering, the DNS link and the allow-list entry arrive after the "
              "app.",
            d="The app scales from 0 to 2 replicas (an HTTP rule at 10 concurrent requests). Its startup, liveness and readiness "
              "probes all use <code>/healthz</code> (the process is up), not <code>/readyz</code>: a probe on the snippet "
              "embeddings would fail the first revision of a new landing zone. <code>lab-up</code> attaches gateway-config "
              "before <code>agent-staff-assistant-up</code> runs (" + ad(47) + "), so a lab-up meets an attached gateway; "
              "the decision is for that first deployment. <code>/readyz</code> still reports whether the "
              "embeddings are loaded (503 with <code>Retry-After</code> until they are), and the smoke job polls it before "
              "asking questions. The app loads the embeddings in the background, with a short cool-down after a failure.",
            g="An idle environment costs nothing for the app; deployments don't depend on the gateway being attached yet.",
            b="The first question after idle waits for a cold start plus one embeddings call (seconds); a replica can answer 503 "
              "until it is ready. Not yet confirmed on a deployment: whether a scaled-to-zero app starts a replica on a new revision, and how "
              "long a cold start takes inside an internal environment.",
            p="At least one replica per zone for anything clinicians depend on, readiness on real dependencies, and onboarding "
              "before deployment.",
            r=[pg("07"), pg("14"), ad(21), ad(25), ad(29), ad(47)]),
        47: dict(
            c=ad(2) + " splits the code into repositories by persona; it does not say how they map to Azure DevOps "
              "projects. In a hospital each agent workload's team is its own unit with its own people and change process. If every team "
              "worked in the platform team's project, every team would see, and with project rights could change, every "
              "other team's pipelines, connections and approvals; the platform's variable groups would carry every team's "
              "connection IDs; and a new team would mean editing the bootstrap, lab-up, lab-down and the templates. The "
              "platform team's work should not grow with the number of teams. You chose a project per team.",
            d="<b>Projects</b>: the platform team's project " + c(ADO["project"]) + " holds aiplz-platform and "
              "aiplz-gateway-config, their pipelines, lab-up and lab-down; each " + tm("agent workload") + " gets its own "
              "project, the first is " + c(AGENT_PRJ) + " (" + c(REPOS[2]["name"]) + "). <b>Workload vending</b> ("
              + tm("Workload vending") + ", amended by " + ad(52) + "): the bootstrap takes <code>agent_workloads</code> "
              "(key = workload code: repository name, developers group, optional project name and branch-policy switch) and "
              "gives each workload a project <code>agent-&lt;code&gt;</code> with its "
              "repository, 4 service connections, 2 environments (prod approval: the team + platform engineers), variable "
              "groups with the same names as everywhere, the pipelines <code>&lt;repo&gt;-ci</code>, <code>-cd</code>, "
              "<code>-up</code>, <code>-down</code>, and in Azure its resource groups, registry, pipeline identities, roles "
              "and state container; a new agent of an existing workload needs no vending, it is an entry in the workload's "
              "<code>agents</code> map. <b>The platform project knows no agent</b>: lab-up ends with "
              "<code>lab_prove_&lt;env&gt;</code>, and each team's <code>-up</code> triggers on it across projects ("
              + tm("Pipeline completion trigger") + ", stage filters, <code>Resources.TriggeringAlias</code> picks the "
              "environment); each <code>-down</code> runs at 01:30 UTC, before lab-down. <b>Cross-project access stays "
              "narrow</b>: the bootstrap sets every project's pipeline settings at their strictest (job scope limited to the "
              "project), and the team's " + tm("project build identity") + " joins the platform project's Readers (what "
              "Microsoft documents for one project reading another) to read the templates, scripts and module sources and "
              "see lab-up.",
            g="Teams are isolated (people, approvals, connections, run history); a new workload adds objects only, and the "
              "tests prove a second workload changes no platform object; lab-up does the same work whatever the number of teams, "
              "and gateway-config is applied before any agent comes up, so each agent's smoke test meets an attached gateway.",
            b="One more moving part between projects (the trigger and the build identity's read rights); an agent that fails "
              "to come up fails its own <code>-up</code> run, not lab-up; if a <code>-down</code> fails, that workload's runtime "
              "stays on until the next night (it only costs: its gateway is gone). Not yet confirmed on a deployment: lab-up starts "
              "exactly one <code>-up</code> run across projects and <code>Resources.TriggeringAlias</code> picks its "
              "environment; the build identity exists right after the project is created and can read the platform project; "
              "the PAT's scopes may set the pipeline settings.",
            p="A subscription per agent workload's landing zone (true subscription vending), the project created by the same vending "
              "request, a dedicated read-only identity instead of the build identity for template reads, and protected "
              "release tags for the templates.",
            r=[pg("02"), pg("09"), pg("12", "12 · Setup guide, step 2.2", "s2-2"), pg("14"), ad(2), ad(22), ad(25), ad(26),
               ad(28), ad(29), ad(30), ad(52)]),
        48: dict(
            c="Hospital staff will type names, phone numbers and record numbers into agents. The model does not need them to "
              "answer, and the platform wants prompts and completions in its traces, which it cannot keep while they hold "
              "patient data. Every agent calls the models through the gateway, so the gateway is the one place where one "
              "control covers all of them. The core fact: the model and the logs see <code>[[PERSON_1]]</code>; only the app "
              "sees the name.",
            d="<b>Detection</b>: Azure AI Language PII detection on the existing Foundry account, through the same private "
              "endpoint, with APIM's managed identity (Cognitive Services User, already held for content safety: no new role); "
              "domain <code>none</code>, explicit categories (" + E(", ".join(PII["default_categories"])) + "; Age and Date "
              "opt-in), confidence at least " + PII["confidence"] + ", logging opted out; a pattern finds the number after "
              "“MRN”. <b>Masking</b>: each distinct value becomes " + tm("Placeholder", "a placeholder") + " "
              "<code>[[LABEL_n]]</code>, longest first, whole words only, inside the message text only (as JSON, never the raw "
              "body); the map stays in the request's variable; a system message tells the model to keep placeholders. "
              "<b>Logging</b>: the masked prompt, and the completion before restoring, through the <code>trace</code> policy "
              "(source <code>aiplz-content</code>), at most " + PII["log_max"] + "; <code>body_bytes</code> stays 0; "
              "<code>GatewayLlmLogs</code> off. <b>Restore</b>: placeholders in <code>choices[].message.content</code> of a 200 "
              "chat answer. <b>Per app</b>: the " + tm("Data classification", "data classification") + " in "
              "<code>data_protection</code> decides the mode (" + "; ".join(f"{cls} <code>{dflt}</code>" for cls, _, dflt, _ in PII["classes"])
              + " by default, or another mode the class allows; " + E(PII["detect_rule"]) + "), plus <code>extra_categories</code> "
              "and <code>log_content</code>. Controls follow the data, as the Cloud Adoption Framework asks; AI Citadel's access "
              "contracts make masking an opt-in per use case, here protection is the default. The classification is in the "
              "traces and the PII metric. <b>Fail closed</b>: 503 "
              "<code>pii_check_unavailable</code>, 413 <code>pii_check_too_large</code>, and 400 "
              "<code>streaming_not_supported</code> in anonymize mode. <b>Order</b>: the token limit stays in each app's "
              "fragment, so it runs just before the PII step; it counts the model's reported usage, which is the masked request.",
            g="One control for every agent; workload teams declare what their data is, not an implementation; prompts and completions become "
              "visible to Security and platform engineers without patient data; " + tl("T11") + " proves both halves.",
            b="One Language call per chat or embeddings request (cost and latency), and a Language outage stops model traffic for "
              "apps that have detection on. A highly_confidential app sends patient data to the model unmasked by default, and on "
              "the lab's Global chat deployment that is only warned about (a lab compromise). "
              "Streaming is refused in anonymize mode; about 25,000 characters per call; the model "
              "may reword a placeholder; a value is replaced wherever it appears as a whole word; what the detector misses reaches "
              "the model and the traces; tool-call arguments are neither masked nor restored. Not yet confirmed on a deployment: "
              "Language answers APIM over the private endpoint, the api-version accepts Age and Date, and the trace output "
              "reaches App Insights on Standard v2.",
            p="Azure Health Data Services de-identification (HIPAA Safe Harbor's 18 identifiers, surrogates that keep clinical "
              "meaning) in place of the Language call once real patient data is in scope. Rejected: masking in each app, "
              "Presidio (a service to host), the Foundry PII guardrail (output only; it can annotate or block, not mask and restore).",
            r=[pg("11", "11 · step by step", "privacy"), pg("05"), pg("08"), pg("10"), ad(18), ad(37), ad(40), ad(49), tl("T11"),
               tm("PII"), tm("PHI"), tm("Restore"), tm("Data classification")]),
        49: dict(
            c="The platform wants to see what agents do: which agent called which model, how long each step took, what was "
              "asked and what came back. Without a contract each app decides for itself whether to send telemetry, and in a "
              "hospital no prompt or completion may be kept while it holds patient data. The gateway masks it (" + ad(48)
              + "), so a masked copy can be kept.",
            d="<b>The template owns the " + tm("Telemetry contract", "telemetry contract") + "</b>: "
              "<code>modules/agent-landing-zone</code> takes the platform App Insights (required), grants the app identity "
              "Monitoring Metrics Publisher on it (App Insights keeps local authentication off) and outputs "
              "<code>telemetry_env</code>: <code>APPLICATIONINSIGHTS_CONNECTION_STRING</code>, "
              "<code>ENABLE_INSTRUMENTATION=true</code>, <code>ENABLE_SENSITIVE_DATA=false</code>, "
              "<code>OTEL_RESOURCE_ATTRIBUTES</code>. Agent repositories pass it to every container and write no telemetry "
              "variable by hand; <code>OTEL_SERVICE_NAME</code> stays with each container. <b>Content only from the gateway, "
              "masked</b>: the app keeps message content off in its spans (its code forces it off). <b>One transaction</b>: the "
              "app's HTTP client sends a W3C " + tm("Trace context", "traceparent") + ", the gateway correlates with W3C. <b>No "
              "LLM message logging</b>: <code>GatewayLogs</code> only. <b>Who reads it</b>: App Insights is workspace-based, so "
              "everything lands in " + c(d["law"].replace("-dev-", "-<env>-")) + ", 30 days; Security and platform engineers "
              "can query it; FinOps, gateway operators and workload teams have no read on the monitoring resource group.",
            g="A new agent landing zone is traced from its first deployment, and nobody can forget it; Security and platform "
              "engineers see prompts and answers, masked, next to latency, errors and token metrics.",
            b="Each chat call adds two traces of up to 30,000 characters to ingestion (billed per GB; a busy agent sets "
              "<code>log_content: false</code>); what the detector misses reaches the traces; pipeline identities with Reader "
              "on the monitoring resource group or the subscription can technically query the traces (they run reviewed "
              "pipeline code only).",
            p="Content traces in a dedicated table or workspace with table-level RBAC (Security only), pipeline identities with "
              "custom roles that read App Insights' properties but cannot query data, ingestion and query through AMPLS, and "
              "data collection rules that drop or sample content traces per app.",
            r=[pg("07"), pg("10", "10 · masked traces", "traces"), pg("13"), ad(30), ad(31), ad(40), ad(48), tl("T11"),
               tm("Content trace")]),
        50: dict(
            c="Foundry Agent Service runs " + tm("prompt agent", "prompt agents") + " for a team, with no container to build. They "
              "can use models behind our gateway as " + tm("connected model", "connected models") + ", but the runtime calls the "
              "gateway from Microsoft's " + tm("managed agent inference plane") + ", not from any VNet of ours, and Microsoft's "
              "tested sample uses a gateway with public access; a gateway reachable only through a private endpoint is not "
              "documented to work. Prompt agents are a requirement in dev and prod, and the Foundry runtime is a standard way to "
              "run agents on this platform. New Microsoft Foundry only: a " + tm("Foundry resource") + ", " + tm("Foundry project",
              "Foundry projects") + " and Agent Service v2.",
            d="<code>foundry_agents_enabled</code> (dev and prod) keeps the gateway's public access next to its private endpoint. "
              "A second API from the same template, <code>azure-openai-foundry</code> at <code>/foundry/openai</code>, admits "
              "onboarding files of kind <code>foundry-project</code> (no network block; the project identity's object ID) by "
              "identity (and, since the amendment below, by its gateway key too); <code>/openai</code> first proves a call private (the private endpoint or the environment's "
              "block) and answers 403 <code>private_access_only</code> otherwise. Both run the same pipeline; tool results and "
              "tool-call arguments are masked and restored for every app. The landing zone template's optional Foundry agents ("
              + ad(52) + "): one Foundry resource per landing zone, created with the workload's first agent of kind "
              "<code>foundry</code>, and a project per Foundry agent with no model deployments and a " + tm("project connection")
              + " (ApiManagement, the project's managed identity for "
              "<code>api://app-aigw-&lt;env&gt;</code>, deployment in the path, static models), no App Insights connection; "
              + tm("Basic / standard setup", "basic or standard setup") + " (standard: Cosmos DB, Storage and AI Search in the "
              "landing zone as the projects' " + tm("capability settings") + ", shared by the landing zone's projects). "
              "<b>Amended by " + ad(53) + ":</b> the Foundry entrance is no longer identity-only. A call also needs the "
              "project's own " + tm("gateway key") + ", bound to the project's identity. The project's connection is now "
              "created by its onboarding state in aiplz-gateway-config, with the key as a custom <code>api-key</code> header "
              "in a write-only body, and rewritten when the key rotates; a <code>foundry-project</code> file names its "
              "<code>landing_zone</code> and exactly one caller, the project. Without a key, the internet gets 401 "
              "<code>subscription_key_missing</code> from both entrances.",
            g="Prompt agents get the registry, limits, masking and masked traces of every other caller; the private path keeps "
              "its network boundary (" + tl("T2") + "); " + tl("T12") + " proves the Foundry path end to end.",
            b="The one rule has a named exception: the Foundry entrance crosses the internet, guarded by Entra ID, the gateway "
              "key, the caller registry and the onboarding kind; no WAF or DDoS layer in the lab (about $300 a month or more); the basic setup "
              "keeps agent state in Microsoft-managed storage for 60 days; connecting App Insights to a project would record "
              "message content in clear text. Not yet confirmed on a deployment: the custom token audience, non-streaming "
              "calls, the private-source rule's signals, the connection's <code>api-key</code> header reaching the gateway.",
            p="The standard setup with private networking for confidential and highly_confidential agents; Application Gateway WAF "
              "v2 or Front Door Premium in front of the Foundry entrance; Foundry tracing only into a protected AppGenAIContent "
              "table.",
            r=[pg("05"), pg("07", "07 · Foundry agents", "foundry"), pg("11"), pg("12", "12 · add a Foundry agent", "foundry"),
               ad(7), ad(35), ad(36), ad(48), ad(52), ad(53), tl("T2"), tl("T12"), tm("Foundry entrance")]),
        51: dict(
            c="Token metrics (" + ad(17) + ") are a meter: aggregated per minute, kept 30 days, unable to say which call a "
              "number came from. Enough for showback, not for chargeback: a hospital that charges departments needs one "
              "durable record per call, kept for the financial year. AI Citadel sends a usage event per request from APIM to "
              "Event Hubs and on to Cosmos DB. The lab already has a central workspace that can hold it.",
            d="Optional and off by default: <code>usage_pipeline_enabled</code> per environment, in the platform's network, "
              "monitoring and gateway tfvars and gateway-config's apis and onboarding tfvars (CI keeps them equal). The gateway "
              "sends one " + tm("Usage event", "usage event") + " per authenticated call, on both entrances, through the "
              "platform's logger <code>usage-eventhub-logger</code> (its system identity) to a private " + tm("Event Hub")
              + " (Standard, 1 TU: Basic has no private endpoint; local auth off, public access off). A Flex Consumption "
              "function in <code>snet-func</code> reads it with its own identity and writes <code>AiplzUsage_CL</code> in the "
              "central workspace through the Logs Ingestion API, 365 days. Not Azure Monitor's own Event Hubs ingestion: it is "
              "in preview, needs a commitment tier (100 GB a day) or a dedicated cluster, and reaches a namespace without "
              "public access only through a trusted-services exception that does not name it. Counts and metadata only: the "
              "gateway never reads the request body, and the function keeps only the schema's fields and replaces anything that "
              "looks like text. The workbook gets a <i>Per-request usage</i> tab.",
            g="One row per call for charging and disputes, next to the token metrics; refusals and errors counted by code "
              "per app; " + tl("T13") + " proves a call's row and that no text reached it.",
            b="About $30 a month per environment while on (Event Hubs $21.90, its private endpoint $7.30) plus ingestion; two "
              "token numbers (metrics and ledger) that reports must not add; a streamed answer carries the token limit's "
              "estimate. Lab compromises: the function and its DCE use public Azure Monitor and Entra endpoints, its storage "
              "a service endpoint, its deployment site public with Entra sign-in. Not yet confirmed on a deployment: the "
              "gateway's logger leaving through its outbound subnet, the ports it uses, Flex Consumption in East US 2.",
            p="AI Citadel's Logic App Standard and Cosmos DB with Fabric or Power BI downstream; or this ledger with AMPLS, "
              "a firewall for <code>snet-func</code>, private endpoints for the function's storage and site, and retention "
              "set by the finance policy.",
            r=[pg("10", "10 · the ledger", "usage"), pg("12", "12 · switch it on", "usage"), pg("13"), ad(17), ad(40), ad(48),
               ad(49), tl("T13"), tm("Usage ledger"), tm("Event Hub")]),
        52: dict(
            c="A landing zone per agent would give every agent its own VNet, peering, DNS link, Container Apps environment, "
              "workspace, Azure DevOps project and, for Foundry agents, its own Foundry resource. A hospital department rarely "
              "runs one agent: HR wants a leave planner, a policy assistant and a rota helper, built by the same team, on the "
              "same data, under the same approvals. One landing zone each multiplies networks, projects and pipelines without "
              "isolating anything that matters. The Cloud Adoption Framework gives each workload one workload landing zone and "
              "places agent resources there; its shared application portfolio lets one owner host several small applications in "
              "one landing zone, never teams of different departments; Foundry plans one resource per workload and many agents "
              "per project.",
            d="A landing zone belongs to an " + tm("agent workload") + ": one owner, one data and compliance scope, one "
              "lifecycle, like a ward with one ward manager and several staff, each with their own badge. One "
              "<code>agent_workloads</code> entry (key = workload code, 2–6 characters) vends the project, the repository and its "
              "pipelines (" + tm("workload vending") + ", " + ad(47) + "). The repository holds <code>agents/&lt;name&gt;/</code> "
              "per container agent and the template's <code>agents</code> map (kind <code>container</code> or "
              "<code>foundry</code>, a 2–8 character code). Once per landing zone: the VNet, subnets, NSGs, the workspace, the "
              "Container Apps environment, the probe identity and, with a Foundry agent, one Foundry resource. Per agent: a "
              "container agent's identity, app and smoke job, or a Foundry agent's project. Names add the agent code ("
              + c("ca-agent-sta-asst-<env>") + ", " + c("id-agent-sta-asst-<env>-eus2") + ", " + c("proj-agent-sta-fdry-<env>")
              + "); workload and agent codes hold 11 characters together, and <code>probe</code> is reserved. In "
              "aiplz-gateway-config one " + tm("landing-zone attachment") + " per landing zone ("
              + c("onboarding/<env>/landing-zones/<workload>.yaml") + ", its own state) creates the peerings and the DNS link "
              "once; each agent's file names its <code>landing_zone</code> and holds its callers, models, limits and data "
              "protection (" + ad(37) + "). <b>Never in one landing zone</b>: different owners; PHI with non-PHI (the "
              + tm("PHI boundary") + ": <code>data_boundary</code> <code>phi</code> or <code>non-phi</code>, "
              "<code>highly_confidential</code> only on the phi side, refused by the workload's Terraform, the onboarding CI and "
              "the attachment's Terraform); internet-facing with internal agents.",
            g="The address plan and the platform team's work grow with workloads, not with agents; a new agent of a workload is "
              "a reviewed change in its repository plus one onboarding file, with no bootstrap run and no new peering; the "
              "gateway still sees every agent as a separate caller, with its own identity, allow-list, limits, data protection, "
              "token metrics and usage events.",
            b="A shared blast radius inside a workload: its agents share the VNet, the Container Apps environment, the "
              "workspace, one Terraform state and pipeline and the apply identity, so a broken apply or a noisy agent affects its "
              "siblings; the boundaries keep that inside one owner and one data scope. The pipelines' agent list is compile-time "
              "YAML, kept in step with the map and the folders by <code>tests/test_workload.py</code>. Names grow by an agent code.",
            p="A subscription per workload landing zone (true subscription vending) with its owner and data scope recorded on it, "
              "Azure Policy by data boundary (PHI landing zones in their own management group), per-agent cost from the "
              "<code>agent</code> tag and the gateway's token metrics, and a workload whose agents need different approvers "
              "split in two.",
            r=[pg("02"), pg("07"), pg("08"), pg("12", "12 · add an agent", "add-agent"), ad(15), ad(19), ad(31), ad(37),
               ad(47), ad(48), ad(49), ad(50), tm("Agent workload"), tm("Landing-zone attachment"), tm("PHI boundary"),
               tm("Workload vending")]),
        53: dict(
            c="Until this decision the gateway let a caller in on one credential: an Entra token for "
              + c("api://app-aigw-<env>") + " whose object ID is in the caller registry (" + ad(8) + "). That is strong, but it "
              "is one lock. AI Citadel's access contracts add a second one on every API (one APIM product and subscription per "
              "consumer, keys kept out of Terraform state); the lab adopts them while keeping identity as the real test. Microsoft says plainly that a subscription key on its own is not strong authentication: it says which "
              "product a call is for, not who is calling.",
            d="<b>Two credentials, one caller.</b> The token is the staff badge (who you are); the key is the door code "
              "(which door is yours); the guard opens only when both are valid and belong to the same person. Both entrances "
              "require a key, header or query parameter <code>api-key</code>. APIM checks it before any policy: none → 401 "
              "<code>subscription_key_missing</code>, a wrong, rotated or other entrance's key → 401 "
              "<code>subscription_key_invalid</code>. Then the usual checks run, and the app's fragment adds the "
              + tm("key binding") + ": the key's subscription must be the app's own, else 403 <code>subscription_mismatch</code>. "
              "The key is removed before the call goes to a model. Each onboarded agent's state creates its "
              + tm("APIM product") + " and subscription <code>aiplz-&lt;app&gt;</code>, linked to the API of its kind only; "
              "the built-in all-access subscription is suspended. The key changes every 60 days, or at once when the "
              "onboarding file raises <code>key_generation</code> (" + pg("12", "12 · Rotate a gateway key", "rotate-key")
              + "). It is delivered without Terraform state: to the secret <code>aiplz-gateway-key-&lt;app&gt;</code> in the "
              "landing zone's private " + tm("Key Vault") + " (one per landing zone, " + c(d["key_vault"]) + " in dev), "
              "written over the management plane, readable by the agent's identity only; or to a Foundry project's "
              "connection. The agent reads it at run time and reads it again after one refused call.",
            g="A leaked key alone opens nothing: the token and the binding still apply. Each agent has its own door; a key "
              "never lends its rights to another identity (" + tl("T4") + "), and a token without a key is refused ("
              + tl("T14") + "). No key in Terraform state, plans, outputs, pipeline logs, App Insights or the usage ledger; "
              "rotation needs no restart.",
            b="A secret per container agent now exists and must rotate: between a regeneration and the agent's next call "
              "there is one refused call and a retry. Onboarding order matters a little more: the landing zone and its vault "
              "before the agent's file. A Key Vault per landing zone costs one more private endpoint (≈ $0.24 a day per "
              "environment). An offboarded agent's secret stays until it expires (the management plane can't delete it), "
              "though it opens nothing. Not yet confirmed on a deployment: key refusals "
              "reaching the error section, the management-plane write to a private vault, the Foundry connection's header.",
            p="The same model with the rotation clock at 60 days or less and validity at 90 days or less; alerts per caller "
              "on 401 <code>subscription_key_invalid</code> and 403 <code>subscription_mismatch</code>; secrets written by "
              "in-VNet build agents over the private data plane; purge protection always on.",
            r=[pg("05"), pg("06"), pg("08"), pg("12", "12 · Rotate a gateway key", "rotate-key"), pg("13"), ad(8), ad(31), ad(37),
               ad(38), ad(40), ad(42), ad(50), tl("T2"), tl("T3"), tl("T4"), tl("T14"), tm("Gateway key"), tm("Subscription key"),
               tm("APIM product"), tm("Key binding"), tm("Key Vault")]),
        54: dict(
            c="The gateway-config and agent pipelines took aiplz-platform's shared templates at the tag " + c("v1.0.0") + ". "
              "Their prod apply connections carry a branch check (" + ad(28) + "), and Microsoft's check verifies <i>every</i> "
              "repository a run uses, not only the run's own. A branch counts as protected when a branch policy applies to it; a "
              "tag never can. So " + c("agent-staff-assistant-down") + " failed in prod on 15 and 16 Dec with <i>Branch "
              "protection check failed</i>; the check's log showed the agent repository's " + c("main") + " protected and "
              "aiplz-platform at " + c("refs/tags/v1.0.0") + " not. Every prod apply of gateway-config and the agents would "
              "have failed the same way. Dev was never affected: only prod connections carry the check.",
            d="<b>A guard who checks the badge of everyone in the car, not only the driver's.</b> The templates rode in on a "
              "tag, and a tag can't wear a badge. So they now ride on a protected branch: aiplz-platform's "
              + c("release/v1") + ", cut from main (the templates were unchanged since " + c("v1.0.0") + "). Every policy "
              "main has (reviewer, resolved comments, CI build, owner group, Security on network paths) also covers "
              + c("refs/heads/release*") + " in aiplz-platform, so a change reaches it only through a reviewed pull request. "
              "The gateway-config and agent pipelines take " + c("refs/heads/release/v1") + "; their prod connections accept "
              + c("refs/heads/main,refs/heads/release/*") + ", still verify protection, and still fail on an unknown status. "
              "The platform's own prod connection stays main-only: a platform run from a release branch would deploy old "
              "platform code. The Terraform modules keep the tag: Terraform fetches them inside a job, so the check never "
              "sees them. A breaking template change goes to " + c("release/v2") + ".",
            g="Prod runs of gateway-config and of every agent pass the check without weakening it: nothing unreviewed reaches "
              "prod, the templates included.",
            b="Two release markers: the branch for templates and scripts, the tag for modules. A template fix reaches the "
              "consumers by a pull request into " + c("release/v1") + ". The allowed list can't tell repositories apart, but "
              "a " + c("release/*") + " branch in a consumer's own repository has no policy, so it fails the protection test. "
              "On a running lab the order matters: push the branch, apply the bootstrap that protects it, then merge the "
              "consumers' pipeline changes. Not yet confirmed: the first prod run's check log listing aiplz-platform at "
              + c("refs/heads/release/v1") + " as protected.",
            p="The same model, with the platform team's four-eyes rule on release branches (the author can't approve) and a "
              "release branch per supported major version, kept until no consumer uses it.",
            r=[pg("09"), pg("12", "setup step 2.4", "s2-4"), ad(22), ad(28), ad(47)]),
        46: dict(
            c="The assistant answers from 12 short synthetic policy snippets. It needs the most relevant ones for each question "
              "and a way to cite them. Agent Framework could offer retrieval as a tool the model may call, or the app could "
              "retrieve first and hand the model the result.",
            d="At start-up the app embeds the 12 snippets in <b>one</b> embeddings call through the gateway and keeps the vectors "
              "in memory. Per question: the guard (" + ad(43) + ") → embed the question → rank every snippet by cosine "
              "similarity in plain Python → send the top 3 inside the one user message, each with its ID → one chat call, no "
              "tools. Citations are only the IDs the model wrote that it was actually given.",
            g="Exactly two gateway calls per answer (one embedding, one chat), so tokens are predictable against the app's "
              "5,000 tokens-per-minute limit; the model can't skip retrieval or cite a snippet it wasn't given; no vector "
              "database and nothing extra to secure.",
            b="Doesn't scale to thousands of documents.",
            p="Azure AI Search behind its own private endpoint (the landing zone's reserved snet-pe is there for exactly this), "
              "with document-level security trimming.",
            r=[pg("07"), ad(42), ad(43), tm("Tokens per minute (TPM)")]),
    }


def _adr_card(n, title, status, line, t):
    record = (f'<dt>Record</dt><dd><code>{E(ADR_FILES[n])}</code> (in the code; this card is its summary)</dd>'
              if n in ADR_FILES else "")
    return f"""
<div class="adr-card" id="adr-{n:03d}" data-text="{E(f'adr-{n:03d} {title} {line}'.lower())}">
<h3><span class="id">ADR-{n:03d}</span>{E(title)}</h3>
<div class="meta">{pill("done", status)}</div>
<dl>
<dt>Context</dt><dd>{t["c"]}</dd>
<dt>Decision</dt><dd><b>{E(line)}</b> {t["d"]}</dd>
<dt>Consequences</dt><dd><b>Good:</b> {t["g"]}<br><b>Bad:</b> {t["b"]}</dd>
<dt>Production alternative</dt><dd>{t["p"]}</dd>
<dt>Related</dt><dd>{" · ".join(t["r"])}</dd>
{record}
</dl>
</div>"""


ADR_FILTER_JS = r"""
(function () {
  var q = document.getElementById("adr-q"), count = document.getElementById("adr-count");
  if (!q) return;
  var rows = Array.prototype.slice.call(document.querySelectorAll("#adr-table tr[data-text]"));
  function filter() {
    var t = (q.value || "").trim().toLowerCase(), shown = 0;
    rows.forEach(function (r) { var hit = !t || r.dataset.text.indexOf(t) >= 0; r.hidden = !hit; if (hit) shown++; });
    count.textContent = t ? shown + " of " + rows.length + " decisions match" : rows.length + " decisions";
  }
  q.addEventListener("input", filter);
  q.addEventListener("keydown", function (e) { if (e.key === "Escape") { q.value = ""; filter(); } });
  filter();
})();
"""


def p15():
    text = _adr_text()
    missing = {a[0] for a in ADRS} - set(text)
    assert not missing, f"ADR text missing for {sorted(missing)}"
    grouped = [n for a in AREAS for n in a[3]]
    assert sorted(grouped) == sorted(a[0] for a in ADRS), "every ADR must be in exactly one area"
    by_n = {a[0]: a for a in ADRS}
    area_of = {n: (a[0], a[1]) for a in AREAS for n in a[3]}
    rows = "".join(
        f'<tr data-text="{E(f"adr-{n:03d} {title} {area_of[n][1]} {line}".lower())}"><td>{ad(n)}</td><td>{E(title)}</td>'
        f'<td><a href="#{area_of[n][0]}">{E(area_of[n][1])}</a></td><td>{E(line)}</td></tr>'
        for n, title, status, line in ADRS)
    summary = f"""
<p class="lead">Every decision behind the lab, one card each: the context, what was decided, what it costs, and what a
hospital would do instead. The map above places each decision in the part of the architecture it shapes; the table
below lists them all.</p>
<div class="search" style="padding:4px 0 0"><input id="adr-q" type="search" placeholder="Filter the decisions — try “DNS”, “approval”, “token”"
aria-label="Filter the decisions"><span class="hint" id="adr-count" aria-live="polite"></span></div>
<table class="t" id="adr-table"><tr><th>ADR</th><th>Title</th><th>Area</th><th>In one line</th></tr>{rows}</table>
<p>ADR-028 to ADR-053 are also recorded next to the code they shape, in each repository's <code>docs/adr/</code>; their
cards name the file under <b>Record</b>. A change to a decision is a new or amended ADR, and the guide is regenerated. An
amended decision says so in its line above and on its card: {ad(53)}, for example, amends {ad(8)}, {ad(31)}, {ad(37)},
{ad(38)}, {ad(40)}, {ad(42)} and {ad(50)}.</p>
"""
    sections = [("all", "All decisions", summary)]
    for i, (aid, title, _icon, ns, *_rest) in enumerate(AREAS):
        body = f"<p>{E(AREA_TEXT[aid])}</p>" + "".join(_adr_card(n, *by_n[n][1:], text[n]) for n in ns)
        if i == len(AREAS) - 1:
            body += talk("An ADR is the answer to “why did you build it like that?”: context, decision, consequences. "
                         "Bring the production alternative too: it shows you know where the lab stops.",
                         "Proposed, then Accepted, is a design review in miniature: the engineer proposes, the owner of the "
                         "risk accepts. In a hospital that owner is often Security or the architecture board.",
                         "Decisions taken while writing code are normal: record them as they happen, next to the code "
                         "they shape, and get them accepted with the change.")
            body += nxt("16", "every value, the glossary and the sources.")
        sections.append((aid, title, body))
    notes = f"""<p>Each box is a part of the architecture; each row in it is one decision. Hover a row for the decision in one
line; the walkthrough goes area by area and each step opens that area's cards below.</p>
<ul><li>Blue: the request path the decisions shape (app → hub → gateway → models).</li>
<li>Teal: identity; grey: delivery and on/off; amber: token metrics.</li>
<li>All {len(ADRS)} decisions have the status <b>Accepted</b>.</li></ul>
<p><b>Next:</b> {pg("16")} — every value, the glossary and the sources.</p>"""
    return page(
        "15-decisions.html", "Decisions (ADRs)",
        "Every architecture decision of the lab on one map, area by area, then as records: context, decision, consequences, "
        "the production alternative, and links to the pages it shapes.",
        hero_decision_map(), _area_steps(), boxes=(), flows=("data", "id", "mgmt", "log"), notes=notes,
        sections=sections, labels=[""] + [str(i + 1) for i in range(len(AREAS))], toc_title="Decisions",
        script=ADR_FILTER_JS,
        learn=["Why the lab is built the way it is, decision by decision, grouped by the part of the architecture each shapes.",
               "What each decision costs (the bad consequences), and what a hospital would do instead.",
               "Where ADR-028 to ADR-053 are recorded in the code.",
               "How to explain each choice in an interview."],
        sources="Sources: data.py (ADRS, RES, NET, SHARED, QUOTA); the ADR records in aiplz-platform, aiplz-gateway-config and "
                "agent-staff-assistant (docs/adr/, ADR-028–053); the reference repositories on page 16.")


# ================================================================================================ page 16 — reference
def _gen(name):
    """A per-environment name pattern from the dev value: rg-aiplz-net-dev-eus2 → rg-aiplz-net-<env>-eus2."""
    return name.replace("-dev-", "-<env>-").replace("-dev", "-<env>")


def _env_values():
    def models(env):
        return "<br>".join(f"{c(m)} · {E(t)} · {cap}K TPM · {E(use)}" for m, t, cap, use in RES[env]["models"])
    keys = [
        ("Network resource group", lambda e: c(RES[e]["rg_net"]) + "<br><span style='font-size:11px'>tag lab-state (up | down)</span>"),
        ("Monitoring resource group", lambda e: c(RES[e]["rg_mon"])),
        ("AI resource group", lambda e: c(RES[e]["rg_ai"])),
        ("Gateway resource group", lambda e: c(RES[e]["rg_gw"])),
        ("API Management", lambda e: c(RES[e]["apim"])),
        ("Tier", lambda e: E(RES[e]["apim_sku"])),
        ("Network mode", lambda e: E(RES[e]["apim_mode"])),
        ("Gateway hostname", lambda e: c(RES[e]["apim_host"])),
        ("Creation time", lambda e: E(RES[e]["apim_create"])),
        ("Gateway cost", lambda e: E(RES[e]["apim_cost"])),
        ("Foundry account", lambda e: c(RES[e]["foundry"])),
        ("Model deployments", models),
        ("Log Analytics workspace (platform)", lambda e: c(RES[e]["law"])),
        ("Application Insights", lambda e: c(RES[e]["appi"])),
        ("Gateway audience (Entra app)", lambda e: c(RES[e]["entra_app"]) + " · " + c("api://" + RES[e]["entra_app"])),
        ("Private endpoints", lambda e: ", ".join(c(x) for x in RES[e]["pe"])),
        ("App resource group", lambda e: c(NET[e]["app"]["rg"])),
        ("Container Apps environment", lambda e: c(RES[e]["aca_env"]) + "<br><span style='font-size:11px'>infrastructure: "
                                                 + c(RES[e]["cae_infra_rg"]) + "</span>"),
        ("App", lambda e: c(RES[e]["app"])),
        ("Smoke-test job", lambda e: c(RES[e]["test_job"])),
        ("App identity", lambda e: c(RES[e]["app_identity"])),
        ("Probe identity (never onboarded)", lambda e: c(RES[e]["probe_identity"])),
        ("Log Analytics workspace (app)", lambda e: c(RES[e]["app_law"]) + f" ({ad(31)})"),
        ("Key Vault (landing zone)", lambda e: c(RES[e]["key_vault"]) + "<br><span style='font-size:11px'>private endpoint "
                                               + c(RES[e]["key_vault_pe"]) + " · public access off · purge protection</span>"),
        ("Staff assistant's gateway key", lambda e: "product and subscription " + c(KEY_PRODUCT) + " · secret " + c(KEY_SECRET)
                                                    + f" · rotated every 60 days ({ad(53)})"),
        ("Uptime", lambda e: E(RES[e]["uptime"])),
        ("Cost", lambda e: E(RES[e]["cost_day"])),
    ]
    return table(["", '<span class="pill lab">dev</span>', '<span class="pill prod">prod</span>'],
                 [(f"<b>{k}</b>", f("dev"), f("prod")) for k, f in keys])


def _net_values():
    rows = []
    for env in ("dev", "prod"):
        n = NET[env]
        for role in ("hub", "app"):
            v = n[role]
            subs = "<br>".join(
                (f"{c(s)} {c(cidr)} · free" if s.startswith("(") else f"{c(s)} {c(cidr)} · {usable(cidr)} usable") + f" — {E(note)}"
                for s, cidr, note in v["subnets"])
            rows.append((f"<b>{env}</b>", "AI hub" if role == "hub" else "app (staff assistant)", c(v["vnet"]) + "<br>" + c(v["rg"]),
                         c(v["cidr"]) + f"<br><span style='font-size:11px'>{E(span(v['cidr']))}</span>", subs))
        rows.append((f"<b>{env}</b>", "next app", "—", c(n["next_app"]), "free"))
    blocks = f"Supernet {c(SUPERNET)} · dev {c(NET['dev']['block'])} · prod {c(NET['prod']['block'])} ({ad(19)})"
    dns = table(["Env", "Zone", "Linked to", "Records"],
                [(f"<b>{env}</b>", c(z), E(link), E(rec)) for env in ("dev", "prod") for z, link, rec, _ in DNS[env]])
    nsg = table(["NSG", "Dir", "Priority", "Source → destination", "Port", "Action", "Why"],
                [(c(n), E(d_), E(str(pr)), E(sd), E(port), E(act), E(why)) for n, d_, pr, sd, port, act, why in NSG])
    asg = table(["Application security group", "Members"], [(c(n), E(m)) for n, m in ASGS])
    return (f"<p>{blocks}. The diagram: {pg('04')}. Private DNS zones live in {c(_gen(RES['dev']['rg_net']))}.</p>"
            + table(["Env", "VNet", "Name · resource group", "Address space", "Subnets"], rows)
            + "<h3>Private DNS zones</h3>" + dns
            + "<h3>Network security groups</h3>"
            + "<p>As in the code (<code>modules/network-hub</code> and <code>modules/agent-landing-zone</code> in aiplz-platform); "
              "<code>&lt;env&gt;</code> is dev or prod. Rules not listed are Azure's defaults.</p>" + nsg
            + "<h3>Application security groups</h3>"
            + f"<p>Created by the network stack; the private endpoints join them, so the rules of {c(_gen(NSG[5][0]))} follow "
              f"each endpoint's address, which changes at every <code>lab-up</code> ({tm('Application security group', 'what an ASG is')}).</p>"
            + asg)


def _ids_values():
    rows = [(c(n) if n.startswith("id-") else E(n), c(use) if use.startswith("sc-") else E(use), E(r)) for n, use, r in PIPELINE_IDS]
    rt = [(E(n), E(r), E(why)) for n, r, why in RUNTIME_IDS]
    apps = [(c(n), E(a), E(note)) for n, a, note in ENTRA_APPS]
    return ("<h3>Pipeline identities (×2: dev and prod)</h3>"
            + f"<p>Twelve user-assigned managed identities in {c(SHARED['rg_cicd'])}, created by bootstrap; each is federated "
              f"with its own service connection ({ad(22)}, {ad(30)}).</p>"
            + table(["Identity", "Service connection", "Rights"], rows)
            + "<h3>Runtime identities</h3>" + table(["Identity", "Rights", "Why"], rt)
            + "<h3>Entra app registrations</h3>" + table(["App", "Use", "Notes"], apps))


def r_values():
    tenant = kv([("Tenant", f"{E(TENANT['name'])} · {c(TENANT['domain'])}"), ("Tenant ID", c(TENANT["id"])),
                 ("Licence", E(TENANT["licence"])),
                 ("Subscription", f"{c(SUB['name'])} · {c(SUB['id'])}"), ("Offer", E(SUB["offer"])),
                 ("Region", f"{E(SUB['region'])} · {c(SUB['region_code'])} · short {c(SUB['short'])}")])
    ado = kv([("Organisation", f"{c(ADO['org'])} · <a href='{ADO['url']}'>{E(ADO['url'])}</a>"),
              ("Projects", " · ".join(f"{c(p_['name'])}: {E(p_['team'])}, {E(p_['how'])}" for p_ in ADO["projects"])
               + f" ({ad(47)})"),
              ("Across projects", f"<i>{E(ADO['build_identity'])}</i> is a Reader of {c(ADO['project'])}; the agent's pipelines "
                                  "keep the job scope limited to their project"),
              ("Agents", E(ADO["agents"])), ("Grant", E(ADO["grant"])), ("Fallback", E(ADO["self_hosted"])),
              ("Repositories", ", ".join(c(f"{PROJECT_OF[r]}/{r}") for r in REPO_NAMES)),
              ("Pipelines", " · ".join(f"{c(p_['name'])}: " + ", ".join(c(p) for p, _, _, _ in PIPELINES if PROJECT_OF[p] == p_["name"])
                                       for p_ in ADO["projects"]) + f" ({pg('09')})"),
              ("Environments", ", ".join(f"{c(e)} ({c(PROJECT_OF[e])}){' (approval: ' + E(a) + ')' if a != 'none' else ''}"
                                         for e, a in ADO_ENVS)),
              ("Variable groups", ", ".join(c(v) for v in VAR_GROUPS) + " in each project (non-secret IDs written by bootstrap)")])
    shared = kv([("State resource group", c(SHARED["rg_state"])), ("State account", c(SHARED["state_sa"])),
                 ("State containers", ", ".join(c(x) for x in SHARED["state_containers"])), ("State key", c(SHARED["state_key"])),
                 ("Pipeline identities' resource group", c(SHARED["rg_cicd"])),
                 ("Shared app resource group", c(SHARED["rg_app_shared"])),
                 ("Container registry", f"{c(SHARED['acr'])} · {E(SHARED['acr_sku'])}"),
                 ("Name suffix", c(data.SFX) + " · " + E(SHARED["suffix"])),
                 ("Environment on/off", E(SHARED["lab_state_tag"])),
                 ("Release tag", E(SHARED["release_tag"])),
                 ("Budget", E(SHARED["budget"]))])
    return f"""
<p>Every name and value, as text: the values the code uses (release {RELEASE}). Built on a computer where
<code>lab.py values</code> has run (1.2 on {pg("12")}), these show that developer's own tenant, subscription, organisation,
mailbox and suffix; otherwise the guide's example values. Names
ending in {c(data.SFX)} carry a 5-character suffix derived from the subscription ID, which bootstrap prints (2.2 on
{pg("12")}), because they must be unique across Azure ({ad(20)}, {ad(32)}).</p>
<h3>Tenant and subscription</h3>
{tenant}
<h3>Azure DevOps</h3>
{ado}
<h3>Per environment</h3>
{_env_values()}
<h3>Network</h3>
{_net_values()}
<h3>Shared by both environments</h3>
{shared}
{_ids_values()}
"""


def r_quota():
    return f"""
<p>Model quota of a trial subscription in East US 2 (the commands that show it are in
{pg("12", "12 · Setup guide 1.4", "s1-4")}), and how the lab splits it between environments ({ad(9)}).</p>
{table(["Model", "Deployment type", "Limit", "Lab use"], [(c(m), E(t), E(l), E(u)) for m, t, l, u in QUOTA])}
<p>Accounts: {E(EXPECTED["account_quota"])}.</p>
"""


# not in data.py yet: the key folders of each repository, from its README.
CODE_FOLDERS = {
    "aiplz-platform": [
        ("bootstrap/", "run from your laptop (2.2–2.4, later only to vend or change a workload): resource groups, state, "
                       "registry, 12 identities and their rights (three custom roles, two of them for the gateway keys, "
                       + ad(53) + "), the platform's Azure DevOps project and one per agent workload (" + ad(47) + ", "
                       + ad(52) + ")"),
        ("stacks/", "governance (shared) and, per environment, network, monitoring, identity, ai-services, gateway: one "
                    "state each (" + ad(34) + ")"),
        ("modules/", "naming, network-hub, private-dns, monitoring, usage-pipeline, foundry, deid-service, apim-gateway, "
                     "gateway-entra-app, governance, agent-landing-zone; naming and agent-landing-zone are released to the other repositories by the tag "
                     + c(RELEASE_TAG)),
        ("functions/", "usage-ledger: the optional usage pipeline's function and its ledger schema (" + ad(51) + ")"),
        ("environments/", "<code>&lt;env&gt;/&lt;stack&gt;.tfvars</code> and <code>shared/governance.tfvars</code>: non-secret values only"),
        ("pipelines/", "this repository's CI and CD, lab-up, lab-down and the shared templates every repository uses "
                       "(read across projects by the agent's pipelines)"),
        ("scripts/", "pipeline steps (state tag, Terraform, images, smoke job) and the test scripts for T2, T7 and T9–T13"),
        ("docs/adr/", "ADR-028–036, ADR-047, ADR-049–053"),
    ],
    "aiplz-gateway-config": [
        ("onboarding/", "<code>&lt;env&gt;/landing-zones/&lt;workload&gt;.yaml</code> (one landing-zone file per landing "
                        "zone per environment), <code>&lt;env&gt;/&lt;app&gt;.yaml</code> (one file per agent per environment), "
                        "<code>landing-zone.schema.json</code>, <code>schema.json</code>, <code>examples/</code>"),
        ("stacks/", "landing-zone (one state per landing zone per environment: peerings, DNS links, the Key Vault's DNS "
                    "record), onboarding (one state per agent per environment: its fragment, its product and gateway key, the "
                    "key's delivery, " + ad(53) + ") and apis (one state per environment: the APIs, each product linked to its "
                    "API, the all-access subscription suspended)"),
        ("policies/", "every piece of policy XML: templates and fragments, golden-file tested (" + ad(41) + ")"),
        ("apis/azure-openai/", "the published contract: two operations of Azure OpenAI 2024-10-21 (" + ad(39) + ")"),
        ("modules/", "policy-fragment, apim-backend, apim-api, app-onboarding, landing-zone-attachment"),
        ("environments/", "<code>&lt;env&gt;/apis.tfvars</code>, <code>&lt;env&gt;/landing-zone.tfvars</code>, "
                          "<code>&lt;env&gt;/onboarding.tfvars</code>"),
        ("scripts/", "<code>check_onboarding.py</code> (the CI check) and repository rules"),
        ("pipelines/", "CI, CD and <code>stages/deploy.yml</code> (also used by lab-up and lab-down)"),
        ("docs/adr/", "ADR-037–041, ADR-048"),
    ],
    "agent-staff-assistant": [
        ("agents/", "one folder per container agent (" + ad(52) + "); <code>staff-assistant/</code>: "
                    "<code>staff_assistant/</code> (Python, FastAPI, Agent Framework; <code>gateway.py</code> reads the "
                    "gateway key from Key Vault and adds it to every call), <code>data/policies.yaml</code> (12 "
                    "snippets), <code>smoke/</code> (run in Azure by the job as <code>python -m smoke</code>), "
                    "<code>tests/</code> (pytest, fakes only), the Dockerfile and hash-locked requirements"),
        ("infra/", "the landing zone: the platform template at " + c(RELEASE_TAG) + " (with every role and the telemetry "
                   "contract and the Key Vault), the agents map in <code>agents.tf</code>, each container agent's app and "
                   "smoke job (with <code>GATEWAY_KEY_SECRET_URI</code>); outputs for onboarding"),
        ("tests/", "<code>test_workload.py</code>: the folders, the agents map and the pipelines' agent lists agree"),
        ("pipelines/", "CI, CD, up (started by lab-up's <code>lab_prove_&lt;env&gt;</code>), down (01:30 UTC), "
                       "<code>stages/build.yml</code>, <code>stages/deploy.yml</code> and <code>stages/smoke-test.yml</code>"),
        ("docs/adr/", "ADR-042–046"),
    ],
}


def r_code():
    rows = []
    for r in REPOS:
        folders = "<br>".join(f"{c(f)} {d_}" for f, d_ in CODE_FOLDERS[r["name"]])
        rows.append((c(r["name"]) + "<br><span style='font-size:11px'>" + E(r["persona"]) + " · project " + E(r["project"])
                     + "</span>", folders,
                     "<br>".join(c(p) for p in r["pipelines"]), c(r["state"])))
    checks = table(["Repository", "terraform test", "pytest", "Also checked"],
                   [(c(r), f"{n_tf} runs", f"{n_py} tests", E(note)) for r, n_tf, n_py, note in CODE_CHECKS])
    vers = kv([(E(k), E(v)) for k, v in VERSIONS])
    return f"""
<p>The three repositories in <code>ai-gateway-lab/</code>, release {RELEASE}. Each has a README that says what it creates,
who runs it with which identity, and how to run its checks; what only a deployment can confirm is listed on
{pg("12", "12 · Setup guide", "unconfirmed")}. Setup step 2.4 pushes them to Azure DevOps: the platform's two to
{c(ADO["project"])}, the staff assistant workload's to its own project, {c(AGENT_PRJ)} ({ad(47)}, {ad(52)}).</p>
{table(["Repository", "Key folders", "Pipelines", "State container"], rows)}
<h3>Versions the code pins</h3>
{vers}
<h3>Offline checks (release {RELEASE})</h3>
<p>What <code>make all</code> runs in each repository's folder; nothing contacts Azure, Entra or Azure DevOps.</p>
{checks}
"""


def r_glossary():
    items = sorted(GLOSSARY, key=lambda t: t[0].lower())
    letters = sorted({t[0][0].upper() for t in items})
    body = "".join(f'<dt id="g-{slug(t)}">{E(t)}</dt><dd>{E(dfn)}</dd>' for t, dfn in items)
    return (f"<p>{len(items)} terms used across the guide. Every dashed link on another page jumps to its entry here. "
            f"Starts with: {' · '.join(letters)}.</p>"
            f'<dl class="glossary">{body}</dl>')


def r_refs():
    rows = [(c(r), c(sha), E(dt), E(where), E(use)) for r, sha, dt, where, use in REF_REPOS]
    return f"""
<p>The Microsoft reference repositories behind the design, with the commit each was read at. Pull them again before
changing a decision, so the design follows what Microsoft ships today. “workspace” means a clone next to this lab in
<code>LandingZones/</code>; “read in scratch” means a temporary copy that was read and not kept.</p>
{table(["Repository", "Commit · version", "Commit date", "Where", "Used for"], rows)}
"""


def r_docs():
    return ("<p>The Microsoft Learn pages the design relies on. Read them before changing the matching decision.</p><ul>"
            + "".join(f'<li><a href="{E(u)}" rel="noopener">{E(t)}</a></li>' for t, u in DOCS) + "</ul>")


def r_folders():
    entries = [
        ("├── setup.sh", "clones the reference repositories, asks for your values, builds this guide"),
        ("├── ai-gateway-lab/", "this lab"),
        ("│   ├── lab.py", "your values (~/.aiplz-lab.env); copies the three repositories into $LAB; publishes back"),
        ("│   ├── lab-guide/", f"this guide: index.html + {len(NAV)} pages (generated, git-ignored)"),
        ("│   │   └── src/", "the generator (Python, standard library only)"),
        (f"│   ├── {REPO_NAMES[0]}/", "repository 1: platform, bootstrap, pipelines (example values)"),
        (f"│   ├── {REPO_NAMES[1]}/", "repository 2: APIs, policies, onboarding (example values)"),
        (f"│   └── {REPO_NAMES[2]}/", f"repository 3: the workload's agents, its landing zone, the smoke tests (project {AGENT_PRJ})"),
        ("├── tools/check_public.py", "the privacy check run before every push to the public repository"),
        ("├── Enterprise-Scale/", "reference repository (setup.sh clones it)"),
        ("├── terraform-ai-gateway-landing-zone/", "reference repository (AI Citadel)"),
        ("└── agent-landing-zone/", "reference repository"),
    ]
    width = max(len(p) for p, _ in entries) + 1
    tree = "LandingZones/   the public repository, cloned\n" + "\n".join(f"{p.ljust(width)}{note}" for p, note in entries)
    mine = [(f"├── {REPO_NAMES[0]}/", f"pushed to {ADO['project']}"), (f"├── {REPO_NAMES[1]}/", f"pushed to {ADO['project']}"),
            (f"└── {REPO_NAMES[2]}/", f"pushed to {AGENT_PRJ}")]
    w2 = max(len(p) for p, _ in mine) + 1
    copies = "$LAB/   your copies, with your values (lab.py copy, 1.2)\n" + "\n".join(f"{p.ljust(w2)}{n}" for p, n in mine)
    return f"""
<pre>{E(tree)}</pre>
<pre>{E(copies)}</pre>
<p>What is inside each repository: {pg("16", "The code", "code")}. Who owns which: {pg("02")}.</p>
"""


def r_build():
    return f"""
<p>Every page is generated by a small Python program (standard library only) from one data file, so a value changed once
changes on every page, diagram and table ({ad(24)}). The pages are self-contained: CSS and JavaScript are inlined, and they
work offline from the folder.</p>
<p><b>Where it lives:</b> <code>ai-gateway-lab/lab-guide/src/</code>, next to the pages it writes, so anyone with the lab
folder can rebuild the guide. The sources hold example values only; <code>build.py</code> writes each developer's own
from <code>~/.aiplz-lab.env</code> into the pages, which are therefore never committed (git-ignored). <code>BRIEF.md</code> there holds the writing rules for every page.</p>
{table(["File", "Holds"], [
    (c("data.py"), "every value: names, addresses, DNS, rules, pipelines, costs, tests, decisions, glossary, the code's check counts"),
    (c("lib.py"), "drawing primitives, the page templates (hero diagram + walkthrough, long-form sections) and the page order"),
    (c("kit.py"), "building blocks: links, commands with copy buttons, numbered steps with Check lines, tables, callouts"),
    (c("pages_a.py … pages_f.py"), "the pages"),
    (c("index_page.py"), "the home page: one slab per page"),
    (c("assets/diagram.css") + ", " + c("assets/diagram.js"), "styles, icons, the interactive diagrams and the walkthrough "
                                                              "controls (inlined into each page)"),
    (c("build.py"), "writes the pages into <code>ai-gateway-lab/lab-guide/</code>; a walkthrough step that highlights an "
                    "element the diagram does not have stops the build"),
    (c("checks/links.py"), "checks every link and anchor in the built pages"),
    (c("checks/guide.py"), "checks every diagram page's walkthrough and that the guide stays a standard document"),
])}
{cmd(f'''
cd "${{LAB_REPO:?{V}}}/ai-gateway-lab/lab-guide/src"
python3 -B build.py              # every page + the home page, with your values from ~/.aiplz-lab.env (-B: no __pycache__)
python3 -B build.py p12 p15      # only some pages
python3 -B checks/links.py ..    # every internal link and #anchor of the built pages
python3 -B checks/guide.py .. .  # walkthroughs, focus ids, duplicate ids, wording
''', "Terminal · the generator folder")}
"""


REF_FILTER_JS = r"""
(function () {
  var q = document.getElementById("ref-q"), count = document.getElementById("ref-count");
  if (!q) return;
  var rows = Array.prototype.slice.call(document.querySelectorAll("article table.t tr")).filter(function (r) { return !r.querySelector("th"); });
  var terms = Array.prototype.slice.call(document.querySelectorAll("dl.glossary dt"));
  function filter() {
    var t = (q.value || "").trim().toLowerCase(), shown = 0;
    rows.forEach(function (r) { var hit = !t || r.textContent.toLowerCase().indexOf(t) >= 0; r.hidden = !hit; if (hit) shown++; });
    terms.forEach(function (dt) { var dd = dt.nextElementSibling, hit = !t || (dt.textContent + " " + (dd ? dd.textContent : "")).toLowerCase().indexOf(t) >= 0;
      dt.hidden = !hit; if (dd) dd.hidden = !hit; if (hit) shown++; });
    count.textContent = t ? shown + " rows and terms match" : "";
  }
  q.addEventListener("input", filter);
  q.addEventListener("keydown", function (e) { if (e.key === "Escape") { q.value = ""; filter(); } });
})();
"""


def p16():
    sections = [
        ("values", "Values", '<div class="search" style="padding:4px 0 8px"><input id="ref-q" type="search" '
                             'placeholder="Filter every table and the glossary — try “snet-pe”, “prod”, “oid”" '
                             'aria-label="Filter the tables and the glossary"><span class="hint" id="ref-count" '
                             'aria-live="polite"></span></div>' + r_values()),
        ("quota", "Quota", r_quota()),
        ("code", "The code", r_code()),
        ("glossary", "Glossary", r_glossary()),
        ("refs", "Reference repositories", r_refs()),
        ("docs", "Microsoft documentation", r_docs()),
        ("folders", "Folder map", r_folders()),
        ("build", "How this guide is built", r_build() + "<p><b>Next:</b> back to the <a class='xref' href='index.html'>⌂ Lab "
                                                        "guide home</a>, or start the build at "
                                                        + pg("12", "12 · Setup guide", "before") + ".</p>"),
    ]
    return guide_page(
        "16-reference.html", "Reference & glossary",
        "Every value in one place, the code at a glance, the glossary, the reference repositories and documentation, the "
        "folder map and how this guide is generated. The filter narrows every table and the glossary.",
        sections, flows_toolbar=False, script=REF_FILTER_JS,
        learn=["Every name, address and value the code uses, per environment, as text: resource groups, NSGs, identities.",
               "What is in each of the three repositories, which Azure DevOps project holds it, the versions they pin and "
               "what their offline checks run.",
               "What each term in the guide means (the glossary), and where the design comes from.",
               "How the guide is generated and how to rebuild and check it."],
        sources="Sources: data.py (every table on this page); each repository's README (the code).")
