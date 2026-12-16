# ADR-0103: Foundry prompt agent deployed with the azure-ai-projects SDK, versioned by definition fingerprint

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — agent |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0153: Foundry account and projects](../../../zava-ai-platform/docs/adr/ADR-0153-foundry-account-and-projects-with-agent-service-standard-set.md)<br>[ai-platform ADR-0154: Landing zone owns the gateway connection](../../../zava-ai-platform/docs/adr/ADR-0154-landing-zone-owns-the-foundry-connection-to-the-ai-gateway-k.md)<br>[ska ADR-0001: Staff knowledge assistant as the first workload, in Corp-PHI](ADR-0001-staff-knowledge-assistant-as-the-first-workload-in-corp-phi.md) |

## Context and problem statement

The assistant is a Foundry prompt agent. Agents are data-plane objects of a Foundry project; there is no ARM resource type for them, so Terraform/AzAPI cannot manage them. The deployment must be repeatable and must not create a new version on every run.

## Considered options

- **Python script with `azure-ai-projects` 2.x run by the release pipeline** (chosen)
- AzAPI / Bicep (no agent resource type exists)
- Raw REST calls
- Create the agent by hand in the Foundry portal

## Decision outcome

Chosen option: **Python script with `azure-ai-projects` 2.x run by the release pipeline**.

- `agent/agent.yaml` + `agent/instructions.md` define the agent; `ska_agent.deploy` resolves them with the infra outputs (model `ai-gateway/gpt-5-nano`, Search connection ID) into a `PromptAgentDefinition`.
- A SHA-256 fingerprint of model, instructions, description and tools is stored as version metadata (`definition_sha256`, with `git_commit`, `environment`); a new version is created only when it changes (or with `--force`).
- Then `update_details` routes the agent endpoint 100 % to that version with the Responses and A2A protocols and publishes an agent card (ADR-0116).
- A deployment record (name, version, fingerprint) is handed to the evaluation step; `--record-current` writes it without changing anything.

### Consequences

- Good: Microsoft's supported, GA client; definitions reviewed in Git; idempotent.
- Good: No drift between environments other than their own connection IDs.
- Bad: Not in Terraform state: a destroy of the project removes the agent, and the next release recreates it.
- Bad: `update_details` (endpoint routing, A2A) is unverified against the service; if it needs a preview flag the release fails visibly.
