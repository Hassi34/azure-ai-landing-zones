# ADR-0124: API Management LLM logs never reach the central workspace

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — governance |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [platform ADR-0047: Diagnostic settings are created by Azure Policy](ADR-0047-diagnostic-settings-are-created-by-azure-policy.md) |
| Related | [platform ADR-0072: Six-year retention for the audit table set](ADR-0072-six-year-retention-for-the-audit-table-set.md)<br>ai-platform ADR-0102: PHI-safe gateway logging — LLM content only in the AI trace workspace |

## Context and problem statement

The ALZ root assignment `Deploy-Diag-LogsCat` uses the built-in allLogs initiative. For API Management,
that includes `GatewayLlmLogs`, so prompt and completion content would also land in the central workspace,
which more people can read and which keeps APIM tables for six years. ai-platform ADR-0102 keeps that content
only in the AI trace workspace, for 30 days, and asks the platform for a category list instead of allLogs.

## Considered options

- **Exempt APIM from the allLogs rule under ai-platform; assign a custom policy with an explicit category
  list there** (chosen)
- **Change the root assignment's `resourceTypeList`** — freezes the full type list in our code and drops
  APIM diagnostics everywhere
- **The gateway creates its own central diagnostic setting** — needs write rights on the central workspace
  in `sub-platform`

## Decision outcome

Chosen option: **Exemption plus a custom category-list policy**, both at `zava-ai-platform` (and its
canary twin), so they exist as soon as governance runs.

- Platform-owned exemption `apim-diag-without-llm-logs` (category Mitigated, owner Security-Ops) on the root
  `Deploy-Diag-LogsCat` for reference `apimanagement-service`, at the ai-platform management group. It is
  in code, not in the tfvars list.
- Custom policy `AIC-Deploy-Diag-Apim-Central`, assigned as `Deploy-AIC-Diag-Apim`. It deploys
  `setByPolicy-LogAnalytics` with `GatewayLogs`, `WebSocketConnectionLogs` and `DeveloperPortalAuditLogs`
  in resource-specific tables (`ApiManagementGatewayLogs`, six-year retention). Its existence condition
  also fails if `GatewayLlmLogs` is enabled.
- The gateway's own diagnostic setting keeps sending only `GatewayLlmLogs` to the AI trace workspace.

### Consequences

- Good: LLM content stays in one workspace with 30-day retention.
- Good: APIM gateway logs still reach the six-year audit table.
- Bad: The category list must be updated if API Management adds categories (allLogs would pick them up
  on its own).
- Unverified: the ALZ library content is mocked in tests; the first real plan checks the assignment
  name `Deploy-Diag-LogsCat` and the custom policy JSON.
