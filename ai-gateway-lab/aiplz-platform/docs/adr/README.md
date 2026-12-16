# Architecture decision records

One sequence for the whole lab. Format: context, decision, consequences, alternatives considered, production
alternative.

## ADR-001 to ADR-027: the design

Recorded in the lab guide, page 15 (`../../../lab-guide/` → *15 · Decisions*), generated from `lab-guide/src/data.py`:

| ADR | Title |
|---|---|
| 001 | Scope: AI platform landing zone + one agent landing zone |
| 002 | Three repositories by persona |
| 003 | One subscription: the free trial |
| 004 | Two environments: dev and prod |
| 005 | Gateway tier: APIM Standard v2 in both environments |
| 006 | Private gateway: inbound private endpoint + outbound VNet integration |
| 007 | Agent runtime: our own code on Container Apps |
| 008 | Keyless calls: Entra token + caller allow-list (amended by ADR-053: plus the caller's own gateway key, bound to its token) |
| 009 | Models: gpt-5-mini (Global Standard) + text-embedding-3-small (Data Zone Standard) |
| 010 | Microsoft-hosted Azure DevOps agents |
| 011 | Terraform state: one storage account, Entra-only |
| 012 | Images: ACR Basic, build once, promote the digest |
| 013 | Lab compromises are explicit |
| 014 | Private DNS per environment |
| 015 | Hub and spoke per environment, peering through onboarding |
| 016 | Trunk-based promotion |
| 017 | Showback with llm-emit-token-metric (amended by ADR-051: the optional per-request ledger next to it) |
| 018 | Content safety through the Foundry account |
| 019 | Address plan 10.60.0.0/16 |
| 020 | Naming convention |
| 021 | Cost guardrails |
| 022 | Pipeline identities: plan and apply per repo per environment |
| 023 | Privacy is proven by tests |
| 024 | Docs first, as HTML |
| 025 | Both environments on demand: what goes down, and in which order |
| 026 | Constrained role delegation for the agent pipeline |
| 027 | Token audience and limit responses |

## ADR-028 onwards: decisions taken while writing the code

| ADR | Title | File |
|---|---|---|
| 028 | Teardown runs without approval | [ADR-028](ADR-028-teardown-without-approval.md) |
| 029 | Environment state is a tag; CD skips down environments before approval | [ADR-029](ADR-029-environment-state-tag.md) |
| 030 | Pipeline identity rights | [ADR-030](ADR-030-pipeline-identity-rights.md) |
| 031 | Each agent landing zone keeps its own Log Analytics workspace | [ADR-031](ADR-031-agent-landing-zone-own-log-analytics.md) |
| 032 | Deterministic suffix from the subscription ID instead of a random suffix | [ADR-032](ADR-032-deterministic-name-suffix.md) |
| 033 | Saved-plan promotion | [ADR-033](ADR-033-saved-plan-promotion.md) |
| 034 | Platform stacks: governance, network, monitoring, identity, ai-services, gateway | [ADR-034](ADR-034-platform-stack-split.md) |
| 035 | Two-pass apply made concrete the AI Citadel way | [ADR-035](ADR-035-two-pass-gateway-close.md) |
| 036 | Governance guardrails | [ADR-036](ADR-036-governance-guardrails.md) |
| 047 | One Azure DevOps project per agent workload (workload vending; templates on a release branch since ADR-054) | [ADR-047](ADR-047-one-devops-project-per-agent-team.md) |
| 049 | Tracing by default, masked content in the central workspace | [ADR-049](ADR-049-tracing-by-default-masked-content-in-the-central-workspace.md) |
| 050 | Foundry prompt agents through a public, identity-only gateway entrance | [ADR-050](ADR-050-foundry-prompt-agents-through-a-public-identity-only-gateway-entrance.md) |
| 051 | Per-request usage events through Event Hub (optional) | [ADR-051](ADR-051-per-request-usage-events-through-event-hub.md) |
| 052 | One landing zone per agent workload; several agents per landing zone | [ADR-052](ADR-052-one-landing-zone-per-agent-workload.md) |
| 053 | Products and subscription keys on top of Entra identity | [ADR-053](ADR-053-products-and-subscription-keys-on-top-of-entra-identity.md) |
| 054 | Shared pipeline templates on a protected release branch | [ADR-054](ADR-054-shared-pipeline-templates-on-a-protected-release-branch.md) |

ADR-037 to ADR-041 and ADR-048 (PII/PHI anonymisation at the gateway) live in aiplz-gateway-config (`docs/adr/`),
ADR-042 to ADR-046 in agent-staff-assistant (`docs/adr/`); ADR-047 and ADR-049 to ADR-054 are in this folder.
