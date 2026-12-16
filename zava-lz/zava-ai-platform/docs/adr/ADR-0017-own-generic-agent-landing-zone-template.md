# ADR-0017: Own generic agent landing zone template

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0010: Run Terraform with the plain CLI in pipelines](../../../zava-platform/docs/adr/ADR-0010-run-terraform-with-the-plain-cli-in-pipelines.md)<br>[ai-platform ADR-0018: Default components of the agent landing zone template](ADR-0018-default-components-of-the-agent-landing-zone-template.md) |

## Context and problem statement

`Azure/agent-landing-zone` is a full product (UI, orchestrator, ingestion, MCP) driven by azd and
Python hooks, with a 222-input Terraform root and Bicep parity.

## Considered options

- **Own generic template** (chosen) — infra-only AI app landing zone; upstream app optionally deployed on it
- **Use upstream product**
- **Evaluate AVM pattern**

## Decision outcome

Chosen option: **Own generic template**.

`agent-landing-zone/` is an infra-only Terraform template that any agent workload instantiates (in `workloads/<app>`). Upstream is a reference; its app may be deployed on the template as a sample.

### Consequences

- Good: Smaller, understandable code; no azd lifecycle or locking issue.
- Bad: We re-implement what upstream already integrates (Foundry wiring, Search, private networking).
