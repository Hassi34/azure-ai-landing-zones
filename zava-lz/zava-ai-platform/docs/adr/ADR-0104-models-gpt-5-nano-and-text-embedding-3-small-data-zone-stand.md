# ADR-0104: Models: gpt-5-nano and text-embedding-3-small, Data Zone Standard

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — gateway |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0006: Azure OpenAI models in Foundry are the only model provider](ADR-0006-azure-openai-models-in-foundry-are-the-only-model-provider.md)<br>[ai-platform ADR-0007: Data Zone Standard (US) model deployments](ADR-0007-data-zone-standard-us-model-deployments.md)<br>[ai-platform ADR-0008: One Foundry account per environment in East US 2](ADR-0008-one-foundry-account-per-environment-in-east-us-2.md) |

## Context and problem statement

Each environment's Foundry account needs a chat model and an embeddings model for AI Search, Azure OpenAI only, Data Zone Standard (US), East US 2, at the lowest cost. Microsoft's region table (updated 2026-10-19) lists gpt-5-nano 2025-08-07, gpt-5.4-nano 2026-03-17 and text-embedding-3-small 1 as Data Zone Standard in eastus2.

## Considered options

- **gpt-5-nano + text-embedding-3-small** (chosen) — about $0.055 in / $0.44 out per million tokens (Data Zone)
- **gpt-5.4-nano** — newer, priced higher
- **gpt-4.1-nano** — retiring

## Decision outcome

Chosen option: **gpt-5-nano + text-embedding-3-small**.

`gpt-5-nano` (2025-08-07) and `text-embedding-3-small` (1), both `DataZoneStandard`, in the one Foundry
account per environment. Capacity is quota, not cost: dev chat 50k TPM, prod chat 100k TPM, embeddings
100k TPM (the AI Search contract uses 50k). Access contracts allow models by name.

### Consequences

- Good: Lowest token cost; US data-zone processing.
- Good: Upgrading is a tfvars change plus contract `allowed_models`.
- Bad: A nano model is weaker on complex clinical questions; the evaluation set (ska ADR-0005) decides whether a larger model is needed.
