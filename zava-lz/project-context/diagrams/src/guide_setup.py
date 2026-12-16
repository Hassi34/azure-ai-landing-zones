"""Page 14: the setup guide — the first build of the Zava estate, step by step, with the commands.

Sources (keep in step with them): zava-platform/bootstrap/README.md, identity/README.md, platform/README.md,
vending/README.md, pipelines/README.md, docs/runbook-lab-lifecycle.md; zava-ai-platform/pipelines/README.md;
the hand-over notes of the knowledge assistant and the portal. Copy buttons and saved tick boxes: SETUP_JS.
"""
import html

from lib import guide_page

E = html.escape
TENANT = "11111111-1111-4111-8111-111111111111"
SUB_PLATFORM = "22222222-2222-4222-8222-222222222222"
SUB_CANARY = "33333333-3333-4333-8333-333333333333"
REPOS = ["zava-platform", "zava-ai-platform", "zava-ai-gateway-config", "zava-agent-portal",
         "zava-staff-knowledge-assistant"]


ENV_SH = f"""
export LZ="$HOME/LandingZones/zava-lz"
export TENANT_ID={TENANT}
export SUB_PLATFORM={SUB_PLATFORM}
export SUB_CANARY={SUB_CANARY}
export TF_PLUGIN_CACHE_DIR=/tmp/tf-plugin-cache && mkdir -p "$TF_PLUGIN_CACHE_DIR"
echo "LZ=$LZ"; echo "TENANT_ID=$TENANT_ID"   # both must print a value
"""
# Steps whose commands use $LZ / $TENANT_ID / $SUB_PLATFORM: the block is repeated at their top, because variables are
# lost in every new terminal window or tab (a missing TENANT_ID made az login fail with "Tenant 'v2.0' not found").
NEEDS_ENV = {"s0", "s1", "s1b", "s3", "s5", "s7", "s8", "s9", "s10"}

# The PAT goes from the clipboard into this terminal only (never typed, shown or saved), is checked to look like a token,
# and the clipboard is cleared. One line, run on its own: hidden `read` prompts failed in practice (VS Code's terminal runs a
# pasted line by itself, so the user's own Enter arrived as an empty PAT; extra pasted lines were taken as the PAT).
MDP_QUOTA_SH = ('az rest --method get --url "https://management.azure.com/subscriptions/${SUB_CANARY:?set the variables first: see the top of this step}'
                '/providers/Microsoft.DevOpsInfrastructure/locations/eastus2/usages?api-version=2024-04-04-preview" '
                '--query "value[].{family:name.value, used:currentValue, limit:limit}" -o table | awk \'NR<=2 || $3 > 0\'')

PAT_SH = """
printf "Copy the PAT in the browser (copy icon), come back here and press Enter: "; read _; AZDO_PERSONAL_ACCESS_TOKEN="$(pbpaste | tr -d "[:space:]")"; pbcopy </dev/null; if printf %s "$AZDO_PERSONAL_ACCESS_TOKEN" | grep -Eq "^[A-Za-z0-9._~+/=-]{40,}$"; then export AZDO_PERSONAL_ACCESS_TOKEN; echo "PAT received (${#AZDO_PERSONAL_ACCESS_TOKEN} characters). Clipboard cleared."; else unset AZDO_PERSONAL_ACCESS_TOKEN; echo "No PAT in the clipboard: copy the token in the browser, then run this line again."; fi
"""


def env_block():
    return ('<div class="env-note"><b>New terminal?</b> Run this first: the commands below use these variables, '
            'and a new terminal window or tab starts without them.</div>' + cmd(ENV_SH, "Terminal · variables for this step"))


# --------------------------------------------------------------------------------------------- small builders
def chips(where, who, cost, needs=None, time=None):
    out = [f'<span class="chip where"><b>Where</b> {where}</span>', f'<span class="chip who"><b>Who</b> {who}</span>',
           f'<span class="chip cost"><b>Cost</b> {cost}</span>']
    if needs:
        out.append(f'<span class="chip needs"><b>Needs</b> {needs}</span>')
    if time:
        out.append(f'<span class="chip time"><b>Time</b> {time}</span>')
    return f'<div class="chips">{"".join(out)}</div>'


def cmd(code, title="Terminal"):
    return (f'<div class="cmd"><div class="cmd-h"><span>{E(title)}</span><button class="copy" type="button">Copy</button></div>'
            f'<pre><code>{E(code.strip())}</code></pre></div>')


def todo(key, text, detail=""):
    """One tick box (saved in this browser) with its instructions underneath."""
    return (f'<li class="todo"><label><input type="checkbox" data-k="{key}"> <span>{text}</span></label>'
            f'{f"<div class=todo-d>{detail}</div>" if detail else ""}</li>')


def todos(*items):
    return f'<ol class="todos">{"".join(items)}</ol>'


def table(head, rows, cls="t"):
    th = "".join(f"<th>{h}</th>" for h in head)
    tb = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><tr>{th}</tr>{tb}</table>'


def call(text, warn=False):
    return f'<div class="callout{" warn" if warn else ""}">{text}</div>'


def check(*lines):
    return '<div class="done-when"><b>Done when</b><ul>' + "".join(f"<li>{x}</li>" for x in lines) + "</ul></div>"


def path(*parts):
    return " → ".join(f"<b>{p}</b>" if i == len(parts) - 1 else E(p) for i, p in enumerate(parts))


