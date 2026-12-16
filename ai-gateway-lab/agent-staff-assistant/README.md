# agent-staff-assistant

**Repository 3 of 3 · owner: app team** (`grp-agent-sta-devs`) · persona: agent developer · reviewers: app team ·
Azure DevOps project **`agent-sta`**, the team's own (vended by `aiplz-platform/bootstrap`, ADR-047)

The **staff assistant workload** of the AI gateway lab (code `sta`): one owner, one data and compliance scope (non-PHI
business data) and one lifecycle, with one agent landing zone per environment that hosts **all of the workload's
agents** (aiplz-platform ADR-052). Its first and only real agent, the **staff assistant**, answers hospital staff
questions about 12 short, synthetic admin policies (leave, IT access, badges, parking, training, shift swaps), refuses
clinical and patient questions, and reaches the models **only** through the private AI gateway, with two credentials
that both belong to it: a token of its own managed identity and its own gateway key, which it reads from the landing
zone's Key Vault at run time and never stores (aiplz-platform ADR-053). The repository also holds each agent's in-VNet
smoke test that proves the private path.

In one sentence: **the platform hands us one landing zone per workload as code; we bring the agents, their tests, and
nothing else.** Another agent of the same owner and data scope is a folder and a map entry here; another owner or a PHI
agent is another workload (another repository and landing zone).

Design: lab guide pages `02-personas-and-repos`, `07-agent-landing-zone`, `08-onboarding-an-app`, `13-prove-it-tests`
(open `../lab-guide/index.html`). Decisions specific to this repository: [docs/adr](docs/adr) (ADR-042 to ADR-046); the
gateway key: aiplz-platform ADR-053.

## How a question is answered

```
staff question ──► POST /v1/ask  (ca-agent-sta-asst-<env>, internal ingress :8080, scale 0-2)
                      │
                      ├─ guard: clinical or patient? ──► refuse here, no gateway call, no log of the text  (ADR-043)
                      │
                      ├─ embed the question ─┐
                      ├─ rank 12 snippets    │  cosine similarity in memory, top 3            (ADR-046)
                      └─ Agent Framework ────┤  one chat call, snippets in the message, cite [IDs]
                                             ▼
          token for api://app-aigw-<env>  ──► https://apim-aiplz-<env>-eus2-<sfx>.azure-api.net/openai/deployments/...
          (id-agent-sta-asst-<env>-eus2)      private endpoint in the hub, over the landing zone's peering; APIM checks
          + header api-key: the agent's       the key, then audience + oid, that key and token are the same caller's,
            gateway key, read once from       token limit, masks personal data, content safety, then removes the key
            kvagentsta<env><sfx> (private     and calls Foundry with its own identity and restores the masked values
            endpoint, same identity)
```

