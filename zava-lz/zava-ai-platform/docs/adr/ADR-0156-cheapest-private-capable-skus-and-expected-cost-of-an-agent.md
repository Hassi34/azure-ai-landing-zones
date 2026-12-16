# ADR-0156: Cheapest private-capable SKUs and expected cost of an agent landing zone

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | platform ADR-0005: $300–1,000 monthly envelope<br>platform ADR-0078: budget per subscription<br>platform ADR-0059: lab toggles |

## Context and problem statement

Every component must support private endpoints; the lab budget is small. Approximate East US 2 pay-as-you-go list prices, November 2026 — verify in the pricing calculator.

## Considered options

- **Cheapest tier that supports private networking per component** (chosen)
- **Production tiers everywhere**

## Decision outcome

Chosen option: **Cheapest tier that supports private networking per component**.

| Component | SKU / setting | Approx. monthly |
|---|---|---|
| AI Search | Basic, 1 replica × 1 partition, semantic ranker free plan | ~$74 |
| Container registry | Premium (only tier with private endpoints and agent pools), 7-day untagged retention | ~$50 |
| Private endpoints | 8 by default (Foundry, 2× blob, Cosmos DB, Search, Key Vault, ACR, App Configuration) × ~$7.30 + $0.01/GB | ~$58 |
| App Configuration | Developer (one private endpoint allowed; production: Standard ~$36) | Developer plan price, below Standard |
| Cosmos DB | NoSQL serverless, continuous 7-day backup (free) | < $2 at lab volume |
| Storage (2) | StorageV2 Standard LRS, hot | < $2 |
| Key Vault | Standard | < $1 |
| Foundry | AIServices S0, no deployments (models billed in the gateway) | usage only |
| Application Insights | data billed in the AI trace workspace, 1 GB/day cap | usage only |
| ACR Tasks agent pool | S1, created with 0 instances (ai-platform ADR-0161) | $0 idle |
| Optional: Container Apps | workload profiles, Consumption only + private endpoint | ~$7.30 + usage |
| Optional: Durable Task Scheduler | Consumption (per action) + private endpoint | ~$7.30 + usage |
| Optional: PostgreSQL | Flexible Burstable B1ms, 32 GiB, 7-day backup + private endpoint | ~$23 |
| Optional: Grounding with Bing | G1, per transaction | usage only |

Default landing zone: **about $185–200 per month per environment** before usage.

### Consequences

- Good: Lowest possible fixed cost with the mandated private stack.
- Bad: This exceeds the $75 budgets of `sub-ska-dev` and `sub-ska-prod` (platform ADR-0078). Search, ACR and the endpoints are the Agent Service foundation, so `enable_*` toggles cannot remove them; the owner must either raise the two budgets (~$200 each), keep only dev running, or destroy/rebuild the landing zone with the lab on/off pipeline.