# --------------------------------------------------------------------------------------------- sections
def s_start():
    rows = [
        ("0", '<a href="#s0">Prerequisites</a>', "Azure portal, Entra, dev.azure.com", "you", "none", "—"),
        ("1", '<a href="#s1">Bootstrap</a>', "your terminal", "you (+ Claude)", "cents", "0"),
        ("1b", '<a href="#s1b">Push the code</a>', "your terminal", "you", "none", "1"),
        ("2", '<a href="#s2">Identity</a>', "Azure DevOps: <code>identity</code>", "you approve", "none", "1b"),
        ("3", '<a href="#s3">Platform</a>', "Azure DevOps: <code>platform</code>", "you approve", "<b>≈ $19/day</b> (hub)", "2"),
        ("4", '<a href="#s4">Entra audit logs</a>', "Entra admin center", "you", "tiny", "3"),
        ("5", '<a href="#s5">Vending</a>', "portal + <code>vending</code>", "you approve", "budgets only", "3"),
        ("6", '<a href="#s6">Bootstrap phase 2</a>', "your terminal", "Claude writes, you run", "small", "3"),
        ("7", '<a href="#s7">Identity assignments</a>', "your terminal (admin)", "you", "none", "5"),
        ("8", '<a href="#s8">AI gateway (dev)</a>', "Azure DevOps: <code>gateway</code>", "you", "≈ $10/day", "5, 6, 7"),
        ("9", '<a href="#s9">Knowledge assistant (dev)</a>', "<code>ska-infra</code>, <code>ska-release</code>", "you", "≈ $6.50/day", "8"),
        ("10", '<a href="#s10">Agent portal (dev)</a>', "Azure DevOps: <code>portal</code>", "you", "small", "8"),
        ("11", '<a href="#s11">Prod (optional)</a>', "the same pipelines from <code>main</code>", "you approve", "≈ $40/day more", "10"),
        ("T", '<a href="#down">Teardown</a>', "Azure DevOps", "you", "stops the cost", "same day"),
    ]
    return f"""
<p class="lead">Follow the steps in order. Each one says <b>where</b> you work, <b>who</b> does it, what it <b>costs</b> and what
it <b>needs</b> first. Tick the boxes as you go: your progress is saved in this browser, and the counter in the bar
above shows how far you are.</p>
<div class="setup-progress"><div class="bar-out"><div class="bar-in" id="setup-bar"></div></div>
<span id="setup-count">0 of 0 done</span><button type="button" id="setup-reset">Reset ticks</button></div>
{table(["#", "Step", "Where", "Who", "Cost", "Needs"], rows)}
{call("<b>Cost starts at step 3</b> (the hub firewall and DNS resolver, about $19 a day on the trial credit). Steps 0–2 cost "
      "nothing: do them any day. Start step 3 on a day you can carry on to step 9 and tear down the same evening "
      "(<a href='#down'>Teardown</a>).", warn=True)}
{call("<b>Never put a password, token or key in a file.</b> The Azure DevOps token (PAT) lives only in your terminal "
      "session; pipelines sign in with workload identity federation (no secrets). Files ending in <code>.auto.tfvars</code>, "
      "<code>.backend.hcl</code> and <code>.tfstate</code> are ignored by git.")}
<h3>Set these once in every new terminal</h3>
<p>Every command on this page uses these variables. Terraform's working files go to <code>/tmp</code>, never into OneDrive.</p>
{cmd(f'''
export LZ="$HOME/LandingZones/zava-lz"
export TENANT_ID={TENANT}
export SUB_PLATFORM={SUB_PLATFORM}
export SUB_CANARY={SUB_CANARY}
export TF_PLUGIN_CACHE_DIR=/tmp/tf-plugin-cache && mkdir -p "$TF_PLUGIN_CACHE_DIR"
az login --tenant "$TENANT_ID"
''')}
{call("Your <code>az login</code> also sees 45 subscriptions of another tenant. Always pass <code>--tenant</code> and never select "
      "or change those subscriptions.", warn=True)}
<p>Stuck at any step? Ask Claude: it can read the plan with you, fill in a settings file, or explain an error.</p>
"""


def s0():
    return f"""
{chips("Azure portal, Entra admin center, dev.azure.com", "you", "none", time="about 1 hour")}
<p>Only the things Terraform can't create for itself. Everything else (identities, repositories, service connections,
pipelines) is created by bootstrap in step 1.</p>
{todos(
    todo("s0-ga", "Check you are <b>Global Administrator</b>",
         f"<p>{path('entra.microsoft.com', 'Identity', 'Roles & admins', 'Global Administrator')} → your account is listed. Or:</p>"
         + cmd('az rest --method get --url "https://graph.microsoft.com/v1.0/me/memberOf" --query "value[].displayName" -o tsv')),
    todo("s0-elevate", "Turn on <b>elevate access</b> (temporarily)",
         f"<p>{path('entra.microsoft.com', 'Identity', 'Overview', 'Properties', 'Access management for Azure resources')} → "
         "<b>Yes</b> → Save. Then run <code>az login --tenant \"$TENANT_ID\"</code> again so the new right is in your token.</p>"),
    todo("s0-root", "Make yourself <b>Owner of the Tenant Root Group</b>, then turn elevate access off",
         "<p>Bootstrap creates custom roles and assignments at the top of the management group tree.</p>"
         + cmd('''
ME=$(az ad signed-in-user show --query id -o tsv)
az role assignment create --assignee-object-id "$ME" --assignee-principal-type User \\
  --role Owner --scope "/providers/Microsoft.Management/managementGroups/$TENANT_ID"
''') + "<p>Then set <b>Access management for Azure resources</b> back to <b>No</b> (least privilege). Portal alternative: "
         f"{path('Management groups', 'Tenant Root Group', 'Access control (IAM)', 'Add role assignment', 'Owner')}.</p>"),
    todo("s0-rename", "Rename <b>Azure subscription 1</b> to <code>sub-platform</code>",
         f"<p>{path('portal.azure.com', 'Subscriptions', 'Azure subscription 1', 'Rename')}. Vending finds the hub "
         "subscription by this name, so it matters.</p>"),
    todo("s0-canary", "Create the subscription <code>sub-canary</code>",
         f"<p>{path('Subscriptions', '+ Add', 'billing account / profile', 'plan Microsoft Azure Plan', 'name sub-canary')} → "
         "Review + create. Then note its ID:</p>"
         + cmd('''az account list --refresh --query "[?tenantId=='${TENANT_ID:?set the variables first: see the top of this step}'].{name:name, id:id, state:state}" -o table''')),
    todo("s0-quota", "Prepare the build agents' subscription: <b>sub-canary</b> (register + quota)",
         "<p>The Managed DevOps Pool runs in <code>sub-canary</code> (platform ADR-0126): <code>sub-platform</code> is a free "
         "trial and gets <b>no</b> Managed DevOps Pools quota. The pool needs <b>4 cores</b> of <i>Standard DADSv5 Family</i> in "
         "East US 2 (2 agents × Standard_D2ads_v5). Register the two providers there, then check the pool quota (its own, "
         "not VM quota):</p>"
         + cmd('''
az provider register --namespace Microsoft.DevOpsInfrastructure --subscription "${SUB_CANARY:?set the variables first: see the top of this step}"
az provider register --namespace Microsoft.DevCenter --subscription "${SUB_CANARY:?set the variables first: see the top of this step}"
az provider show --namespace Microsoft.DevOpsInfrastructure --subscription "$SUB_CANARY" --query registrationState -o tsv   # repeat until: Registered
''')
         + cmd(MDP_QUOTA_SH, "Terminal · pool quota in sub-canary")
         + "<p>Or in the portal: <b>Quotas → Managed DevOps Pools →</b> sub-canary, East US 2. DADSv5 below 4: <b>Request "
           "adjustment</b> to 4 (pay-as-you-go is eligible).</p>"),
    todo("s0-ado", "Create the <b>Azure DevOps organization</b> (only the organization)",
         f"<p>{path('dev.azure.com', 'sign in with your Zava account', 'New organization')} → pick a name (you'll need it in "
         f"step 1). Then {path('Organization settings', 'Microsoft Entra')}: it must be connected to the Zava directory. "
         "<b>Don't create a project or repositories</b>: bootstrap does.</p>"),
    todo("s0-pat", "Create a <b>personal access token</b> (PAT), 7 days",
         f"<p>{path('User settings (top right)', 'Personal access tokens', '+ New Token')} → your organization → expiry "
         "<b>7 days</b> → <b>Custom defined</b> scopes:</p>"
         + table(["Scope", "Access"], [("Project and Team", "read, write & manage"), ("Code", "read, write & manage"),
                                       ("Service Connections", "read, query & manage"), ("Environment", "read & manage"),
                                       ("Member Entitlement Management", "read & write"), ("Identity", "read"), ("Graph", "read"),
                                       ("Agent Pools", "read & manage"), ("Build", "read & execute"),
                                       ("Variable Groups", "read, create & manage"), ("Pipeline Resources", "use & manage"),
                                       ("Work Items", "read"), ("Deployment Groups", "read & manage"),
                                       ("Token Administration", "read & manage"), ("Tokens", "read & manage")])
         + "<p>The last four are required by the Azure DevOps Terraform provider (projects, variable groups, group lookups and "
           "membership). Without <b>Work Items</b> the project step fails with <i>401 Unauthorized … ms.vss-work.agile</i>.</p>"
         + "<p>Copy it once and keep it only until step 1 (don't save it in a file).</p>"),
    todo("s0-tools", "Check the tools on your Mac",
         cmd('''
terraform version      # 1.14 or newer (the repos pin 1.16.5)
az version
git --version
brew install --cask git-credential-manager   # once: browser sign-in when git pushes to Azure DevOps
''')),
)}
{check("Global Administrator and Owner on the Tenant Root Group, elevate access off again",
       "<code>sub-platform</code> and <code>sub-canary</code> exist and you have their IDs",
       "An Azure DevOps organization with no project, and a 7-day PAT")}
"""


