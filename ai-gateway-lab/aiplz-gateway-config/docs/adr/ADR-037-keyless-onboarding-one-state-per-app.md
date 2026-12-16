# ADR-037: Keyless onboarding, one Terraform state per app

- Status: Accepted (2026-11-29)
- Deciders: gateway operator (owner)
- Builds on: ADR-002 (repositories by persona), ADR-008 (keyless calls), ADR-015 (peering through onboarding), ADR-027 (audience and limit responses)
- Amended (2026-12-07): an onboarding file has a `kind`: `app` (the default, as below) or `foundry-project`, a Foundry
  project whose prompt agents call the Foundry entrance; it has no network block, so its state holds the fragment only
  (aiplz-platform ADR-050)
- Amended (2026-12-08): the network attachment belongs to the landing zone, not to the agent: one landing-zone file
  `onboarding/<env>/landing-zones/<landing_zone>.yaml` and one state per landing zone hold the peerings and the DNS
  link; each agent file names its `landing_zone` and holds the fragment only; the agent must have its landing zone's
  owner and be on its side of the PHI boundary; the order is landing-zone states, agent states, `apis`, then the
  orphans (agents, then landing zones). See aiplz-platform ADR-052 "One landing zone per agent workload; several
  agents per landing zone"
- Amended (2026-12-09): the gateway call is no longer keyless. Each agent's state also creates its APIM product and
  subscription `aiplz-<app>` (its gateway key), regenerates the key every 60 days or when the file raises
  `key_generation`, and delivers it without putting it in state: kind `app` to the secret `aiplz-gateway-key-<app>`
  in its landing zone's Key Vault (management plane, Key Vault Secrets User for its callers on that secret only), kind
  `foundry-project` to the project's gateway connection. Identities stay keyless towards Azure. Offboarding deletes
  the product and subscription; the secret is left to expire. See aiplz-platform ADR-053 "Products and subscription
  keys on top of Entra identity"

## Context

An app gets gateway access from one reviewed file, `onboarding/<env>/<app>.yaml` (guide page 08). AI Citadel turns its
equivalent (an access contract) into an APIM product, a subscription and a product policy, and identifies callers by
subscription key (citadel.md §5). This lab has no keys: callers send their managed identity's Entra token and the
gateway checks the token's `oid`. APIM policies are static XML, so the allow-list and limits must be written into a
policy somewhere, and changing one app must not risk the others.

A landing zone hosts the agents of one workload (aiplz-platform ADR-052): one VNet, several agents, each with its own
identity, limits and models. The VNet must be attached to the hub once, however many agents run in it.

In one picture:

```
onboarding/dev/landing-zones/sta.yaml ─► stacks/landing-zone (state dev/landing-zones/sta.tfstate)
                                          ├─ peering hub → landing zone, peering landing zone → hub
                                          └─ landing zone VNet link to privatelink.azure-api.net
onboarding/dev/staff-assistant.yaml ───► stacks/onboarding (state dev/onboarding/staff-assistant.tfstate)
  (landing_zone: sta)                     └─ fragment app-staff-assistant  (oid allow-list, models, token limit)
onboarding/dev/<other agent>.yaml ─────► stacks/onboarding (its own state, its own fragment, the same landing zone)
onboarding/dev/*.yaml (file names) ────► stacks/apis (state dev/apis.tfstate)
                                          └─ API policy: <include-fragment fragment-id="app-<app>"/> per file
```

## Decision

- **One state per landing zone per environment** (`<env>/landing-zones/<landing_zone>.tfstate`, from
  `onboarding/<env>/landing-zones/<landing_zone>.yaml`: workload code, env, owner group, `data_boundary` `phi` or
  `non-phi`, the VNet ID) owns the network attachment: both peering sides and the DNS zone link. One VNet is named by
  one landing-zone file only, so two agents on one VNet never create two peerings.
- **One state per agent per environment** (`<env>/onboarding/<app>.tfstate`) owns the policy fragment `app-<app>`. A
  kind `app` file names its `landing_zone` (a Foundry project may), never a network; the landing zone's file must exist,
  have the agent's `owner_group` (one owner per workload) and be on the agent's side of the PHI boundary
  (`highly_confidential` only in a `phi` landing zone, every other classification only in a `non-phi` one). The
  fragment checks the token's `oid` against the app's callers on its kind's entrance (and that no earlier app
  matched), sets `caller-app` and `caller-kind`,
  refuses models outside `models` (403 `model_not_allowed`), applies `llm-token-limit` with `counter-key="<app>"` and
  the app's literal limits, and sets `content-safety` from `prompt_shields` and the data protection settings
  (ADR-048). It depends on nothing but the APIM instance.
- **One state per environment for `stacks/apis`** owns the APIs (`azure-openai`, and `azure-openai-foundry` where the
  Foundry entrance is on), backends, shared fragments, the diagnostics and the caller registries: one include per
  onboarding file present, in the registry of its kind (ADR-038 explains why the registry is in the API policy).
- **Order**: every landing-zone state, then every agent state, then `apis`, then destroy the agent states whose file
  is gone, then the landing-zone states whose file is gone. A landing zone is attached before its agents are admitted
  and detached only after them; a new agent's fragment exists before the registry includes it; a removed agent's
  include is gone before its fragment is destroyed.
- **Offboarding**: when `TF_VAR_onboarding_file` points at a deleted file, `stacks/onboarding` plans the
  removal of everything its state owns, with a warning; `stacks/landing-zone` does the same for a deleted
  landing-zone file, unless an agent file of the environment still names that landing zone: then every plan fails
  (CI refuses the same change). `terraform destroy` and `terraform apply` therefore both work for orphan states.
- **Validation in three places, same rules**: `onboarding/schema.json` and `onboarding/landing-zone.schema.json`,
  `scripts/check_onboarding.py` (CI, adds the cross-file rules) and Terraform preconditions in the stacks (so a plan
  never trusts the CI alone).
- Names: the fragment from the agent's file name (`app-<app>`), the network objects from the landing zone's workload
  code (`peer-hub-to-agent-<landing_zone>`, `peer-agent-<landing_zone>-to-hub`, `link-agent-<landing_zone>`).

## Consequences

- Blast radius of an onboarding change is one agent. Changing limits or callers touches one small state; adding an
  agent to an existing landing zone touches no network at all.
- The network blast radius is one landing zone: its agents share one peering pair, so detaching it cuts all of them
  off; that is why a landing zone with onboarded agents cannot be detached.
- Security reviews exactly `onboarding/` for access changes; operators review `policies/` and `stacks/`.
- Each agent and each landing zone costs one extra state file and one pipeline step per environment (seconds).
- Onboarding identifies an agent by its file name, which need not equal a template agent code, so the fragment name
  comes from the file name; the network objects follow the landing zone's workload code, not the naming module (which
  has no peering or link names).

## Alternatives considered

- **Products and subscriptions per app (Citadel)**: rejected, the lab is keyless.
- **One state for all apps**: simpler pipeline, but every onboarding change re-plans every app's network attachment.
- **The network in each agent's state** (one agent per landing zone): with several agents per landing zone, each agent
  state would peer the same VNet again (one peering per pair of VNets is all Azure allows) and the last agent offboarded
  would decide when the landing zone loses its route.
- **`required-claims` on `oid` in `validate-azure-ad-token`** (foundry-samples 47): one list for all apps cannot carry
  per-app limits or models, and a token from an unknown app would answer 401 instead of the 403 the tests expect.
