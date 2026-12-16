# ADR-039: Publish only chat completions and embeddings, from a vendored 2024-10-21 subset

- Status: Accepted (2026-11-29)
- Deciders: gateway operator (owner)
- Amended (2026-12-07): where the Foundry entrance is on, a second API `azure-openai-foundry` at `/foundry/openai`
  publishes the same two operations from the same document (aiplz-platform ADR-050)

## Context

The Azure OpenAI data-plane contract has dozens of operations (assistants, files, batches, images, audio...). Whatever
the gateway publishes, an onboarded identity can call. The staff assistant needs two: chat completions and embeddings
(guide page 05, data.py GATEWAY_APIS). Citadel imports a 16,000-line spec; the AI-Gateway Terraform lab imports by URL
from GitHub at plan time.

## Decision

`apis/azure-openai/openapi-2024-10-21-minimal.json` holds only `POST /deployments/{deployment-id}/chat/completions`
and `POST /deployments/{deployment-id}/embeddings` of the GA contract 2024-10-21, classic `deployments/{id}` paths, with
abridged request schemas. It is vendored (no download at plan time). The API is `azure-openai` at `/openai`, HTTPS only,
`subscription_required = false`; where `foundry_agents_enabled` is true, `azure-openai-foundry` at `/foundry/openai` is
imported from the same document with the same settings. A stack test asserts that exactly these two operations are
published.

## Consequences

- Least exposure: everything else answers 404 at the gateway before any policy runs.
- Adding an operation is a reviewed change to this file (and its test).
- Callers pass any `api-version`; the apps use `2024-10-21`. The backend validates the full request.
- The content safety fragment matches the chat operation by its URL template; a test ties the two together.

## Alternatives considered

- **Full spec import**: more surface than any app needs.
- **`/openai/v1` surface**: GA for a subset only, and the app contract (brief §5.12) uses the dated API.