def s1():
    creates = table(["Area", "What bootstrap creates"], [
        ("State", "<code>rg-tfstate-&lt;layer&gt;-eus2-001</code> + one storage account per layer (bootstrap, identity, platform, vending); Entra auth only"),
        ("Identities", "10 managed identities (plan + apply for identity, platform canary/prod, vending canary/prod), each federated with its service connection"),
        ("Rights", "custom roles at the Tenant Root Group; Owner-like roles on sub-platform and sub-canary; Graph permissions for the identity pipeline"),
        ("Azure DevOps", "project <code>zava</code>, the 5 repositories (empty), 10 service connections, environments with approvals on prod, variable groups, pipelines <code>zava-platform-ci</code>, <code>identity</code>, <code>platform</code>, <code>vending</code>, <code>drift</code>"),
        ("Build agents", "Managed DevOps Pool <code>mdp-devops-eus2-001</code> with its Dev Center and project in <code>rg-devops-pool-eus2-001</code> of <b>sub-canary</b> (billed only while jobs run; platform ADR-0126), and the DevOps spoke VNet in <code>rg-devops-eus2-001</code> of sub-platform (unused until phase 2)"),
    ])
    return f"""
{chips("your terminal", "you; Claude can review the plan with you", "a few cents a day", "step 0", "about 20 minutes")}
{creates}
{todos(
    todo("s1-tfvars", "Fill in the settings file",
         cmd('''
cd "${LZ:?set the variables first: see the top of this step}/zava-platform/bootstrap"
cp bootstrap.tfvars.example bootstrap.auto.tfvars
open -e bootstrap.auto.tfvars   # set subscription_ids.canary and azure_devops_organization_name
''')),
    todo("s1-signin", "Sign in to the platform subscription",
         cmd('''
export TF_DATA_DIR=/tmp/tfdata/bootstrap
az login --tenant "${TENANT_ID:?set the variables first: see the top of this step}"
az account set --subscription "${SUB_PLATFORM:?set the variables first: see the top of this step}"
az account show --query "{subscription:name, tenant:tenantId}" -o table   # must show sub-platform
''') + "<p>If <code>az login</code> lists subscriptions to choose from, pick <b>sub-platform</b>.</p>"),
    todo("s1-pat", "Hand over the PAT (one line, run on its own)",
         cmd(PAT_SH, "Terminal · the PAT, alone")
         + "<p>1. Click <b>Copy</b> on this line and paste it into the terminal: it runs and asks you to copy the PAT. "
           "2. In the browser, copy the token (the copy icon next to it). If that window is closed, open the token in "
           "<b>User settings → Personal access tokens</b> and choose <b>Regenerate</b>: Azure DevOps shows a token only once. "
           "3. Back in the terminal, press <b>Enter</b>. It prints <i>PAT received (… characters). Clipboard cleared.</i> "
           "If it says <i>No PAT in the clipboard</i>, copy the token again and re-run the line. You never paste the PAT "
           "itself anywhere; it lives only in this terminal and is gone when you close it.</p>"),
    todo("s1-plan", "Plan (local state for this first run)",
         cmd('''
cp backend_override.tf.example backend_override.tf
terraform init
terraform plan -out=tfplan
''') + "<p><code>tfplan</code> is a binary file: don't open it in an editor. Read it with these (same terminal):</p>"
         + cmd('''
terraform show -no-color tfplan | grep -E "^  # |^Plan:"                                # one line per resource + the totals
terraform show -no-color tfplan > /tmp/bootstrap-plan.txt && code /tmp/bootstrap-plan.txt   # the full plan, outside OneDrive
''', "Terminal · read the plan")
         + "<p>It should only <b>create</b>: the last line reads <i>Plan: N to add, 0 to change, 0 to destroy</i>. Not sure? Ask Claude to go through it with you.</p>"),
    todo("s1-apply", "Apply", cmd("terraform apply tfplan")
         + "<p><b>The apply stopped with an error?</b> Fix the cause (see <a href='#trouble'>If something goes wrong</a>), then resume "
           "in the <b>same folder</b>: don't copy the settings file or <code>backend_override.tf</code> again: the partial state is in "
           "<code>terraform.tfstate</code>. Run the variables block and the PAT line if it's a new terminal, then:</p>"
         + cmd('''
export TF_DATA_DIR=/tmp/tfdata/bootstrap
terraform init                     # needed whenever the bootstrap code changed since the last init
terraform plan -out=tfplan
terraform show -no-color tfplan | grep -E "tainted|must be replaced|will be destroyed|^Plan:"
''', "Terminal · resume after a failed apply")
         + "<p>Read the summary before applying. <code>azuredevops_project.this is tainted</code>: run "
           "<code>terraform untaint azuredevops_project.this</code> and plan again (keeps the project). Replacing the failed pool "
           "(or moving the Dev Center, project and pool to sub-canary) is expected; any other destroy is not: ask before applying. "
           "Then <code>terraform apply tfplan</code>.</p>"),
    todo("s1-migrate", "Move bootstrap's own state into its storage account",
         "<p>Wait a few minutes after the apply (the blob role assignment needs time), then:</p>"
         + cmd('''
terraform output -raw bootstrap_backend_hcl > bootstrap.backend.hcl
rm backend_override.tf
terraform init -migrate-state -backend-config=bootstrap.backend.hcl
rm terraform.tfstate terraform.tfstate.backup
''')),
    todo("s1-outputs", "Look at the outputs you'll need later",
         cmd('''
terraform output azure_devops      # project, repository URLs
terraform output state_backends    # each layer's state settings
''')),
)}
{check("Azure DevOps shows project <code>zava</code> with 5 empty repositories, service connections and environments",
       "Azure shows the <code>rg-tfstate-*</code> resource groups and the plan/apply identities in <code>sub-platform</code>")}
"""


