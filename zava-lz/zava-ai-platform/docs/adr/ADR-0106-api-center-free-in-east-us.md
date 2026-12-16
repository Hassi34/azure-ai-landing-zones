# ADR-0106: API Center Free in East US

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — gateway |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [ai-platform ADR-0014: Govern MCP tools and A2A agents through the gateway and API Center](ADR-0014-govern-mcp-tools-and-a2a-agents-through-the-gateway-and-api.md) |

## Context and problem statement

API Center catalogues MCP servers and A2A agents (ADR-0014). Microsoft's API Center overview lists East US but not East US 2 among its regions.

## Considered options

- **Free SKU in East US** (chosen)
- **Standard SKU** — paid, not needed for a lab catalogue

## Decision outcome

Chosen option: **Free SKU in East US**.

`api_center = { sku = "Free", location = "eastus" }`; it holds catalogue metadata only, no prompts or PHI.

### Consequences

- Good: No cost; US region.
- Bad: One resource outside East US 2; Free limits the number of APIs.
