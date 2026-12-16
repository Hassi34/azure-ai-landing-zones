# ADR-036: Governance guardrails

- Status: Accepted (2026-11-29)
- Repository: aiplz-platform (`modules/governance`, `stacks/governance`)
- Amended (2026-12-07): models only through the gateway: three more Deny assignments, one custom definition (ADR-050)

## Context

Guide page 11 planned a few built-in policies on sub-platform; the exact definitions were to be confirmed while
writing the code. facts.md §10 checked the built-ins: the Cognitive Services "disable public network access"
definition is deprecated in favour of `037eea7a…`, and there is **no** built-in definition that denies public access
on an APIM gateway (the closest audits private link, `37ccbf90…`; `df73bd95…` covers configuration endpoints, not
the gateway).

## Decision

Seven assignments at subscription scope, each with a non-compliance message naming its ADR, applied by the shared
governance stack with the prod platform apply identity (Resource Policy Contributor, ADR-030): these four, and the
three below that keep models behind the gateway.

| Assignment | Definition | Effect |
|---|---|---|
| `aiplz-deny-ai-public-access` | `037eea7a-bd0a-46c5-9a66-03aea78705d3` Azure AI Services resources should restrict network access | Deny (makes T10 real) |
| `aiplz-deny-ai-key-access` | `71ef260a-8f18-47b7-abcb-62d0673d94dc` Azure AI Services resources should have key access disabled | Deny |
| `aiplz-allowed-locations` | `e56962a6-4747-49cd-b67b-bf8b01975c4c` Allowed locations: eastus2 | Deny |
| `aiplz-audit-apim-private-link` | `37ccbf90-57ed-4a86-b246-cece8ed746fe` [Preview] API Management services should use private link | Audit |

**Models only through the gateway** (owner approval 2026-12-07, ADR-050): no app may call a model or AI service except
through the gateway, and the platform is new Microsoft Foundry only.

| Assignment | Definition | Effect | Scope |
|---|---|---|---|
| `aiplz-deny-model-deployments` | `6c112d4e-5bc7-47ae-a041-ea2d9dccd749` Not allowed resource types: `Microsoft.CognitiveServices/accounts/deployments` | Deny | subscription, `notScopes` = `rg-aiplz-ai-dev-eus2`, `rg-aiplz-ai-prod-eus2` (modules/naming) |
| `aiplz-deny-ai-accounts-outside-platform` | custom `aiplz-deny-ai-accounts-other-than-foundry`: `Microsoft.CognitiveServices/accounts` whose `kind` is not `AIServices` | Deny | subscription, the same `notScopes` |
| `aiplz-deny-ml-workspaces` | `6c112d4e-5bc7-47ae-a041-ea2d9dccd749` Not allowed resource types: `Microsoft.MachineLearningServices/workspaces` | Deny | subscription |

- Rule 1 covers every model deployment (Azure OpenAI, serverless and marketplace models are all `accounts/deployments`
  in a Foundry resource); the definition's mode is All, so child resources are evaluated. Rule 2 leaves an agent
  landing zone exactly one kind of AI account, its Foundry resource for prompt agents, which rule 1 keeps model-free.
  Rule 3 keeps out classic Foundry hubs, hub-based projects and Azure Machine Learning online endpoints.
- Built-in where one fits exactly (Learn, *Built-in policy definitions for Foundry Tools* and *for Azure Machine
  Learning*: none restricts where deployments live or which account kinds exist; *Foundry model deployments should only
  use approved models* restricts which models, not where), custom otherwise. The prod platform apply identity's
  Resource Policy Contributor (ADR-030) covers `policyDefinitions/*` as well as assignments, so it creates the custom
  definition too.
- T10 also tries a model deployment in an agent resource group and expects the deny.

APIM gateway public access is carried by the two-pass close (ADR-035) and checked by T9; where
`foundry_agents_enabled` keeps it on for the Foundry entrance (dev and prod, ADR-050), the private API's source rule
(403 `private_access_only`, T2) keeps `/openai` private. The guide's other planned
ideas (Container Apps environments must be internal, required `env` tag with Modify) are left out: the agent
template already creates only internal environments, and every stack tags its resources; a Modify assignment would
need a managed identity with write rights on the subscription.

The same stack holds the ADR-021 budget ($150; 50 / 80 / 100 % actual, 100 % forecast) notifying the Owner role.

## Consequences

- Good: a mistake that would expose Foundry or turn its keys back on is denied even when a pipeline has the rights.
- Good: no managed identities on assignments (no DeployIfNotExists or Modify), so nothing writes behind Terraform.
- Bad: the APIM gateway's privacy depends on code and a test, not on a deny policy.
- Bad: `Allowed locations` also governs bootstrap's resources; anything outside eastus2 needs an exemption.
- Good: a model call that skips the gateway needs a model deployment, and outside the platform there can be none.
- Residual risk: a team's Foundry resource still exposes non-model AI APIs (for example Language or Vision) to
  identities that hold a data role on it. Only the project's own identity gets such a role, and the team's apply
  identity cannot grant Cognitive Services roles (its ABAC allow-list, ADR-026), so a team cannot open that path itself.
- Bad: a new platform AI resource group (another environment) must be added to the `notScopes` (they come from
  `modules/naming` for dev and prod).

## Alternatives considered

- A custom policy denying `Microsoft.ApiManagement/service/publicNetworkAccess != Disabled`: alias unverified, and
  it would deny pass 1 of every gateway build.
- The ALZ policy set: far beyond the lab's scope and cost of review.

## Production alternative

ALZ policy initiatives at management-group level (including private DNS DeployIfNotExists), a custom deny for APIM
public access with an exemption process for creation, and Defender for Cloud regulatory compliance (HIPAA/HITRUST).

## Related

ADR-013 · ADR-021 · ADR-035 · test T10 · guide page 11 · facts.md §10.