def s1b():
    loop = "\n".join([
        'ORG=<your-azure-devops-organization>',
        f'for r in {" ".join(REPOS)}; do',
        '  cd "${LZ:?set the variables first: see the top of this step}/$r" || break',
        '  git init -b main',
        '  git add -A',
        '  if git diff --cached --name-only | grep -E \'\\.tfstate|\\.auto\\.tfvars|\\.terraform/|backend\\.hcl|tfplan\'; then',
        '    echo "STOP: a local file is staged in $r"; break',
        '  fi',
        '  git commit -qm "Initial import"',
        '  git remote add origin "https://dev.azure.com/$ORG/zava/_git/$r"',
        '  git push -u origin main',
        'done',
    ])
    return f"""
{chips("your terminal, then Azure DevOps", "you", "none", "step 1")}
{call("<b>A push to <code>main</code> starts the platform pipelines automatically.</b> That's expected: every prod apply waits "
      "for your approval. After this push, <b>approve only <code>identity</code></b> (step 2) and <b>cancel</b> the "
      "<code>platform</code> and <code>vending</code> runs (Pipelines → Runs → the run → Cancel). Don't push <code>develop</code> "
      "yet: on <code>develop</code> the canary layers apply <b>without</b> approval.", warn=True)}
{todos(
    todo("s1b-push", "Push the five folders, <code>main</code> only",
         "<p>The first push opens a browser sign-in (Git Credential Manager). The loop stops if a local-only file is staged.</p>"
         + cmd(loop)),
    todo("s1b-cancel", "Cancel the <code>platform</code> and <code>vending</code> runs the push started",
         f"<p>{path('Azure DevOps', 'Pipelines', 'Runs')}: keep <code>identity</code> (step 2) and <code>zava-platform-ci</code>; "
         "cancel the others. The <code>vending</code> plan would stop on placeholder subscription IDs anyway.</p>"),
    todo("s1b-drift", "Pause the nightly <code>drift</code> pipeline until step 5",
         f"<p>{path('Pipelines', 'drift', '⋯', 'Settings', 'Disabled')}. Until the layers exist, every nightly plan would report them as drift.</p>"),
    todo("s1b-default", "Delete the default repository named <code>zava</code>",
         f"<p>{path('Project settings', 'Repositories', 'zava', '⋯', 'Delete')} (Azure DevOps creates it with the project).</p>"),
    todo("s1b-revoke", "<b>Revoke the PAT</b>", f"<p>{path('User settings', 'Personal access tokens', 'Revoke')}.</p>"),
)}
{check("Each of the 5 repositories in Azure DevOps shows its files on <code>main</code>",
       "Only the <code>identity</code> run is waiting for approval; the PAT is revoked")}
"""


def s2():
    return f"""
{chips("Azure DevOps (pipeline <code>identity</code>)", "you approve", "none", "step 1b", "10 minutes")}
<p>Creates the 10 persona groups and the app registrations <code>app-aigw-dev/prod</code> (the gateway's app roles,
e.g. <code>Model.Invoke</code>) and <code>app-portal-dev/prod</code>. It runs as the pipeline identity so the pipeline owns
what it creates: <b>never apply this layer locally as yourself</b>.</p>
{todos(
    todo("s2-plan", "Open the <code>identity</code> run and read the plan",
         f"<p>{path('Pipelines', 'Runs', 'identity')} → the plan stage's <b>Summary</b> tab. If no run started: "
         f"{path('Pipelines', 'identity', 'Run pipeline', 'branch main', 'Run')}.</p>"),
    todo("s2-approve", "Approve the apply", "<p>The apply stage shows <b>Review</b> → <b>Approve</b>.</p>"),
    todo("s2-check", "Check the groups and apps in Entra",
         f"<p>{path('Entra', 'Groups')}: <code>Platform-Owners</code>, <code>Network-Ops</code>, <code>AI-Platform-Ops</code>, … "
         f"{path('Entra', 'App registrations')}: <code>app-aigw-dev</code>, <code>app-aigw-prod</code>, <code>app-portal-dev</code>, <code>app-portal-prod</code>.</p>"
         "<p>Group members come from <code>identity/environments/prod/identity.tfvars</code>: change them by pull request, not in the portal.</p>"),
    todo("s2-approvers", "Move the prod approvals from you to <code>Platform-Owners</code>",
         f"<p>{path('Project settings', 'Environments', 'identity-prod / platform-prod / vending-prod', 'Approvals and checks', 'Approvals')} → "
         "replace your user with the <code>Platform-Owners</code> group.</p>"),
)}
{check("The groups and the four app registrations exist", "The identity run is green")}
"""


def s3():
    ids = '''
for g in Platform-Owners Platform-Contributors Network-Ops Security-Ops AI-Platform-Ops FinOps-Readers Auditors; do
  printf '  "%s" = "%s"\\n' "$g" "$(az ad group show --group "$g" --query id -o tsv)"
done
'''
    return f"""
{chips("your editor + Azure DevOps (pipeline <code>platform</code>)", "you approve", "<b>≈ $19/day from connectivity</b>", "step 2", "about 1 hour")}
<p>Management groups and policy (canary, then prod), the central log workspace, then the hub network. Policies start in
<code>DoNotEnforce</code>: they report but don't block.</p>
{todos(
    todo("s3-ids", "Fill in the persona group IDs",
         "<p>Print them, then paste the lines into <code>persona_group_object_ids</code> in "
         "<code>platform/environments/canary/governance.tfvars</code>, <code>prod/governance.tfvars</code> and <code>prod/connectivity.tfvars</code>:</p>"
         + cmd(ids)),
    todo("s3-mail", "Set the alert mailboxes",
         "<p><code>alert_email_addresses</code> (prod <code>governance.tfvars</code> and <code>management.tfvars</code>) and "
         "<code>security_contact_email</code> (prod <code>governance.tfvars</code>). Shared mailboxes only.</p>"),
    todo("s3-develop", "Push <code>develop</code>: canary governance applies (no approval)",
         cmd('''
cd "${LZ:?set the variables first: see the top of this step}/zava-platform"
git checkout -b develop
git commit -am "Platform: persona groups and alert mailboxes"
git push -u origin develop
''') + f"<p>Check: {path('portal', 'Management groups')} shows the <code>zava-canary</code> tree.</p>"),
    todo("s3-main", "Pull request <code>develop</code> → <code>main</code>, then approve each prod apply",
         f"<p>{path('Repos', 'Pull requests', 'New', 'develop into main', 'Complete')}. The <code>platform</code> run on main plans "
         "and applies <b>governance → management → connectivity</b>, each after your approval. Connectivity starts the daily cost.</p>"),
    todo("s3-check", "Check what was built",
         "<p>Management group tree <code>zava</code>; workspace <code>log-mgmt-eus2-001</code>; "
         "<code>vnet-hub-eus2-001</code>, <code>afw-hub-eus2-001</code>, <code>dnspr-hub-eus2-001</code>.</p>"),
    todo("s3-branch", "Turn on branch policies (now that <code>develop</code> exists)",
         "<p>Create a fresh 7-day PAT (same scopes), set <code>enable_branch_policies = true</code> in "
         "<code>bootstrap.auto.tfvars</code>, then run these three blocks one at a time:</p>"
         + cmd('''
cd "${LZ:?set the variables first: see the top of this step}/zava-platform/bootstrap"
export TF_DATA_DIR=/tmp/tfdata/bootstrap
''') + cmd(PAT_SH, "Terminal · the PAT, alone")
         + cmd('''
terraform init -backend-config=bootstrap.backend.hcl
terraform plan -out=tfplan && terraform apply tfplan
''') + "<p>Revoke the PAT again. From now on changes reach <code>develop</code> and <code>main</code> by pull request.</p>"),
    todo("s3-enforce", "Later, before the gateway: switch policy enforcement on",
         "<p><code>policy_enforcement_mode = \"Default\"</code> in <code>canary/governance.tfvars</code> first, check compliance in the "
         "portal, then the same in <code>prod/governance.tfvars</code> (platform ADR-0030). Exemptions in <code>prod/governance.tfvars</code> "
         "are uncommented after vending.</p>"),
)}
{check("Both management group trees exist; the hub, firewall and DNS resolver are running",
       "Branch policies protect <code>develop</code> and <code>main</code>")}
"""