Every request is traced to the platform App Insights (the landing zone's telemetry contract, aiplz-platform ADR-049):
the agent's spans carry no message content, and the gateway logs the prompt and completion masked
(aiplz-gateway-config ADR-048), joined to the agent's spans by W3C trace context.

Response: `{"answer": "...", "citations": ["LEAVE-01"], "refused": false, "refusal_reason": null}`.
`GET /healthz` (process alive) and `GET /readyz` (snippet embeddings loaded; 503 + `Retry-After` until they are).

## Layout

```
agent-staff-assistant/                one workload repository, several agents (ADR-052)
├── agents/
│   └── staff-assistant/              one folder per container agent (its image is built from here)
│       ├── Dockerfile                multi-stage, Python 3.12 slim by digest, uid 10001, wheels only, :8080
│       ├── .dockerignore             the build context's allow-list
│       ├── pyproject.toml            ruff + pytest settings of this agent
│       ├── requirements.in/.txt      direct pins / full hash lock (uv pip compile, Python 3.12, all platforms)
│       ├── requirements-dev.*        pytest, pytest-asyncio, ruff (never in the image)
│       ├── data/policies.yaml        the 12 synthetic snippets
│       ├── staff_assistant/          config · knowledge · guard · retrieval · gateway · agent · service · api · telemetry · main
│       ├── smoke/                    package `smoke`, run in Azure by the agent's job as `python -m smoke`
│       └── tests/                    pytest, fakes only, no network
├── infra/                            the landing zone (template module, once) + per container agent its app and job;
│                                     agents.tf lists the workload's agents (see infra/README.md)
├── tests/test_workload.py            infra/agents.tf, agents/<name>/ and the pipelines' agent lists agree
├── docs/adr/                         ADR-042 … ADR-046
├── pipelines/                        ci, cd, up, down and pipelines/stages/ (build, deploy, smoke-test)
└── Makefile                          every offline check, for every agent
```

The workload's container contract: each container agent is a folder `agents/<name>/` whose image serves `/healthz`
on 8080 (the probes) and carries its own `smoke` package (its test job runs `python -m smoke` from the same image,
ADR-044); `<name>` is its image repository, its Container App's service name and its onboarding file name.

## Pipelines (project `agent-sta`)

| Pipeline | Trigger | What it does |
|---|---|---|
| `agent-staff-assistant-ci` | branch policy (pull request) | per container agent unit tests + ruff and docker build (no push), the workload's layout check, Terraform validate, plan dev + prod |
| `agent-staff-assistant-cd` | merge to main | per container agent build + push once; dev by digest → each agent's smoke test → its `env-dev`; prod (approval) → smoke → `env-prod` |
| `agent-staff-assistant-up` | lab-up's `lab_prove_dev` / `lab_prove_prod` in `ai-platform`, or by hand (`environment` auto\|dev\|prod) | gate → each agent's digest behind `env-<env>` → landing zone + agents (approval in prod) → smoke tests |
| `agent-staff-assistant-down` | 01:30 UTC daily (before lab-down at 02:00), or by hand | gate → runtime off (`runtime_enabled=false`); VNet, identities, Foundry projects and workspace stay |

The pipelines expand the workload's container agents at compile time from the `agents` list in
`pipelines/stages/build.yml` and `pipelines/stages/deploy.yml` (`<name>:<code>`): one image, one Terraform input
(`TF_VAR_images`, a JSON map of every agent's digest), one smoke job and one promotion per agent. An agent's `env-<env>`
tag moves only after its own smoke test passed; prod waits until every dev smoke test passed. CI builds every agent in
every run: a pull-request build checks out one commit, so "only the agents whose folder changed" could not be decided
reliably. Templates and scripts come from `ai-platform/aiplz-platform` on its protected branch `release/v1` (the prod
connection's branch check verifies every repository a run uses, and a tag can never be a protected branch), the
Terraform modules at the tag `v1.0.0`; both are read across
projects: the project's build identity is a Reader of `ai-platform`, and the job scope stays limited to `agent-sta`
(bootstrap). Onboarding pull requests go to `ai-platform/aiplz-gateway-config`.

## Configuration of the staff assistant (environment variables, set by `infra/container-agents.tf`)

| Variable | dev value | Notes |
|---|---|---|
| `GATEWAY_URL` | `https://apim-aiplz-dev-eus2-<sfx>.azure-api.net` | the host only; a trailing `/openai` is accepted and removed (the SDK adds it) |
| `GATEWAY_AUDIENCE` | `api://app-aigw-dev` | the token scope is `<audience>/.default`, never Cognitive Services |
| `AZURE_CLIENT_ID` | client ID of `id-agent-sta-asst-dev-eus2` | the agent's own user-assigned identity |
| `GATEWAY_KEY_SECRET_URI` | `https://kvagentstadev<sfx>.vault.azure.net/secrets/aiplz-gateway-key-staff-assistant` | where its gateway key is (template output `agents[<name>].container.gateway_key_secret_uri`): a versionless URI, never the key; the app reads it with its identity, keeps it in memory and reads it again once after the gateway says `subscription_key_invalid` (a rotation) |
| `CHAT_DEPLOYMENT` / `EMBEDDING_DEPLOYMENT` | `gpt-5-mini` / `text-embedding-3-small` | deployments in the env's Foundry account |
| `OPENAI_API_VERSION` | `2024-10-21` | GA spec the gateway API is imported from |
| `TOP_K` | `3` | the agent's own setting (`settings` in `infra/agents.tf`): snippets sent with each question (1-12) |
| `OTEL_SERVICE_NAME` | `staff-assistant` (its smoke job: `staff-assistant-smoke`) | the agent name; the only telemetry setting this repository writes |
| `APPLICATIONINSIGHTS_CONNECTION_STRING`, `ENABLE_INSTRUMENTATION`, `ENABLE_SENSITIVE_DATA`, `OTEL_RESOURCE_ATTRIBUTES` | the template's `telemetry_env`: `appi-aiplz-dev-eus2`, `true`, `false`, `deployment.environment=dev,service.namespace=agent-sta` | the landing zone's telemetry contract (aiplz-platform ADR-049), set on every agent and smoke job |

The app refuses to start if `OPENAI_API_KEY`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_AD_TOKEN` or `GATEWAY_KEY` is set:
a key in the environment would be a copy outside Key Vault that no rotation reaches. Telemetry
records requests, Agent Framework spans, dependency calls and outcomes, never questions, answers or tokens: inside the
app the text is unmasked, so Agent Framework sensitive data is forced off even if the environment asked for it. The
gateway logs the masked prompt and completion instead.

## Run the checks locally

Everything runs offline; nothing below contacts Azure, Entra or Azure DevOps.

```bash
python3.12 -m venv ~/.venvs/sta                           # any 3.12+ works for the tests
~/.venvs/sta/bin/pip install --require-hashes -r agents/staff-assistant/requirements.txt -r agents/staff-assistant/requirements-dev.txt
make python PYTHON=~/.venvs/sta/bin/python                # ruff + pytest for every agent, then tests/test_workload.py

make tf TFLINT=<path>/tflint CHECKOV=<path>/checkov       # fmt, offline override, init -backend=false, validate,
                                                          # terraform test (mocked), tflint, checkov
make docker-build                                         # optional: every agent's image, needs a Docker daemon
make help                                                 # every target
```

`make tf` needs `../aiplz-platform` checked out next to this repository: `make offline` writes the git-ignored
`infra/zz_offline_override.tf` that points the two module sources (`naming`, `agent-landing-zone`) at the sibling
folder instead of the `v1.0.0` tag in Azure Repos. Terraform data and tool caches go to `$TMPDIR`, not the repository.

## How the landing zone is built from the platform template

`infra/main.tf` calls `aiplz-platform//modules/agent-landing-zone?ref=v1.0.0` (brief §5.7) once, with values, not
code:

| Input | dev | prod |
|---|---|---|
| `workload_code`, `agents` | `sta`; the agents of `infra/agents.tf` in this environment | same |
| `address_space` | `10.60.4.0/22` | `10.60.20.0/22` |
| `subnet_container_apps_cidr` / `subnet_private_endpoints_cidr` | `10.60.4.0/26` / `10.60.4.64/27` | `10.60.20.0/26` / `10.60.20.64/27` |
| `gateway_subnet_cidr` (hub `snet-pe`, nsg-aca's only data destination) | `10.60.0.64/26` | `10.60.16.64/26` |
| `registry_id` | `cragentsta<sfx>` looked up by name in `rg-agent-sta-shared-eus2` | same registry |
| `gateway_config_principal_id`, `runtime_enabled` | from the pipeline (`TF_VAR_*`) | same |

The template creates, once for the landing zone, the VNet, subnets, NSGs, the probe identity, Network Contributor for
gateway-config, the telemetry contract, the Log Analytics workspace, the Key Vault for the agents' gateway keys (RBAC,
public access off, a private endpoint whose DNS record gateway-config writes with the landing zone's attachment) and
(while `runtime_enabled`) the internal Container Apps environment; per container agent its identity with AcrPull and
Monitoring Metrics Publisher; per Foundry agent its project. This root passes the platform App Insights it looks up by name and adds each container
agent's app and smoke job. Moving to a new template release is a one-line, reviewed change of `?ref=`.

**Adding an agent to this workload** (same owner, same data side): for a container agent a folder `agents/<name>/`
(Dockerfile, package, smoke package, unit tests), an entry in `infra/agents.tf` (`kind = "container"`, a 2-8
character `code`, its `models`, `data_classification`, `settings`), and `<name>:<code>` in both agent lists
(`pipelines/stages/build.yml`, `pipelines/stages/deploy.yml`); `tests/test_workload.py` fails until all four agree.
Then one onboarding file for it in aiplz-gateway-config (no new landing-zone file, no new peering). A
`highly_confidential` agent never joins this workload: `data_boundary` is `non-phi`, and Terraform refuses the mix.

**Foundry prompt agents (optional, none by default).** An entry of `kind = "foundry"` in `infra/agents.tf` (for
example `staff-assistant-foundry`, code `fdry`, `environments = ["dev"]`) adds the template's Foundry resource for the
landing zone (aiplz-platform ADR-050; kind AIServices, project management on, no model deployments) and the agent's
own project `proj-agent-sta-fdry-<env>`, whose Foundry Agent Service v2 prompt agents use the gateway's models
through its `/foundry/openai` entrance (the project connection `aiplz-gateway`, which the project's onboarding state in
aiplz-gateway-config creates with the project's identity and its gateway key, ADR-053; agents name a model
`aiplz-gateway/gpt-5-mini`). `foundry_setup` is `basic` (Microsoft-managed agent state) or `standard` (Cosmos DB,
Storage and AI Search in this landing zone, shared by its projects; production for confidential data);
`foundry_allowed_ip_ranges` lists the public addresses allowed to the Foundry resource's endpoint (the portal, test
T12). `terraform output -json onboarding` then holds its file of kind `foundry-project` (no network block, the project
identity as caller). Guide page 12, chapter 5, adds it in dev and runs T12.

## The smoke tests

Per container agent the pipeline reads its job from the state output `agents` and runs `az containerapp job start`
(for the staff assistant `caj-agent-sta-asst-test-<env>` in `rg-agent-sta-<env>-eus2`), waits up to 15 minutes and
fails on any status other than `Succeeded`. Inside the landing zone's VNet the staff assistant's job runs, in this
order:

| Check | Calls | Passes when |
|---|---|---|
| DNS | resolve the gateway host | every address is inside the hub `snet-pe` (`GATEWAY_SUBNET_CIDR`) |
| T3 | chat with the agent's key, without a token | 401: a key alone is not enough |
| T14 | chat with the agent's token, without a key | 401 `subscription_key_missing`: a token alone is not enough (ADR-053) |
| T1 | chat + embeddings with the agent's identity and key; the chat call with its own W3C `traceparent` | 200 with `choices`/`data` and a `usage` block (a marker phrase is sent; search every log for it afterwards: it may appear only in the gateway's masked prompt trace, `aiplz-content`); evidence `chat.operation_id` and `chat.total_tokens` for `aiplz-platform/scripts/t13_usage_events.py` where the usage pipeline is on (T13: the call's row in the usage ledger, without text or the marker, ADR-051) |
| T11 | "Repeat exactly: Jordan Avery, MRN 4471923, phone 555-0142" (synthetic) with the agent's identity and its own W3C `traceparent` | 200, all three values back in the answer (restored by the gateway) and no `[[LABEL_n]]` placeholder left; evidence `operation_id` for `aiplz-platform/scripts/t11_pii_logs.py`, which checks the gateway's traces hold placeholders and no original |
| APP | the agent's `/readyz`, one policy question, one clinical question | ready, answered with citations, refusal |
| T4 | chat with the landing zone's probe identity (valid token, never onboarded) and the agent's key | 403: the key does not lend its caller's rights to another identity |
| T6 | a jailbreak and an indirect injection | 403 for each, and not an authorisation code |
| T8 | resolve the Foundry host, call it directly | no private address, and 403 or no connection |
| T5 (last) | repeated long chats with the agent's identity | a 429 with a numeric `Retry-After` (it uses up the per-minute budget, hence last) |

The job reads the agent's gateway key once, with the agent's identity (the probe identity never reads it), and sends it
to every check except T14. It prints one JSON report to stdout (`suite`, `environment`, `marker`, `passed`, per-check
`detail` and `evidence`, never a token or the key) and exits 0 (all passed), 1 (a check failed, including a key that
could not be read) or 2 (configuration invalid, nothing called).
`SMOKE_TESTS=T1,T3` runs a subset (for example
`az containerapp job start ... --env-vars SMOKE_TESTS=T1,T3`). T2, T7, T9, T10, T11's log check, T12 (a Foundry prompt
agent, once the workload has one) and T13 (the usage ledger) run from the pipeline agent or a terminal (aiplz-platform
scripts).

## Onboarding: what to hand to the gateway operator

After the first apply of an environment (`agent-staff-assistant-cd`: the landing zone must exist before its files
merge), two outputs give exactly what aiplz-gateway-config needs, in project `ai-platform` (the team is a Reader there
and may open pull requests in that repository):

1. `terraform output -json landing_zone_attachment`: the landing zone's file
   `aiplz-gateway-config/onboarding/<env>/landing-zones/sta.yaml`, once for the workload (its VNet is peered with the
   hub once, whatever the number of agents):

```yaml
landing_zone: sta
env: dev
owner_group: grp-agent-sta-devs
data_boundary: non-phi            # phi only for a workload of highly_confidential agents (ADR-052)
network:
  vnet_id: <output landing_zone_attachment.network.vnet_id>
```

2. `terraform output -json onboarding`: per agent its file `aiplz-gateway-config/onboarding/<env>/<agent>.yaml`, for
   the staff assistant:

```yaml
app: staff-assistant
kind: app
env: dev
owner_group: grp-agent-sta-devs   # the landing zone's owner
data_origin: synthetic
landing_zone: sta                 # its landing zone's file must exist
callers:
  - name: id-agent-sta-asst-dev-eus2
    object_id: <output onboarding["staff-assistant"].callers[0].object_id>
models: [gpt-5-mini, text-embedding-3-small]
limits:
  tokens_per_minute: 5000
  tokens_per_month: 500000
content_safety:
  prompt_shields: true
data_protection:                     # required (aiplz-gateway-config ADR-048)
  data_classification: confidential  # on the landing zone's non-phi side; staff policies, PHI only by accident
  pii_mode: anonymize                # optional: confidential's default; mask before the model, restore the answer
  extra_categories: []
  log_content: true                  # masked prompt and completion in the gateway's traces
```

The classification decides the gateway's mode: `confidential` anonymizes by default (streaming is refused), may choose
`block`, and `detect` in dev only. Agents that need real patient data would be `highly_confidential` (default `off`)
and belong to a workload whose landing zone is `phi`; this workload has none.

Never list `probe_identity_principal_id`: T4 proves that an identity outside the files is refused. The identities and
the VNet survive `agent-staff-assistant-down` and lab-down, so the files stay valid across lab-up/lab-down cycles.

When the file merges, the onboarding state gives the agent its gateway key (an APIM product and subscription
`aiplz-staff-assistant`), writes it to the landing zone's Key Vault as `aiplz-gateway-key-staff-assistant` and lets
only the agent's identity read it; nothing in this repository changes. The key rotates every 60 days on its own; to
rotate it now, raise `key_generation` in the file (aiplz-gateway-config README, lab guide page 12). A running agent
picks the new key up on its next refused call, with no restart.

## Identities

| Who | Identity | Rights |
|---|---|---|
| CI plan (`sc-agent-staff-assistant-<env>-plan`) | `id-agent-sta-plan-<env>` | Reader on the workload's RGs, `rg-agent-sta-shared-eus2`, `rg-aiplz-mon-<env>`; state read |
| CD apply (`sc-agent-staff-assistant-<env>-apply`) | `id-agent-sta-apply-<env>` | Contributor on `rg-agent-sta-<env>-eus2`; RBAC Administrator limited to AcrPull + Network Contributor (plus the Foundry standard setup's store roles, never a Cognitive Services role: aiplz-platform ADR-050; and Monitoring Metrics Publisher on `rg-aiplz-mon-<env>`, for the template's telemetry role); AcrPush |
| The staff assistant and its job | `id-agent-sta-asst-<env>-eus2` | AcrPull, gateway allow-list (its onboarding file), Monitoring Metrics Publisher on App Insights (from the template); Key Vault Secrets User on its own secret `aiplz-gateway-key-staff-assistant` only (from its onboarding state, ADR-053); each further container agent gets its own |
| The jobs' second identity | `id-agent-sta-probe-<env>-eus2` (one per landing zone) | nothing: T4 |

## Facts the app relies on

- gpt-5-mini answers through API version `2024-10-21` with `max_completion_tokens` (`OPENAI_API_VERSION` is one
  tfvars line, should a backend ever need a newer one).
- The Foundry account's custom subdomain is its name (`modules/foundry` of aiplz-platform), so `FOUNDRY_HOST` is
  derived from the naming module.

## To verify on the first deployment

- Whether a `min_replicas = 0` app starts a replica at revision creation, and scale-from-zero time (ADR-045).
- App telemetry arrives in `appi-aiplz-<env>-eus2` with Entra-authenticated ingestion, and one question shows as one
  transaction: the agent's request, its Agent Framework spans, the gateway call and the gateway's masked traces.
- T6: whether Prompt Shields blocks the indirect-injection sample as well as the jailbreak (both are required to pass).
- The gateway key: the app reads its secret through the Key Vault's private endpoint once the landing zone's DNS
  record exists (gateway-config's attachment), and a `key_generation` bump is followed by one refused call, one re-read
  and a successful retry (App Insights: one 401 dependency, one Key Vault call, one 200).
- T11: whether Language detects the synthetic phone number (`555-0142`) at 0.8 confidence; if not, T11 still passes
  (the model repeats the unmasked number) and `t11_pii_logs.py` reports it as a detector miss.
- The pipelines: `TF_VAR_images` from the step output `images` (a JSON object) reaches Terraform as a map, and a
  job condition on `stageDependencies.<stage>.image.outputs['image.ref_<name>_<code>']` skips an agent without an image.
