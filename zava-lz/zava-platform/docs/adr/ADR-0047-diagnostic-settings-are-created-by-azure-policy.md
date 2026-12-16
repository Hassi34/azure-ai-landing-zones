# ADR-0047: Diagnostic settings are created by Azure Policy

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0124: API Management LLM logs never reach the central workspace](ADR-0124-apim-llm-logs-never-reach-the-central-workspace.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0044: Central Log Analytics workspace with per-application Application Insights](ADR-0044-central-log-analytics-workspace-with-per-application-applica.md)<br>[platform ADR-0030: Assign the policy baseline in audit mode first, then enforce](ADR-0030-assign-the-policy-baseline-in-audit-mode-first-then-enforce.md) |

## Context and problem statement

Diagnostic settings can be owned by policy (DINE) or by each workload's Terraform.

## Considered options

- **Azure Policy** (chosen) — ALZ DINE policies send resource logs to the central workspace
- **Terraform in workloads**

## Decision outcome

Chosen option: **Azure Policy**.

Resource diagnostic settings are deployed by the ALZ DeployIfNotExists assignments. Workloads configure only application telemetry (APIM loggers, Application Insights, tracing) and opt out of writing their own diagnostic settings.

### Consequences

- Good: Uniform coverage without workload effort.
- Bad: Settings appear after evaluation/remediation, not at create time.