def s4():
    return f"""
{chips("Entra admin center", "you", "a little log volume (inside the 1 GB/day cap)", "step 3", "5 minutes")}
{todos(
    todo("s4-diag", "Send Entra audit logs to the central workspace",
         f"<p>{path('entra.microsoft.com', 'Identity', 'Monitoring & health', 'Diagnostic settings', '+ Add diagnostic setting')} → "
         "name <code>diag-entra-log-mgmt-eus2-001</code> → tick <b>AuditLogs</b> → <b>Send to Log Analytics workspace</b> → "
         "<code>sub-platform</code> / <code>log-mgmt-eus2-001</code> → Save. (Sign-in logs need Entra ID P1; not on Free.)</p>"),
    todo("s4-check", "After 15 minutes, check the logs arrive",
         "<p>In the workspace's <b>Logs</b>: <code>AuditLogs | take 10</code>.</p>"),
)}
"""


def s5():
    return f"""
{chips("Azure portal + Azure DevOps (pipeline <code>vending</code>)", "you approve", "budgets and empty spokes: about nothing", "step 3", "30 minutes")}
<p>Vending adopts subscriptions you create by hand and gives each its landing-zone shape: name, management group, tags,
budget, spoke VNet peered to the hub, state, plan/apply identities, service connections, environment and variable group.</p>
{todos(
    todo("s5-subs", "Create the five landing-zone subscriptions",
         "<p>As in step 0 (Customer Agreement, plan <b>Microsoft Azure Plan</b>); vending renames them. One each for "
         "<code>aigw-dev</code>, <code>aigw-prod</code>, <code>ska-dev</code>, <code>ska-prod</code> and <code>portal</code> (dev + prod share it). "
         "List the IDs:</p>"
         + cmd('''az account list --refresh --query "[?tenantId=='${TENANT_ID:?set the variables first: see the top of this step}'].{name:name, id:id}" -o table''')),
    todo("s5-ids", "Write each ID into its definition file",
         "<p><code>vending/environments/prod/landing-zones/&lt;name&gt;.yaml</code> → <code>subscription.id</code>; "
         "<code>vending/environments/canary/landing-zones/canary.yaml</code> → the <code>sub-canary</code> ID. Also "
         "<code>azure_devops.organization_name</code> in both <code>vending.tfvars</code>. Find the spots:</p>"
         + cmd('''
grep -rn 'id: "' "${LZ:?set the variables first: see the top of this step}/zava-platform/vending/environments"/*/landing-zones/
grep -n organization_name "${LZ:?set the variables first: see the top of this step}/zava-platform/vending/environments"/*/vending.tfvars
''')),
    todo("s5-run", "Canary from <code>develop</code>, then prod from <code>main</code>",
         "<p>Commit on <code>develop</code> → pull request → the <code>vending</code> run applies canary. Then pull request "
         "<code>develop</code> → <code>main</code> → approve the prod apply.</p>"),
    todo("s5-check", "Check the landing zones",
         "<p>Subscriptions renamed <code>sub-aigw-dev</code> … and placed in their management groups; spokes "
         "<code>vnet-aigw-dev-eus2-001</code> …; in Azure DevOps new service connections <code>sc-aigw-dev-plan</code> …, variable groups "
         "<code>vg-aigw-dev</code> …, environments <code>aigw-dev</code> ….</p>"),
    todo("s5-drift", "Turn the <code>drift</code> pipeline back on", f"<p>{path('Pipelines', 'drift', '⋯', 'Settings', 'Enabled')}.</p>"),
)}
<p>Now fill in the values vending made known: <a href="#values">Values you fill in along the way</a>.</p>
"""


def s6():
    return f"""
{chips("your terminal", "Claude writes the code, you run it", "small (private endpoints, peering)", "step 3")}
{call("<b>Not written yet.</b> Phase 2 is added once the hub exists. When you reach this step, ask Claude to write it; then "
      "you run it from <code>zava-platform/bootstrap</code> like step 1 (plan → read → apply).", warn=True)}
<p>What it will do (platform ADR-0083): peer the DevOps spoke to the hub with a route to the firewall and the hub DNS
resolver; attach the Managed DevOps Pool to the agents subnet; add private endpoints for the state accounts; then turn
their public access off. After it, pipeline jobs run inside your network, which the knowledge assistant's release
(step 9) needs to reach its private endpoints.</p>
{todos(todo("s6-done", "Phase 2 written, planned and applied"))}
"""


def s7():
    backend = '''
cd "${LZ:?set the variables first: see the top of this step}/zava-platform/identity/assignments"
export TF_DATA_DIR=/tmp/tfdata/identity-assignments
cp assignments.tfvars.example assignments.auto.tfvars   # fill in: tenant_id, graph_application_readers (and later gateway_role_assignments)
TF_DATA_DIR=/tmp/tfdata/bootstrap terraform -chdir="${LZ:?set the variables first: see the top of this step}/zava-platform/bootstrap" output -json state_backends \\
  | python3 -c 'import json,sys; b=json.load(sys.stdin)["identity-prod"]; print("\\n".join(f"{k} = {json.dumps(v)}" for k,v in b.items() if k!="key"))' \\
  > identity.backend.hcl
terraform init -backend-config=identity.backend.hcl -backend-config=key=assignments.tfstate
terraform plan -out=tfplan && terraform apply tfplan
'''
    return f"""
{chips("your terminal, as administrator", "you", "none", "step 5", "10 minutes")}
<p>Every app role assignment, run with your own sign-in (the identity pipeline can't assign app roles). You run this root
<b>several times</b>: now (Graph read for the gateway's pipeline identities), after step 9 (the assistant's identities
get <code>Model.Invoke</code>) and after step 10 (portal users).</p>
{todos(
    todo("s7-run", "Run the assignments root", cmd(backend)),
    todo("s7-later", "Come back after steps 9 and 10",
         "<p>Add the new identities to <code>gateway_role_assignments</code> in <code>assignments.auto.tfvars</code> and run the plan/apply "
         "lines again (same terminal variables).</p>"),
)}
"""


def s8():
    return f"""
{chips("Azure DevOps (pipeline <code>gateway</code>)", "you", "≈ $10/day", "steps 5, 6, 7", "about 1 hour (APIM takes 30–45 minutes)")}
<p>The AI gateway for dev: network → platform (APIM, Foundry, Key Vault, Event Hub, Cosmos DB, Logic App) → gateway-config
→ LLM backends → access contracts.</p>
{todos(
    todo("s8-defs", "Create the gateway's pipeline definitions (once)",
         f"<p>{path('Pipelines', 'New pipeline', 'Azure Repos Git', 'zava-ai-platform', 'Existing Azure Pipelines YAML file')} → pick the file → "
         f"<b>Save</b> (not Run) → {path('⋯', 'Rename/move')}. Default branch <code>main</code>.</p>"
         + table(["Name", "Repository", "YAML"], [
             ("<code>gateway</code>", "zava-ai-platform", "<code>/pipelines/gateway.yml</code>"),
             ("<code>zava-ai-platform-ci</code>", "zava-ai-platform", "<code>/pipelines/ci.yml</code>"),
             ("<code>gateway-drift</code>", "zava-ai-platform", "<code>/pipelines/drift.yml</code>"),
             ("<code>zava-ai-gateway-config-ci</code>", "zava-ai-gateway-config", "<code>/pipelines/ci.yml</code>")])),
    todo("s8-develop", "Create <code>develop</code> in both gateway repositories: the dev run starts",
         cmd('''
cd "${LZ:?set the variables first: see the top of this step}/zava-ai-gateway-config" && git push origin main:develop
cd "${LZ:?set the variables first: see the top of this step}/zava-ai-platform" && git push origin main:develop
''') + "<p>First run: <b>This pipeline needs permission to access a resource</b> → <b>Permit</b> each one (agent pool, the "
         "<code>zava-platform</code> and config repositories, <code>vg-aigw-dev</code>, <code>sc-aigw-dev-plan|apply</code>, environment "
         "<code>aigw-dev</code>).</p>"),
    todo("s8-watch", "Watch the stages finish",
         "<p><code>network</code> → <code>platform</code> (the long one) → <code>gateway_config</code> → <code>llm_backend_onboarding</code> → "
         "<code>access_contracts</code>. A failed stage after a transient Azure error: <b>Rerun failed jobs</b>.</p>"),
    todo("s8-check", "Note the gateway's names",
         cmd('''az resource list --subscription <sub-aigw-dev ID> --resource-type Microsoft.ApiManagement/service --query "[].name" -o tsv
az resource list --subscription <sub-aigw-dev ID> --resource-type Microsoft.KeyVault/vaults --query "[].name" -o tsv''')
         + "<p>The 4-character suffix (<code>apim-aigw-dev-eus2-&lt;sfx&gt;</code>) is needed in step 9.</p>"),
)}
"""


def s9():
    return f"""
{chips("your editor + Azure DevOps (<code>ska-infra</code>, <code>ska-release</code>)", "you", "≈ $6.50/day", "step 8", "about 45 minutes")}
<p>The agent landing zone (Foundry, AI Search, Cosmos DB, storage, private endpoints), then the release: documents and
search index, the agent, and the evaluation gate.</p>
{todos(
    todo("s9-values", "Fill in the gateway values",
         "<p><code>pipelines/variables/dev.yml</code> → <code>AIGW_KEY_VAULT_NAME</code>; <code>infra/environments/dev/infra.tfvars</code> → "
         "<code>ai_gateway_endpoint</code> and <code>ai_gateway_audience</code>. The audience is <code>api://</code> + the client ID of "
         "<code>app-aigw-dev</code>:</p>"
         + cmd('echo "api://$(az ad app list --display-name app-aigw-dev --query "[0].appId" -o tsv)"')),
    todo("s9-reader", "Let the assistant's pipeline read its contract keys",
         "<p>Put the object ID of <code>id-ska-plan-dev-eus2-001</code> into <code>secret_reader_principal_ids</code> of "
         "<code>zava-ai-gateway-config/dev/access-contracts/ska-*.tfvars</code>, then re-run <code>gateway</code> on <code>develop</code>:</p>"
         + cmd('''az identity list --subscription <sub-ska-dev ID> --query "[?name=='id-ska-plan-dev-eus2-001'].principalId" -o tsv''')),
    todo("s9-defs", "Create the assistant's pipeline definitions",
         table(["Name", "YAML"], [("<code>ska-ci</code>", "<code>/pipelines/ci.yml</code>"),
                                  ("<code>ska-infra</code> (exactly this name: the release triggers on it)", "<code>/pipelines/infra.yml</code>"),
                                  ("<code>ska-release</code>", "<code>/pipelines/release.yml</code>")])),
    todo("s9-infra", "Push <code>develop</code>: <code>ska-infra</code> builds the landing zone",
         cmd('cd "${LZ:?set the variables first: see the top of this step}/zava-staff-knowledge-assistant" && git checkout -b develop && git commit -am "Gateway values for dev" && git push -u origin develop')
         + "<p>Permit the resources on the first run, as in step 8.</p>"),
    todo("s9-roles", "Give the project and AI Search identities <code>Model.Invoke</code> (step 7 again)",
         f"<p>Object IDs: {path('portal', 'the Foundry project proj-ska-assistant-dev-eus2-001', 'Identity')} and "
         f"{path('the AI Search service srch-ska-dev-…', 'Identity')}. Add <code>ska-dev-project</code> and <code>ska-dev-search</code> to "
         "<code>gateway_role_assignments</code> (see <code>assignments.tfvars.example</code>), then plan/apply.</p>"),
    todo("s9-release", "Run <code>ska-release</code> on <code>develop</code>",
         f"<p>{path('Pipelines', 'ska-release', 'Run pipeline', 'branch develop')}. It uploads the documents, builds the search index "
         "(keyword + semantic for now: <code>vectorisation: none</code>), deploys the agent and runs the evaluation.</p>"),
)}
{check("The release log shows the smoke query found its document and the evaluation gate passed",
       "The agent <code>ska-staff-knowledge-assistant</code> answers in the Foundry portal's playground")}
"""


def s10():
    return f"""
{chips("Azure DevOps (pipeline <code>portal</code>) + pull requests", "you", "small", "step 8", "about 1 hour")}
<p>The staff-facing web app. It needs two passes: the first creates the app and its identity; after you register those
in Entra and the gateway, the second makes sign-in work.</p>
{todos(
    todo("s10-defs", "Create the portal's pipeline definitions",
         table(["Name", "YAML"], [("<code>zava-agent-portal-ci</code>", "<code>/pipelines/ci.yml</code>"),
                                  ("<code>portal</code>", "<code>/pipelines/portal.yml</code>")])),
    todo("s10-first", "Push <code>develop</code>: the first pass creates the app",
         cmd('cd "${LZ:?set the variables first: see the top of this step}/zava-agent-portal" && git push origin main:develop')
         + "<p>Permit the resources. The deploy stage runs too, but sign-in works only after the next steps.</p>"),
    todo("s10-register", "Register the app's addresses and identity",
         "<p>By pull request: <code>zava-platform/identity/environments/prod/identity.tfvars</code> → "
         "<code>portal_redirect_uris</code> (the Static Web App host) and <code>portal_backend_identities</code> (the backend's principal); "
         "<code>zava-ai-gateway-config/dev/platform.tfvars</code> → <code>api_center_reader_principal_ids</code>, "
         "<code>secret_reader_principal_ids</code> and the <code>portal-backend</code> contract. Then step 7 again for the portal users. "
         "Details: <code>zava-agent-portal/docs/handover-to-platform.md</code>.</p>"),
    todo("s10-second", "Run <code>portal</code> on <code>develop</code> again, then sign in",
         "<p>Open the Static Web App's URL and sign in as a member of <code>Agent-Portal-Users</code>.</p>"),
)}
"""


def s11():
    return f"""
{chips("the same pipelines from <code>main</code>", "you approve", "≈ $40/day more (APIM StandardV2 …)", "step 10")}
<p>Prod is optional for the lab and runs only on demand. Pull request <code>develop</code> → <code>main</code> in each repository,
in the same order as dev (gateway → knowledge assistant → portal), approving each prod stage. Fill the prod values from
<a href="#values">Values you fill in along the way</a> first.</p>
{todos(todo("s11-done", "Prod built (or skipped on purpose)"))}
"""


def s_down():
    rows = [
        ("0", "Agent portal (prod, then dev)", "<code>portal</code> → Run pipeline → <code>action: destroy</code>"),
        ("1", "Knowledge assistant (prod, then dev)", "<code>ska-infra</code> → <code>action: destroy</code>"),
        ("2", "Gateway (prod from <code>main</code>, then dev from <code>develop</code>)", "<code>gateway</code> → <code>action: destroy</code>, tick <b>Allow deleting protected resources</b>"),
        ("3", "Hub switches off", "<code>enable_firewall</code>, <code>enable_dns_resolver</code>, <code>enable_bastion</code>, <code>enable_jumpbox</code> = <code>false</code> in <code>platform/environments/prod/connectivity.tfvars</code> → pull request to <code>main</code> → approve <code>platform</code>"),
    ]
    return f"""
{chips("Azure DevOps", "you", "stops the daily cost", "the same day you built")}
<p>Run with parameters: {path('Pipelines', 'the pipeline', 'Run pipeline', 'branch', 'set action = destroy', 'Run')}.
Protected resources (resource groups, Key Vaults, workspaces, VNets, identities, APIM, Foundry, Cosmos DB) are deleted only
when <b>Allow deleting protected resources</b> is ticked.</p>
{table(["#", "What", "How"], rows)}
<p><b>Kept on purpose</b> (cheap or free): management groups and policy, Entra groups and apps, vending (subscriptions,
spokes, state, identities, service connections), bootstrap, the central workspace, the hub VNet, private DNS zones,
AMPLS and the IP pools. The hub is switched off, not destroyed: spokes peer with it.</p>
{call("A destroy stage failed? That's common with transient Azure errors: run the pipeline again. Stacks already destroyed plan no changes and are skipped.")}
{todos(todo("down-done", "Torn down; the next day, check the cost in Cost Management"))}
"""


def s_rebuild():
    return f"""
<ol><li>Hub switches back to <code>true</code> (pull request → <code>platform</code>).</li>
<li>Gateway, knowledge assistant and portal as in steps 8–10. Names stay the same: APIM and Foundry were purged on destroy;
Key Vaults and workspaces are recovered by name.</li>
<li>Step 7 again if identities were recreated (their object IDs change).</li></ol>
"""


def s_values():
    rows = [
        ("vending (5)", "object ID of <code>id-ska-plan-&lt;env&gt;-eus2-001</code>", "<code>zava-ai-gateway-config/&lt;env&gt;/access-contracts/ska-*.tfvars</code> → <code>secret_reader_principal_ids</code>"),
        ("vending (5)", "the spokes' /22 ranges", "narrow <code>@nonprod</code> / <code>@prod</code> in <code>platform/connectivity/firewall-rules/portal.yaml</code> and <code>ska.yaml</code>"),
        ("gateway (8)", "Key Vault name, gateway endpoint", "<code>zava-staff-knowledge-assistant/pipelines/variables/&lt;env&gt;.yml</code>, <code>infra/environments/&lt;env&gt;/infra.tfvars</code>"),
        ("identity (2)", "client ID of <code>app-aigw-&lt;env&gt;</code>", "<code>infra/environments/&lt;env&gt;/infra.tfvars</code> → <code>ai_gateway_audience = \"api://&lt;client id&gt;\"</code>"),
        ("knowledge assistant infra (9)", "Foundry project and AI Search principals", "<code>identity/assignments</code> → <code>gateway_role_assignments</code> (<code>Model.Invoke</code>)"),
        ("portal infra (10)", "Static Web App host, backend principal", "<code>identity/environments/prod/identity.tfvars</code> (<code>portal_redirect_uris</code>, <code>portal_backend_identities</code>)"),
        ("portal infra (10)", "backend principal", "gateway-config <code>&lt;env&gt;/platform.tfvars</code> → <code>api_center_reader_principal_ids</code>, <code>secret_reader_principal_ids</code>"),
    ]
    return table(["Known after", "Value", "Put it in"], rows)


def s_defs():
    rows = [
        ("zava-platform", "<code>zava-platform-ci</code>, <code>identity</code>, <code>platform</code>, <code>vending</code>, <code>drift</code>", "created by bootstrap"),
        ("zava-ai-platform", "<code>gateway</code>, <code>zava-ai-platform-ci</code>, <code>gateway-drift</code>", "by hand (step 8)"),
        ("zava-ai-gateway-config", "<code>zava-ai-gateway-config-ci</code>", "by hand (step 8)"),
        ("zava-staff-knowledge-assistant", "<code>ska-ci</code>, <code>ska-infra</code>, <code>ska-release</code>", "by hand (step 9)"),
        ("zava-agent-portal", "<code>zava-agent-portal-ci</code>, <code>portal</code>", "by hand (step 10)"),
    ]
    return f"""
{table(["Repository", "Pipelines", "Created"], rows)}
<p>Branch mapping everywhere: <code>develop</code> → dev (or canary) applies without approval; <code>main</code> → prod applies after
approval; other branches and pull requests plan only. Pull request checks come from branch policies, not YAML <code>pr:</code> triggers.</p>
"""


def s_trouble():
    rows = [
        ("<b>This pipeline needs permission to access a resource</b>", "First run of a pipeline: Permit each resource (a Project Administrator)."),
        ("Bootstrap: <i>401 Unauthorized</i> on <code>azuredevops_project</code> (<code>ms.vss-work.agile</code>), or on variable groups / group membership",
         "The PAT lacks a scope. In Azure DevOps → Personal access tokens → the token → <b>Edit</b>, add the missing scopes (step 0's list), Save: the token value stays the same. Then <code>terraform plan -out=tfplan</code> again. If the plan says the project <i>is tainted, so must be replaced</i>, run <code>terraform untaint azuredevops_project.this</code> first so the empty project is kept, not deleted and recreated."),
        ("Bootstrap: <i>InsufficientCoreQuota … standardDADSv5Family … limit of 0</i> on <code>managed_devops_pool</code>",
         "The pool's subscription has no <b>Managed DevOps Pools</b> quota (its own, not VM quota) for that family. A free trial gets 0 "
         "and can't request more (\"not eligible for quota adjustment\"): that's why the pool runs in <code>sub-canary</code> (platform "
         "ADR-0126). Check and request 4 cores of <i>Standard DADSv5 Family</i> there (step 0), then plan and apply again: the failed pool is replaced."),
        ("Bootstrap: <i>TF400898: An Internal Error Occurred</i> on <code>azuredevops_pipeline_authorization</code>",
         "An Azure DevOps service error, usually right after the resource was created. Plan and apply again: only the missing "
         "authorization is retried."),
        ("Vending plan stops on <code>00000000-…</code>", "By design: a definition file still has a placeholder subscription ID (step 5)."),
        ("A destroy or apply stage fails with a transient Azure error", "Run again: finished stacks plan no changes."),
        ("Rebuild fails on a name that already exists (soft delete)", "APIM and Foundry are purged on destroy; Key Vaults are recovered. If one isn't: ask Claude to purge or recover it."),
        ("<code>az</code> shows old subscription names", "<code>az account list --refresh</code>."),
        ("Vending fails on <code>NetworkWatcherRG</code>", "Azure created it already: import it before the first apply (vending README)."),
        ("A deny policy didn't block anything", "Policies start in <code>DoNotEnforce</code> until step 3's last item."),
        ("Pushed to <code>develop</code> by mistake before step 3", "Canary layers may have applied: harmless (free management groups), but tell Claude so the order can be checked."),
    ]
    return table(["Symptom", "What to do"], rows)


SECTIONS = [
    ("start", "", "How to use this guide", s_start),
    ("s0", "0", "Prerequisites: portal, Entra, Azure DevOps", s0),
    ("s1", "1", "Bootstrap (phase 1)", s1),
    ("s1b", "1b", "Push the code to Azure DevOps", s1b),
    ("s2", "2", "Identity layer", s2),
    ("s3", "3", "Platform: policy, logs, hub network", s3),
    ("s4", "4", "Entra audit logs", s4),
    ("s5", "5", "Vending: the landing-zone subscriptions", s5),
    ("s6", "6", "Bootstrap phase 2 (private pipelines)", s6),
    ("s7", "7", "Identity assignments (admin, local)", s7),
    ("s8", "8", "AI gateway (dev)", s8),
    ("s9", "9", "Staff knowledge assistant (dev)", s9),
    ("s10", "10", "Agent portal (dev)", s10),
    ("s11", "11", "Prod (optional)", s11),
    ("down", "T", "Teardown (same day)", s_down),
    ("rebuild", "R", "Rebuild", s_rebuild),
    ("values", "", "Values you fill in along the way", s_values),
    ("defs", "", "Pipeline definitions", s_defs),
    ("trouble", "", "If something goes wrong", s_trouble),
]


def _with_env(anchor, body):
    if anchor not in NEEDS_ENV:
        return body
    i = body.find('<div class="chips">')
    j = body.find("</div>", i) + len("</div>") if i >= 0 else 0
    return body[:j] + env_block() + body[j:]


def sections():
    """(anchor, title, html) — also used by the index page's contents."""
    return [(a, t, _with_env(a, fn())) for a, _, t, fn in SECTIONS]


def labels():
    return [lbl for _, lbl, _, _ in SECTIONS]


SETUP_JS = r"""
(function () {
  "use strict";
  // Copy buttons: the text of the code block (Clipboard API on file://, else a hidden textarea).
  document.querySelectorAll(".cmd .copy").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.closest(".cmd").querySelector("code").innerText;
      function done(ok) {
        if (!ok) {  // no clipboard access: select the text so ⌘C / Ctrl+C copies it
          var range = document.createRange(); range.selectNodeContents(btn.closest(".cmd").querySelector("code"));
          var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(range);
        }
        btn.textContent = ok ? "Copied" : "Selected: press ⌘C";
        setTimeout(function () { btn.textContent = "Copy"; }, 2500);
      }
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
      } else {
        var ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select();
        var ok = false; try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
        document.body.removeChild(ta); done(ok);
      }
    });
  });

  // Tick boxes: saved in this browser only (a per-viewer convenience).
  var KEY = "aic-setup-ticks";
  var state = {};
  try { state = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { state = {}; }
  var boxes = Array.prototype.slice.call(document.querySelectorAll('.todo input[type="checkbox"]'));
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* storage unavailable */ } }
  function render() {
    var done = 0;
    boxes.forEach(function (b) { b.checked = !!state[b.dataset.k]; b.closest(".todo").classList.toggle("is-done", b.checked); if (b.checked) done++; });
    var count = document.getElementById("setup-count"), bar = document.getElementById("setup-bar");
    if (count) count.textContent = done + " of " + boxes.length + " done";
    if (bar) bar.style.width = (boxes.length ? Math.round(100 * done / boxes.length) : 0) + "%";
    // per-section counters in the contents list
    document.querySelectorAll('nav.toc a[href^="#"]').forEach(function (a) {
      var sec = document.getElementById(a.getAttribute("href").slice(1));
      if (!sec) return;
      var own = sec.querySelectorAll('.todo input[type="checkbox"]');
      if (!own.length) return;
      var n = 0; own.forEach(function (b) { if (b.checked) n++; });
      var tag = a.querySelector(".tally");
      if (!tag) { tag = document.createElement("span"); tag.className = "tally"; a.appendChild(tag); }
      tag.textContent = n + "/" + own.length;
      a.classList.toggle("all-done", n === own.length);
    });
  }
  boxes.forEach(function (b) { b.addEventListener("change", function () { state[b.dataset.k] = b.checked; save(); render(); }); });
  var reset = document.getElementById("setup-reset");
  if (reset) reset.addEventListener("click", function () { if (confirm("Clear every tick on this page?")) { state = {}; save(); render(); } });
  render();
})();
"""


def d14():
    return guide_page(
        "14-setup-guide.html", "Setup guide — first build, step by step",
        "Where to start and what to run: the portal and Azure DevOps prerequisites, bootstrap from your terminal, then each "
        "layer through its pipeline, with the commands, what to check, the values to fill in and the same-day teardown.",
        sections(), script=SETUP_JS, flows_toolbar=False, as_of="2026-11-27", toc_title="Steps", labels=labels(),
        sources="Sources: zava-platform/bootstrap, identity, platform, vending and pipelines READMEs; docs/runbook-lab-lifecycle.md; "
                "zava-ai-platform/pipelines/README.md; the knowledge assistant's and portal's hand-over notes.")
